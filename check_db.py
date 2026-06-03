import json

from aquatrack_edge.config.settings import load_settings
from aquatrack_edge.infrastructure.composition.applications import build_dashboard_application
from aquatrack_edge.infrastructure.composition.db import build_persistence


def main():
    db = build_persistence(load_settings().database, owner="check-db")
    try:
        snapshot = build_dashboard_application(db).get_snapshot()
        print(json.dumps(snapshot.to_dict(), indent=2, default=str))
    finally:
        db.close()


if __name__ == "__main__":
    main()
