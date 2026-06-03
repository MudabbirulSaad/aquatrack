from aquatrack_edge.adapters.db.mysql_connection import MySqlConnection
from aquatrack_edge.application.dto.dashboard import (
    DashboardAnalytics,
    DashboardSettingsView,
    DashboardSnapshot,
    IncidentSummary,
    TelemetrySample,
)


class MySqlDashboardReadRepository:
    def __init__(self, db: MySqlConnection):
        self.db = db

    def get_dashboard_snapshot(self) -> DashboardSnapshot:
        cursor = self.db.dict_cursor()
        try:
            cursor.execute(
                "SELECT temperature, humidity, water_level, timestamp "
                "FROM sensor_logs ORDER BY timestamp DESC LIMIT 1"
            )
            latest = cursor.fetchone()

            cursor.execute(
                "SELECT ROUND(AVG(temperature), 2) as avg_temp, "
                "MAX(temperature) as max_temp, MIN(temperature) as min_temp FROM sensor_logs"
            )
            analytics = cursor.fetchone()

            cursor.execute(
                "SELECT temperature, humidity, water_level, timestamp FROM ("
                "SELECT * FROM sensor_logs ORDER BY timestamp DESC LIMIT 24"
                ") as sub ORDER BY timestamp ASC"
            )
            history = cursor.fetchall()

            cursor.execute(
                "SELECT temp_min, temp_max, chart_min, chart_max, water_threshold, "
                "manual_mode, manual_led, manual_buzzer, dht_status, water_status "
                "FROM system_settings WHERE id = 1"
            )
            settings = cursor.fetchone()

            cursor.execute(
                'SELECT id, type, severity, message, DATE_FORMAT(timestamp, "%H:%i:%S") as timestamp '
                "FROM incident_logs ORDER BY timestamp DESC LIMIT 50"
            )
            incidents = cursor.fetchall()

            return DashboardSnapshot(
                live=TelemetrySample.from_mapping(latest),
                analytics=DashboardAnalytics.from_mapping(analytics),
                history=tuple(TelemetrySample.from_mapping(sample) for sample in history),
                settings=DashboardSettingsView.from_mapping(settings),
                incidents=tuple(IncidentSummary.from_mapping(incident) for incident in incidents),
            )
        finally:
            cursor.close()
