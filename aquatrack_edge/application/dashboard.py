from typing import Protocol

from aquatrack_edge.domain.models import ControlSettings, DashboardSettings
from aquatrack_edge.domain.settings_changes import describe_settings_changes


class DashboardRepository(Protocol):
    def get_dashboard_snapshot(self) -> dict:
        ...

    def get_control_settings(self) -> ControlSettings | None:
        ...

    def save_dashboard_settings(self, settings: DashboardSettings) -> None:
        ...

    def append_system_events(self, messages: list[str]) -> None:
        ...

    def close(self) -> None:
        ...


class DashboardApplication:
    def __init__(self, repository: DashboardRepository):
        self.repository = repository

    def get_snapshot(self) -> dict:
        return self.repository.get_dashboard_snapshot()

    def update_settings(self, settings: DashboardSettings) -> None:
        previous = self.repository.get_control_settings()
        self.repository.save_dashboard_settings(settings)
        self.repository.append_system_events(describe_settings_changes(previous, settings))

    def close(self) -> None:
        self.repository.close()
