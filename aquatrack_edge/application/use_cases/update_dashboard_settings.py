from aquatrack_edge.application.ports.incidents import IncidentRepository
from aquatrack_edge.application.ports.settings import ControlSettingsStore
from aquatrack_edge.domain.models import DashboardSettings
from aquatrack_edge.domain.settings_changes import describe_settings_changes


class UpdateDashboardSettings:
    def __init__(
        self,
        settings_store: ControlSettingsStore,
        incident_repository: IncidentRepository,
    ):
        self.settings_store = settings_store
        self.incident_repository = incident_repository

    def execute(self, settings: DashboardSettings) -> None:
        previous = self.settings_store.get_control_settings()
        self.settings_store.save_dashboard_settings(settings)
        self.incident_repository.append_system_events(describe_settings_changes(previous, settings))
