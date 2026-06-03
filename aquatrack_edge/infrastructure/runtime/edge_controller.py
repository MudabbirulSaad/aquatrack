import logging
import sys
import time

from aquatrack_edge.application.ports.runtime import ConnectionLifecycle, DeviceGateway
from aquatrack_edge.application.ports.settings import OperationalSettingsStore
from aquatrack_edge.application.use_cases.process_telemetry import ProcessTelemetry
from aquatrack_edge.domain.models import TelemetryState


logger = logging.getLogger("AquaTrack")


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


class EdgeRuntimeController:
    def __init__(
        self,
        database_connection: ConnectionLifecycle,
        settings_store: OperationalSettingsStore,
        device_gateway: DeviceGateway,
        telemetry_processor: ProcessTelemetry,
    ):
        self.database_connection = database_connection
        self.settings_store = settings_store
        self.device_gateway = device_gateway
        self.telemetry_processor = telemetry_processor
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
        self._connect_serial()
        self.telemetry_processor.publish_startup_status(
            self.telemetry,
            self.device_gateway.connected(),
            time.time(),
        )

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

        result = self.telemetry_processor.execute(
            telemetry=self.telemetry,
            settings=settings,
            previous_alert_state=self.previous_alert_state,
            previous_status=self.previous_status,
            serial_connected=self.device_gateway.connected(),
            current_time=current_time,
        )
        self.previous_alert_state = result.alert_state
        self.previous_status = result.status

        self._write_serial_commands(result.automation.led_command, result.automation.buzzer_command)

    def _ensure_database_connection(self) -> None:
        try:
            self.database_connection.ping()
        except Exception as exc:
            logger.error(f"Database ping failed: {exc}")
            self.database_connection.close()
            while True:
                try:
                    self.database_connection.connect()
                    return
                except Exception:
                    logger.warning("Database unavailable. Retrying in 5 seconds...")
                    time.sleep(5)

    def _load_operational_settings(self):
        self.settings_store.refresh()
        return self.settings_store.get_system_settings()

    def _connect_serial(self) -> None:
        self.device_gateway.connect()
        connected = self.device_gateway.connected()
        self.telemetry.dht_healthy = connected
        self.telemetry.water_healthy = connected
        self.last_reading_time = time.time() if connected else 0
        self.last_serial_retry = time.time() if not connected else 0

    def _retry_serial_if_needed(self, current_time: float) -> None:
        if self.device_gateway.connected():
            return

        self.telemetry.dht_healthy = False
        self.telemetry.water_healthy = False
        if current_time - self.last_serial_retry > 5:
            logger.info("Attempting to re-establish serial connection...")
            self.last_serial_retry = current_time
            self.device_gateway.connect()
            if self.device_gateway.connected():
                self.last_reading_time = current_time
                logger.info("Serial connection re-established successfully.")

    def _read_serial_if_available(self, current_time: float, manual_mode: bool) -> None:
        if not self.device_gateway.connected():
            return

        telemetry, updated = self.device_gateway.read_telemetry(self.telemetry)
        if not updated:
            return

        self.telemetry = telemetry
        self.last_reading_time = current_time
        if self.telemetry.dht_healthy:
            self.telemetry_processor.record_sensor_log(self.telemetry)

        self.telemetry_processor.publish_telemetry(self.telemetry, manual_mode, current_time)

    def _handle_serial_heartbeat(self, current_time: float) -> None:
        if self.device_gateway.connected() and current_time - self.last_reading_time > 30:
            logger.warning("Serial heartbeat timeout: No data received for 30s.")
            self.telemetry.dht_healthy = False
            self.telemetry.water_healthy = False
            self.device_gateway.close()

    def _write_serial_commands(self, led_command: bool, buzzer_command: bool) -> None:
        if not self.device_gateway.connected():
            return

        self.device_gateway.write_commands(led_command, buzzer_command)
        if not self.device_gateway.connected():
            self.telemetry.dht_healthy = False
            self.telemetry.water_healthy = False
