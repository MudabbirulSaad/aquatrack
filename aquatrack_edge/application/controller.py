import json
import logging
import sys
import time

from aquatrack_edge.adapters.cloud.telegram import TelegramNotifier
from aquatrack_edge.adapters.cloud.thingspeak import ThingSpeakUploader
from aquatrack_edge.adapters.db.mysql_repository import connect_database
from aquatrack_edge.adapters.messaging.mqtt_client import MqttPublisher
from aquatrack_edge.adapters.serial.arduino import connect_serial, read_telemetry, write_commands
from aquatrack_edge.config.settings import Settings, load_settings
from aquatrack_edge.domain.models import TelemetryState
from aquatrack_edge.domain.rules import evaluate_automation, incident_transitions


logger = logging.getLogger("AquaTrack")


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


class EdgeController:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.db = None
        self.serial = None
        self.mqtt = MqttPublisher(settings.mqtt).connect()
        self.telegram = TelegramNotifier(settings.telegram)
        self.thingspeak = ThingSpeakUploader(settings.thingspeak)
        self.telemetry = TelemetryState()
        self.last_serial_retry = 0
        self.last_reading_time = 0
        self.previous_status = None
        self.previous_alert_state = {
            "temp_alert": False,
            "water_alert": False,
            "manual_mode": False,
            "hardware_fault": False,
        }

    def run(self) -> None:
        self._connect_database_until_ready()
        self._connect_serial()
        self._publish_startup_status()

        logger.info("AquaTrack Edge Controller active.")
        while True:
            try:
                self._tick()
                time.sleep(0.5)
            except Exception as exc:
                logger.error(f"General runtime error: {exc}")
                time.sleep(1)

    def _tick(self) -> None:
        self._ensure_database_connection()
        settings = self._load_operational_settings()
        if settings is None:
            return

        current_time = time.time()
        self._retry_serial_if_needed(current_time)
        self._read_serial_if_available(current_time, settings.manual_mode)
        self._handle_serial_heartbeat(current_time)

        self.db.update_sensor_health(self.telemetry.dht_healthy, self.telemetry.water_healthy)
        automation = evaluate_automation(self.telemetry, settings)

        self.thingspeak.upload_telemetry(
            self.telemetry.temperature,
            self.telemetry.humidity,
            self.telemetry.water_level,
            automation.temp_alert or automation.water_alert or automation.hardware_fault,
        )

        for incident_type, severity, message in incident_transitions(
            automation,
            self.previous_alert_state,
            self.telemetry,
            settings,
        ):
            self._log_incident(incident_type, severity, message)

        self.previous_alert_state.update({
            "temp_alert": automation.temp_alert,
            "water_alert": automation.water_alert,
            "manual_mode": automation.manual_mode,
            "hardware_fault": automation.hardware_fault,
        })

        current_status = {
            "serial_connected": self.serial is not None,
            "dht_ok": self.telemetry.dht_healthy,
            "water_ok": self.telemetry.water_healthy,
            "temp_alert": automation.temp_alert,
            "water_alert": automation.water_alert,
            "hardware_fault": automation.hardware_fault,
            "manual_mode": automation.manual_mode,
            "led_command": automation.led_command,
            "buzzer_command": automation.buzzer_command,
        }
        if current_status != self.previous_status:
            self.mqtt.publish("status", {**current_status, "timestamp": int(current_time)}, retain=True)
            self.previous_status = current_status

        self._write_serial_commands(automation.led_command, automation.buzzer_command)

    def _connect_database_until_ready(self) -> None:
        while not self.db:
            self.db = connect_database(self.settings.database)
            if not self.db:
                logger.warning("Database unavailable. Retrying in 5 seconds...")
                time.sleep(5)

    def _ensure_database_connection(self) -> None:
        try:
            self.db.ping()
        except Exception as exc:
            logger.error(f"Database ping failed: {exc}")
            self.db.close()
            self.db = None
            self._connect_database_until_ready()

    def _load_operational_settings(self):
        self.db.refresh()
        return self.db.get_system_settings()

    def _connect_serial(self) -> None:
        self.serial = connect_serial(self.settings.serial)
        self.telemetry.dht_healthy = self.serial is not None
        self.telemetry.water_healthy = self.serial is not None
        self.last_reading_time = time.time() if self.serial else 0
        self.last_serial_retry = time.time() if not self.serial else 0

    def _retry_serial_if_needed(self, current_time: float) -> None:
        if self.serial is not None:
            return

        self.telemetry.dht_healthy = False
        self.telemetry.water_healthy = False
        if current_time - self.last_serial_retry > 5:
            logger.info("Attempting to re-establish serial connection...")
            self.last_serial_retry = current_time
            self.serial = connect_serial(self.settings.serial)
            if self.serial:
                self.last_reading_time = current_time
                logger.info("Serial connection re-established successfully.")

    def _read_serial_if_available(self, current_time: float, manual_mode: bool) -> None:
        if self.serial is None:
            return

        try:
            telemetry, updated = read_telemetry(self.serial, self.telemetry)
            if not updated:
                return

            self.telemetry = telemetry
            self.last_reading_time = current_time
            if self.telemetry.dht_healthy:
                self.db.insert_sensor_log(self.telemetry)

            self.mqtt.publish("telemetry", {
                "temperature": self.telemetry.temperature,
                "humidity": self.telemetry.humidity,
                "water_level": self.telemetry.water_level,
                "dht_ok": self.telemetry.dht_healthy,
                "water_ok": self.telemetry.water_healthy,
                "manual_mode": bool(manual_mode),
                "timestamp": int(current_time),
            })
        except json.JSONDecodeError:
            return
        except Exception as exc:
            logger.error(f"Serial communication error during read: {exc}")
            self._close_serial()
            self.telemetry.dht_healthy = False
            self.telemetry.water_healthy = False

    def _handle_serial_heartbeat(self, current_time: float) -> None:
        if self.serial is not None and current_time - self.last_reading_time > 30:
            logger.warning("Serial heartbeat timeout: No data received for 30s.")
            self.telemetry.dht_healthy = False
            self.telemetry.water_healthy = False
            self._close_serial()

    def _write_serial_commands(self, led_command: bool, buzzer_command: bool) -> None:
        if self.serial is None:
            return

        try:
            write_commands(self.serial, led_command, buzzer_command)
        except Exception as exc:
            logger.error(f"Serial communication error during write: {exc}")
            self._close_serial()
            self.telemetry.dht_healthy = False
            self.telemetry.water_healthy = False

    def _close_serial(self) -> None:
        try:
            self.serial.close()
        except Exception:
            pass
        self.serial = None

    def _publish_startup_status(self) -> None:
        self.mqtt.publish("status", {
            "serial_connected": self.serial is not None,
            "dht_ok": self.telemetry.dht_healthy,
            "water_ok": self.telemetry.water_healthy,
            "temp_alert": False,
            "water_alert": False,
            "hardware_fault": not (self.telemetry.dht_healthy and self.telemetry.water_healthy),
            "manual_mode": False,
            "led_command": False,
            "buzzer_command": False,
            "timestamp": int(time.time()),
        }, retain=True)

    def _log_incident(self, incident_type: str, severity: str, message: str) -> None:
        try:
            self.db.insert_incident(incident_type, severity, message)
            self.mqtt.publish("incidents", {
                "type": incident_type,
                "severity": severity,
                "message": message,
                "timestamp": int(time.time()),
            })
            self.telegram.send_incident(incident_type, severity, message)
            logger.info(f"Incident Logged: {message}")
        except Exception as exc:
            logger.error(f"Failed to log incident: {exc}")


def run_edge_controller() -> None:
    configure_logging()
    EdgeController(load_settings()).run()
