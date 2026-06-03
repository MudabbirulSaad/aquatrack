import json

from aquatrack_edge.adapters.db.mysql_repository import MySqlRepository
from aquatrack_edge.application.dashboard import DashboardApplication
from aquatrack_edge.config.settings import load_settings


def main():
    db = MySqlRepository(load_settings().database).connect()
    try:
        print(json.dumps(DashboardApplication(db).get_snapshot(), indent=2, default=str))
    finally:
        db.close()


if __name__ == "__main__":
    main()
