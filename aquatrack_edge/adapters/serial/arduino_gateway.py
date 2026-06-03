import json
import logging
import time

from aquatrack_edge.adapters.serial.arduino import connect_serial, read_telemetry, write_commands
from aquatrack_edge.config.settings import SerialSettings
from aquatrack_edge.domain.models import TelemetryState


logger = logging.getLogger("AquaTrack.Serial")


class ArduinoGateway:
    def __init__(self, settings: SerialSettings):
        self.settings = settings
        self.connection = None

    def connect(self) -> None:
        self.connection = connect_serial(self.settings)

    def close(self) -> None:
        try:
            if self.connection:
                self.connection.close()
        except Exception:
            pass
        self.connection = None

    def connected(self) -> bool:
        return self.connection is not None

    def read_telemetry(self, current: TelemetryState) -> tuple[TelemetryState, bool]:
        if self.connection is None:
            return current, False
        try:
            return read_telemetry(self.connection, current)
        except json.JSONDecodeError:
            return current, False
        except Exception as exc:
            logger.error(f"Serial communication error during read: {exc}")
            self.close()
            return TelemetryState(
                temperature=current.temperature,
                humidity=current.humidity,
                water_level=current.water_level,
                dht_healthy=False,
                water_healthy=False,
            ), False

    def write_commands(self, led_command: bool, buzzer_command: bool) -> None:
        if self.connection is None:
            return
        try:
            write_commands(self.connection, led_command, buzzer_command)
        except Exception as exc:
            logger.error(f"Serial communication error during write: {exc}")
            self.close()

    def mark_initial_health(self, telemetry: TelemetryState) -> TelemetryState:
        connected = self.connected()
        telemetry.dht_healthy = connected
        telemetry.water_healthy = connected
        return telemetry

    def heartbeat_active_since(self) -> float:
        return time.time() if self.connected() else 0.0
