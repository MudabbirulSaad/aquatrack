from aquatrack_edge.application.dto.dashboard import DashboardSnapshot
from aquatrack_edge.application.ports.dashboard import DashboardSnapshotReader


class GetDashboardSnapshot:
    def __init__(self, dashboard_reader: DashboardSnapshotReader):
        self.dashboard_reader = dashboard_reader

    def execute(self) -> DashboardSnapshot:
        return self.dashboard_reader.get_dashboard_snapshot()
