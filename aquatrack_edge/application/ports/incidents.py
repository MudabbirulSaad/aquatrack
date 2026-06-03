from typing import Protocol


class IncidentRepository(Protocol):
    def insert_incident(self, incident_type: str, severity: str, message: str) -> None:
        ...

    def append_system_events(self, messages: list[str]) -> None:
        ...

    def get_recent_incidents(self, limit: int = 5) -> list[dict]:
        ...
