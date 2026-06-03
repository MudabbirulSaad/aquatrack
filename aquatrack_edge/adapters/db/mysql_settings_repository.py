from aquatrack_edge.adapters.db.mysql_connection import MySqlConnection
from aquatrack_edge.domain.models import ControlSettings, DashboardSettings, SystemSettings


class MySqlSettingsRepository:
    def __init__(self, db: MySqlConnection):
        self.db = db

    def refresh(self) -> None:
        self.db.refresh()

    def get_system_settings(self) -> SystemSettings | None:
        self.db.cursor.execute(
            "SELECT temp_min, temp_max, water_threshold, manual_mode, manual_led, manual_buzzer "
            "FROM system_settings WHERE id = 1"
        )
        row = self.db.cursor.fetchone()
        if not row:
            return None
        temp_min, temp_max, water_threshold, manual_mode, manual_led, manual_buzzer = row
        return SystemSettings(
            temp_min=temp_min,
            temp_max=temp_max,
            water_threshold=water_threshold,
            manual_mode=bool(manual_mode),
            manual_led=bool(manual_led),
            manual_buzzer=bool(manual_buzzer),
        )

    def get_control_settings(self) -> ControlSettings | None:
        self.db.cursor.execute(
            "SELECT temp_min, temp_max, water_threshold, manual_mode, manual_led, manual_buzzer "
            "FROM system_settings WHERE id = 1"
        )
        row = self.db.cursor.fetchone()
        if not row:
            return None
        temp_min, temp_max, water_threshold, manual_mode, manual_led, manual_buzzer = row
        return ControlSettings(
            temp_min=temp_min,
            temp_max=temp_max,
            water_threshold=water_threshold,
            manual_mode=bool(manual_mode),
            manual_led=bool(manual_led),
            manual_buzzer=bool(manual_buzzer),
        )

    def save_dashboard_settings(self, settings: DashboardSettings) -> None:
        self.db.cursor.execute(
            "UPDATE system_settings SET "
            "temp_min = %s, temp_max = %s, chart_min = %s, chart_max = %s, "
            "water_threshold = %s, manual_mode = %s, manual_led = %s, manual_buzzer = %s "
            "WHERE id = 1",
            (
                settings.temp_min,
                settings.temp_max,
                settings.chart_min,
                settings.chart_max,
                settings.water_threshold,
                settings.manual_mode,
                settings.manual_led,
                settings.manual_buzzer,
            ),
        )
        self.db.connection.commit()
