from typing import Protocol

from aquatrack_edge.domain.models import ControlSettings, DashboardSettings, SystemSettings


class OperationalSettingsStore(Protocol):
    def refresh(self) -> None:
        ...

    def get_system_settings(self) -> SystemSettings | None:
        ...


class ControlSettingsStore(Protocol):
    def get_control_settings(self) -> ControlSettings | None:
        ...

    def save_dashboard_settings(self, settings: DashboardSettings) -> None:
        ...
