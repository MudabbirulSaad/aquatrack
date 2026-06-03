from datetime import datetime

from aquatrack_edge.adapters.db.mysql_connection import MySqlConnection


class MySqlTelegramAccessRepository:
    def __init__(self, db: MySqlConnection):
        self.db = db

    def is_telegram_admin(self, chat_id: str) -> bool:
        self.db.cursor.execute("SELECT 1 FROM telegram_admins WHERE chat_id = %s", (chat_id,))
        return self.db.cursor.fetchone() is not None

    def add_telegram_admin(self, chat_id: str, approved_by: str) -> None:
        self.db.cursor.execute(
            "INSERT INTO telegram_admins (chat_id, approved_by) VALUES (%s, %s) "
            "ON DUPLICATE KEY UPDATE approved_by = VALUES(approved_by), approved_at = CURRENT_TIMESTAMP",
            (chat_id, approved_by),
        )
        self.db.connection.commit()

    def save_telegram_approval_pin(self, chat_id: str, pin: str, created_by: str, expires_at: datetime) -> None:
        self.db.cursor.execute(
            "INSERT INTO telegram_approval_pins (chat_id, pin, created_by, expires_at) VALUES (%s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE pin = VALUES(pin), created_by = VALUES(created_by), "
            "expires_at = VALUES(expires_at), created_at = CURRENT_TIMESTAMP",
            (chat_id, pin, created_by, expires_at),
        )
        self.db.connection.commit()

    def consume_telegram_approval_pin(self, chat_id: str, pin: str, now: datetime) -> str | None:
        self.db.cursor.execute(
            "SELECT created_by FROM telegram_approval_pins WHERE chat_id = %s AND pin = %s AND expires_at >= %s",
            (chat_id, pin, now),
        )
        row = self.db.cursor.fetchone()
        if not row:
            return None

        self.db.cursor.execute("DELETE FROM telegram_approval_pins WHERE chat_id = %s", (chat_id,))
        self.db.connection.commit()
        return row[0]

    def purge_expired_telegram_pins(self, now: datetime) -> None:
        self.db.cursor.execute("DELETE FROM telegram_approval_pins WHERE expires_at < %s", (now,))
        self.db.connection.commit()
