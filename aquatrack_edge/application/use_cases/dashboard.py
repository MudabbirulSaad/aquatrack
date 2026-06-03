from aquatrack_edge.application.dto.dashboard import DashboardSnapshot
from aquatrack_edge.application.ports.dashboard import DashboardSnapshotReader
from aquatrack_edge.application.ports.incidents import IncidentRepository
from aquatrack_edge.application.ports.settings import ControlSettingsStore
from aquatrack_edge.application.use_cases.get_dashboard_snapshot import GetDashboardSnapshot
from aquatrack_edge.application.use_cases.update_dashboard_settings import UpdateDashboardSettings
from aquatrack_edge.domain.models import DashboardSettings


class DashboardUseCases:
    def __init__(
        self,
        dashboard_reader: DashboardSnapshotReader,
        settings_store: ControlSettingsStore,
        incident_repository: IncidentRepository,
    ):
        self.get_dashboard_snapshot = GetDashboardSnapshot(dashboard_reader)
        self.update_dashboard_settings = UpdateDashboardSettings(settings_store, incident_repository)

    def get_snapshot(self) -> DashboardSnapshot:
        return self.get_dashboard_snapshot.execute()

    def update_settings(self, settings: DashboardSettings) -> None:
        self.update_dashboard_settings.execute(settings)
