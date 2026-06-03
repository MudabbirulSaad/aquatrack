from typing import Protocol

from aquatrack_edge.domain.models import TelemetryState


class TelemetryRepository(Protocol):
    def insert_sensor_log(self, telemetry: TelemetryState) -> None:
        ...

    def update_sensor_health(self, dht_healthy: bool, water_healthy: bool) -> None:
        ...

    def get_recent_history(self, limit: int = 5) -> list[dict]:
        ...
