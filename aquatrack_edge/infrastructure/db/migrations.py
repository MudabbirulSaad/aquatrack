from pathlib import Path

import pymysql

from aquatrack_edge.config.settings import DatabaseSettings


MIGRATIONS_PATH = Path(__file__).resolve().parent / "migrations"


def initialize_database(settings: DatabaseSettings, migrations_path: Path = MIGRATIONS_PATH) -> None:
    print("--- AquaTrack Database Migration ---")
    try:
        runner = MySqlMigrationRunner(settings, migrations_path)
        runner.run()
    except Exception as exc:
        print(f"[Fatal] Migration failed: {exc}")
        print("Tip: Ensure MariaDB is running and credentials in .env are correct.")


class MySqlMigrationRunner:
    def __init__(self, settings: DatabaseSettings, migrations_path: Path = MIGRATIONS_PATH):
        self.settings = settings
        self.migrations_path = migrations_path

    def run(self) -> None:
        if not self.migrations_path.exists():
            raise FileNotFoundError(f"Migration directory not found: {self.migrations_path}")

        connection = pymysql.connect(**self.settings.connect_kwargs(include_database=False))
        cursor = connection.cursor()
        try:
            database_name = _mysql_identifier(self.settings.database)
            self._execute(cursor, f"CREATE DATABASE IF NOT EXISTS `{database_name}`")
            self._execute(cursor, f"USE `{database_name}`")
            self._execute(
                cursor,
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version VARCHAR(32) PRIMARY KEY,
                    applied_at DATETIME DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB
                """,
            )

            applied = self._applied_versions(cursor)
            for migration in self._migration_files():
                version = migration.name.split("_", 1)[0]
                if version in applied:
                    continue
                print(f"Applying migration {migration.name}...")
                for command in _split_sql_commands(migration.read_text()):
                    self._execute(cursor, command)
                self._execute(cursor, "INSERT INTO schema_migrations (version) VALUES (%s)", (version,))
                connection.commit()
            print(f"[Success] Database '{self.settings.database}' is up to date.")
        finally:
            cursor.close()
            connection.close()

    def _migration_files(self) -> list[Path]:
        return sorted(self.migrations_path.glob("*.sql"))

    def _applied_versions(self, cursor) -> set[str]:
        cursor.execute("SELECT version FROM schema_migrations")
        return {row[0] for row in cursor.fetchall()}

    def _execute(self, cursor, command: str, params: tuple | None = None) -> None:
        if params is None:
            cursor.execute(command)
            return
        cursor.execute(command, params)


def _split_sql_commands(sql: str) -> list[str]:
    return [command.strip() for command in sql.split(";") if command.strip()]


def _mysql_identifier(value: str) -> str:
    if not value.replace("_", "").isalnum():
        raise ValueError(f"Unsafe MySQL identifier: {value!r}")
    return value
