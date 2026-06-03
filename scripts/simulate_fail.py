import pymysql
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aquatrack_edge.config.settings import load_settings


def toggle_health(status):
    db = pymysql.connect(**load_settings().database.connect_kwargs())
    cursor = db.cursor()
    dht = 1 if status == "up" else 0
    water = 1 if status == "up" else 0
    cursor.execute("UPDATE system_settings SET dht_status = %s, water_status = %s WHERE id = 1", (dht, water))
    print(f"Set sensor health to: {status}")
    db.close()

if __name__ == "__main__":
    if len(sys.argv) > 1:
        toggle_health(sys.argv[1])
    else:
        print("Usage: python simulate_fail.py [up|down]")
