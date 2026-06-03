from dataclasses import dataclass

from aquatrack_edge.adapters.db.mysql_connection import MySqlConnection
from aquatrack_edge.adapters.db.mysql_dashboard_read_repository import MySqlDashboardReadRepository
from aquatrack_edge.adapters.db.mysql_incident_repository import MySqlIncidentRepository
from aquatrack_edge.adapters.db.mysql_settings_repository import MySqlSettingsRepository
from aquatrack_edge.adapters.db.mysql_telegram_access_repository import MySqlTelegramAccessRepository
from aquatrack_edge.adapters.db.mysql_telemetry_repository import MySqlTelemetryRepository
from aquatrack_edge.config.settings import DatabaseSettings


@dataclass(frozen=True)
class PersistenceAdapters:
    connection: MySqlConnection
    dashboard_reader: MySqlDashboardReadRepository
    settings_repository: MySqlSettingsRepository
    incident_repository: MySqlIncidentRepository
    telemetry_repository: MySqlTelemetryRepository
    telegram_access_repository: MySqlTelegramAccessRepository

    def ensure_connected(self) -> None:
        self.connection.ensure_connected()

    def ping(self) -> None:
        self.connection.ping()

    def close(self) -> None:
        self.connection.close()


def build_persistence(settings: DatabaseSettings, owner: str = "unknown") -> PersistenceAdapters:
    connection = MySqlConnection(settings, owner=owner).connect()
    return PersistenceAdapters(
        connection=connection,
        dashboard_reader=MySqlDashboardReadRepository(connection),
        settings_repository=MySqlSettingsRepository(connection),
        incident_repository=MySqlIncidentRepository(connection),
        telemetry_repository=MySqlTelemetryRepository(connection),
        telegram_access_repository=MySqlTelegramAccessRepository(connection),
    )
