from typing import Protocol

from aquatrack_edge.application.dto.dashboard import DashboardSnapshot


class DashboardSnapshotReader(Protocol):
    def get_dashboard_snapshot(self) -> DashboardSnapshot:
        ...
