from typing import Protocol

from aquatrack_edge.domain.models import TelemetryState


class ConnectionLifecycle(Protocol):
    def connect(self):
        ...

    def close(self) -> None:
        ...

    def ping(self) -> None:
        ...


class DeviceGateway(Protocol):
    def connect(self) -> None:
        ...

    def close(self) -> None:
        ...

    def connected(self) -> bool:
        ...

    def read_telemetry(self, current: TelemetryState) -> tuple[TelemetryState, bool]:
        ...

    def write_commands(self, led_command: bool, buzzer_command: bool) -> None:
        ...


class MqttEventPublisher(Protocol):
    def publish(self, topic_name: str, payload: dict, retain: bool = False) -> None:
        ...


class IncidentNotifier(Protocol):
    def send_incident(self, incident_type: str, severity: str, message: str) -> bool:
        ...


class CloudTelemetryUploader(Protocol):
    def upload_telemetry(self, temperature, humidity, water_level, alert_state) -> bool:
        ...
