import json
import logging
import time

import serial

from aquatrack_edge.config.settings import SerialSettings
from aquatrack_edge.domain.models import TelemetryState


logger = logging.getLogger("AquaTrack.Serial")


def connect_serial(settings: SerialSettings):
    try:
        connection = serial.Serial(settings.port, settings.baud_rate, timeout=1)
        time.sleep(2)
        logger.info(f"Connected to Arduino on {settings.port}")
        return connection
    except Exception as exc:
        logger.error(f"Serial connection failed: {exc}")
        return None


def read_telemetry(connection, current: TelemetryState) -> tuple[TelemetryState, bool]:
    if connection.in_waiting <= 0:
        return current, False

    line = connection.readline().decode("utf-8", errors="ignore").strip()
    data = json.loads(line)

    next_state = TelemetryState(
        temperature=current.temperature,
        humidity=current.humidity,
        water_level=current.water_level,
        dht_healthy=bool(data.get("dht_ok", 0)),
        water_healthy=bool(data.get("water_ok", 0)),
    )

    if next_state.dht_healthy and "temp" in data:
        next_state.temperature = data["temp"]
        next_state.humidity = data.get("hum", current.humidity)

    if next_state.water_healthy and "water" in data:
        next_state.water_level = data["water"]

    return next_state, True


def write_commands(connection, led_command: bool, buzzer_command: bool) -> None:
    connection.write(b"1" if led_command else b"0")
    connection.write(b"B" if buzzer_command else b"b")
