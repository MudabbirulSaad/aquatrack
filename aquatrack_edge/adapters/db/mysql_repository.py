import logging
from datetime import datetime
from pathlib import Path

import pymysql

from aquatrack_edge.config.settings import DatabaseSettings
from aquatrack_edge.domain.models import ControlSettings, DashboardSettings, SystemSettings, TelemetryState


logger = logging.getLogger("AquaTrack.DB")
SCHEMA_PATH = Path(__file__).resolve().parents[2] / "infrastructure" / "db" / "schema.sql"


class MySqlRepository:
    def __init__(self, settings: DatabaseSettings):
        self.settings = settings
        self.connection = None
        self.cursor = None

    def connect(self):
        self.connection = pymysql.connect(**self.settings.connect_kwargs())
        self.cursor = self.connection.cursor()
        self._ensure_telegram_access_tables()
        logger.info("Database connection established.")
        return self

    def close(self) -> None:
        try:
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
        finally:
            self.cursor = None
            self.connection = None

    def ping(self) -> None:
        self.connection.ping()

    def ensure_connected(self) -> None:
        if self.connection is None or not self.connection.open:
            self.close()
            self.connect()
            return

        try:
            self.connection.ping(reconnect=False)
        except Exception:
            self.close()
            self.connect()

    def refresh(self) -> None:
        self.connection.commit()

    def get_system_settings(self) -> SystemSettings | None:
        self.cursor.execute(
            "SELECT temp_min, temp_max, water_threshold, manual_mode, manual_led, manual_buzzer "
            "FROM system_settings WHERE id = 1"
        )
        row = self.cursor.fetchone()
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

    def get_dashboard_snapshot(self) -> dict:
        cursor = self.connection.cursor(pymysql.cursors.DictCursor)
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
                "SELECT temperature, water_level, timestamp FROM ("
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
            if settings:
                settings = {
                    **settings,
                    "manual_mode": bool(settings["manual_mode"]),
                    "manual_led": bool(settings["manual_led"]),
                    "manual_buzzer": bool(settings["manual_buzzer"]),
                    "dht_status": bool(settings["dht_status"]),
                    "water_status": bool(settings["water_status"]),
                }

            cursor.execute(
                'SELECT id, type, severity, message, DATE_FORMAT(timestamp, "%H:%i:%S") as timestamp '
                "FROM incident_logs ORDER BY timestamp DESC LIMIT 50"
            )
            incidents = [{**incident, "id": str(incident["id"])} for incident in cursor.fetchall()]

            return {
                "live": latest,
                "analytics": analytics,
                "history": history,
                "settings": settings,
                "incidents": incidents,
            }
        finally:
            cursor.close()

    def get_control_settings(self) -> ControlSettings | None:
        self.cursor.execute(
            "SELECT temp_min, temp_max, water_threshold, manual_mode, manual_led, manual_buzzer "
            "FROM system_settings WHERE id = 1"
        )
        row = self.cursor.fetchone()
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
        self.cursor.execute(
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
        self.connection.commit()

    def append_system_events(self, messages: list[str]) -> None:
        for message in messages:
            self.cursor.execute(
                "INSERT INTO incident_logs (type, severity, message) VALUES (%s, %s, %s)",
                ("system", "low", message),
            )
        self.connection.commit()

    def insert_sensor_log(self, telemetry: TelemetryState) -> None:
        self.cursor.execute(
            "INSERT INTO sensor_logs (temperature, humidity, water_level) VALUES (%s, %s, %s)",
            (telemetry.temperature, telemetry.humidity, telemetry.water_level),
        )

    def update_sensor_health(self, dht_healthy: bool, water_healthy: bool) -> None:
        self.cursor.execute(
            "UPDATE system_settings SET dht_status = %s, water_status = %s WHERE id = 1",
            (dht_healthy, water_healthy),
        )

    def insert_incident(self, incident_type: str, severity: str, message: str) -> None:
        self.cursor.execute(
            "INSERT INTO incident_logs (type, severity, message) VALUES (%s, %s, %s)",
            (incident_type, severity, message),
        )

    def get_recent_incidents(self, limit: int = 5) -> list[dict]:
        cursor = self.connection.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                'SELECT type, severity, message, DATE_FORMAT(timestamp, "%%H:%%i:%%S") as timestamp '
                "FROM incident_logs ORDER BY timestamp DESC LIMIT %s",
                (limit,),
            )
            return list(cursor.fetchall())
        finally:
            cursor.close()

    def get_recent_history(self, limit: int = 5) -> list[dict]:
        cursor = self.connection.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                'SELECT temperature, humidity, water_level, DATE_FORMAT(timestamp, "%%H:%%i:%%S") as timestamp '
                "FROM sensor_logs ORDER BY timestamp DESC LIMIT %s",
                (limit,),
            )
            return list(cursor.fetchall())
        finally:
            cursor.close()

    def is_telegram_admin(self, chat_id: str) -> bool:
        self.cursor.execute("SELECT 1 FROM telegram_admins WHERE chat_id = %s", (chat_id,))
        return self.cursor.fetchone() is not None

    def add_telegram_admin(self, chat_id: str, approved_by: str) -> None:
        self.cursor.execute(
            "INSERT INTO telegram_admins (chat_id, approved_by) VALUES (%s, %s) "
            "ON DUPLICATE KEY UPDATE approved_by = VALUES(approved_by), approved_at = CURRENT_TIMESTAMP",
            (chat_id, approved_by),
        )
        self.connection.commit()

    def save_telegram_approval_pin(self, chat_id: str, pin: str, created_by: str, expires_at: datetime) -> None:
        self.cursor.execute(
            "INSERT INTO telegram_approval_pins (chat_id, pin, created_by, expires_at) VALUES (%s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE pin = VALUES(pin), created_by = VALUES(created_by), "
            "expires_at = VALUES(expires_at), created_at = CURRENT_TIMESTAMP",
            (chat_id, pin, created_by, expires_at),
        )
        self.connection.commit()

    def consume_telegram_approval_pin(self, chat_id: str, pin: str, now: datetime) -> str | None:
        self.cursor.execute(
            "SELECT created_by FROM telegram_approval_pins WHERE chat_id = %s AND pin = %s AND expires_at >= %s",
            (chat_id, pin, now),
        )
        row = self.cursor.fetchone()
        if not row:
            return None

        self.cursor.execute("DELETE FROM telegram_approval_pins WHERE chat_id = %s", (chat_id,))
        self.connection.commit()
        return row[0]

    def purge_expired_telegram_pins(self, now: datetime) -> None:
        self.cursor.execute("DELETE FROM telegram_approval_pins WHERE expires_at < %s", (now,))
        self.connection.commit()

    def _ensure_telegram_access_tables(self) -> None:
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS telegram_admins (
                chat_id VARCHAR(64) PRIMARY KEY,
                approved_by VARCHAR(64) NOT NULL,
                approved_at DATETIME DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS telegram_approval_pins (
                chat_id VARCHAR(64) PRIMARY KEY,
                pin VARCHAR(6) NOT NULL,
                created_by VARCHAR(64) NOT NULL,
                expires_at DATETIME NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB
            """
        )
        self.connection.commit()

def connect_database(settings: DatabaseSettings) -> MySqlRepository | None:
    try:
        return MySqlRepository(settings).connect()
    except Exception as exc:
        logger.error(f"Database connection failed: {exc}")
        return None


def initialize_database(settings: DatabaseSettings, schema_path: Path = SCHEMA_PATH) -> None:
    print("--- AquaTrack Database Initialization ---")

    try:
        connection = pymysql.connect(**settings.connect_kwargs(include_database=False))
        cursor = connection.cursor()

        if not schema_path.exists():
            print(f"[Error] schema.sql not found at {schema_path}")
            return

        sql_commands = schema_path.read_text().split(";")
        print(f"Executing schema from {schema_path}...")
        for command in sql_commands:
            if command.strip():
                try:
                    cursor.execute(command)
                except Exception as exc:
                    print(f"[Warning] Error executing command: {exc}")

        print(f"[Success] Database '{settings.database}' and tables initialized successfully.")
        connection.close()
    except Exception as exc:
        print(f"[Fatal] Connection failed: {exc}")
        print("Tip: Ensure MariaDB is running and credentials in .env are correct.")
