import logging

import pymysql

from aquatrack_edge.config.settings import DatabaseSettings


logger = logging.getLogger("AquaTrack.DB")


class MySqlConnection:
    def __init__(self, settings: DatabaseSettings, owner: str = "unknown"):
        self.settings = settings
        self.owner = owner
        self.connection = None
        self.cursor = None

    def connect(self):
        self.connection = pymysql.connect(**self.settings.connect_kwargs())
        self.cursor = self.connection.cursor()
        logger.info(f"Database connection established for {self.owner}.")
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

    def dict_cursor(self):
        return self.connection.cursor(pymysql.cursors.DictCursor)
