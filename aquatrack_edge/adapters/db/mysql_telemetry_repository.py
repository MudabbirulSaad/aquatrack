from aquatrack_edge.adapters.db.mysql_connection import MySqlConnection
from aquatrack_edge.domain.models import TelemetryState


class MySqlTelemetryRepository:
    def __init__(self, db: MySqlConnection):
        self.db = db

    def insert_sensor_log(self, telemetry: TelemetryState) -> None:
        self.db.cursor.execute(
            "INSERT INTO sensor_logs (temperature, humidity, water_level) VALUES (%s, %s, %s)",
            (telemetry.temperature, telemetry.humidity, telemetry.water_level),
        )
        self.db.connection.commit()

    def update_sensor_health(self, dht_healthy: bool, water_healthy: bool) -> None:
        self.db.cursor.execute(
            "UPDATE system_settings SET dht_status = %s, water_status = %s WHERE id = 1",
            (dht_healthy, water_healthy),
        )
        self.db.connection.commit()

    def get_recent_history(self, limit: int = 5) -> list[dict]:
        cursor = self.db.dict_cursor()
        try:
            cursor.execute(
                'SELECT temperature, humidity, water_level, DATE_FORMAT(timestamp, "%%H:%%i:%%S") as timestamp '
                "FROM sensor_logs ORDER BY timestamp DESC LIMIT %s",
                (limit,),
            )
            return list(cursor.fetchall())
        finally:
            cursor.close()
