import logging
from dataclasses import dataclass

from aquatrack_edge.application.ports.incidents import IncidentRepository
from aquatrack_edge.application.ports.runtime import CloudTelemetryUploader, IncidentNotifier, MqttEventPublisher
from aquatrack_edge.application.ports.telemetry import TelemetryRepository
from aquatrack_edge.domain.models import AutomationState, SystemSettings, TelemetryState
from aquatrack_edge.domain.rules import evaluate_automation, incident_transitions


logger = logging.getLogger("AquaTrack")


@dataclass(frozen=True)
class TelemetryProcessingResult:
    automation: AutomationState
    alert_state: dict[str, bool]
    status: dict


class ProcessTelemetry:
    def __init__(
        self,
        telemetry_repository: TelemetryRepository,
        incident_repository: IncidentRepository,
        mqtt_publisher: MqttEventPublisher,
        incident_notifier: IncidentNotifier,
        cloud_uploader: CloudTelemetryUploader,
    ):
        self.telemetry_repository = telemetry_repository
        self.incident_repository = incident_repository
        self.mqtt = mqtt_publisher
        self.incident_notifier = incident_notifier
        self.cloud_uploader = cloud_uploader

    def execute(
        self,
        telemetry: TelemetryState,
        settings: SystemSettings,
        previous_alert_state: dict[str, bool],
        previous_status: dict | None,
        serial_connected: bool,
        current_time: float,
    ) -> TelemetryProcessingResult:
        self.telemetry_repository.update_sensor_health(telemetry.dht_healthy, telemetry.water_healthy)
        automation = evaluate_automation(telemetry, settings)

        self.cloud_uploader.upload_telemetry(
            telemetry.temperature,
            telemetry.humidity,
            telemetry.water_level,
            automation.temp_alert or automation.water_alert or automation.hardware_fault,
        )

        for incident_type, severity, message in incident_transitions(
            automation,
            previous_alert_state,
            telemetry,
            settings,
        ):
            self._log_incident(incident_type, severity, message, current_time)

        alert_state = {
            "temp_alert": automation.temp_alert,
            "water_alert": automation.water_alert,
            "manual_mode": automation.manual_mode,
            "hardware_fault": automation.hardware_fault,
        }
        status = {
            "serial_connected": serial_connected,
            "dht_ok": telemetry.dht_healthy,
            "water_ok": telemetry.water_healthy,
            "temp_alert": automation.temp_alert,
            "water_alert": automation.water_alert,
            "hardware_fault": automation.hardware_fault,
            "manual_mode": automation.manual_mode,
            "led_command": automation.led_command,
            "buzzer_command": automation.buzzer_command,
        }

        if status != previous_status:
            self.mqtt.publish("status", {**status, "timestamp": int(current_time)}, retain=True)

        return TelemetryProcessingResult(automation=automation, alert_state=alert_state, status=status)

    def record_sensor_log(self, telemetry: TelemetryState) -> None:
        self.telemetry_repository.insert_sensor_log(telemetry)

    def publish_telemetry(self, telemetry: TelemetryState, manual_mode: bool, current_time: float) -> None:
        self.mqtt.publish("telemetry", {
            "temperature": telemetry.temperature,
            "humidity": telemetry.humidity,
            "water_level": telemetry.water_level,
            "dht_ok": telemetry.dht_healthy,
            "water_ok": telemetry.water_healthy,
            "manual_mode": bool(manual_mode),
            "timestamp": int(current_time),
        })

    def publish_startup_status(self, telemetry: TelemetryState, serial_connected: bool, current_time: float) -> None:
        self.mqtt.publish("status", {
            "serial_connected": serial_connected,
            "dht_ok": telemetry.dht_healthy,
            "water_ok": telemetry.water_healthy,
            "temp_alert": False,
            "water_alert": False,
            "hardware_fault": not (telemetry.dht_healthy and telemetry.water_healthy),
            "manual_mode": False,
            "led_command": False,
            "buzzer_command": False,
            "timestamp": int(current_time),
        }, retain=True)

    def _log_incident(self, incident_type: str, severity: str, message: str, current_time: float) -> None:
        try:
            self.incident_repository.insert_incident(incident_type, severity, message)
            self.mqtt.publish("incidents", {
                "type": incident_type,
                "severity": severity,
                "message": message,
                "timestamp": int(current_time),
            })
            self.incident_notifier.send_incident(incident_type, severity, message)
            logger.info(f"Incident Logged: {message}")
        except Exception as exc:
            logger.error(f"Failed to log incident: {exc}")
