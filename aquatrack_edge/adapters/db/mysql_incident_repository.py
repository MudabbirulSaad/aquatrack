from aquatrack_edge.adapters.db.mysql_connection import MySqlConnection


class MySqlIncidentRepository:
    def __init__(self, db: MySqlConnection):
        self.db = db

    def insert_incident(self, incident_type: str, severity: str, message: str) -> None:
        self.db.cursor.execute(
            "INSERT INTO incident_logs (type, severity, message) VALUES (%s, %s, %s)",
            (incident_type, severity, message),
        )
        self.db.connection.commit()

    def append_system_events(self, messages: list[str]) -> None:
        for message in messages:
            self.db.cursor.execute(
                "INSERT INTO incident_logs (type, severity, message) VALUES (%s, %s, %s)",
                ("system", "low", message),
            )
        self.db.connection.commit()

    def get_recent_incidents(self, limit: int = 5) -> list[dict]:
        cursor = self.db.dict_cursor()
        try:
            cursor.execute(
                'SELECT type, severity, message, DATE_FORMAT(timestamp, "%%H:%%i:%%S") as timestamp '
                "FROM incident_logs ORDER BY timestamp DESC LIMIT %s",
                (limit,),
            )
            return list(cursor.fetchall())
        finally:
            cursor.close()
