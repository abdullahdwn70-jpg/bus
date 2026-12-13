"""Create the BusGo tables on your hosted MySQL database.

Usage (from the project root, with MYSQL_* set in .env or the shell):
    python database/setup_db.py                      # schema + migration + sample data
    python database/setup_db.py --no-sample          # schema + migration only
    python database/setup_db.py --admin you@mail.com # promote a registered user to admin
"""
import re
import sys
from pathlib import Path

import pymysql

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import Config as C  # noqa: E402

HERE = Path(__file__).parent
IGNORABLE = (1050, 1060, 1061, 1062, 1091)  # already exists / duplicate column, key or row


def connect():
    ssl = None
    if C.MYSQL_SSL:
        import certifi
        ssl = {"ca": certifi.where()}
    return pymysql.connect(host=C.MYSQL_HOST, port=C.MYSQL_PORT, user=C.MYSQL_USER, password=C.MYSQL_PASSWORD,
                           database=C.MYSQL_DB, charset="utf8mb4", ssl=ssl, autocommit=True)


def run_file(cur, name):
    sql = re.sub(r"--[^\n]*", "", (HERE / name).read_text(encoding="utf-8"))
    for stmt in (s.strip() for s in sql.split(";")):
        if not stmt or re.match(r"(CREATE DATABASE|USE)\b", stmt, re.I):
            continue  # the hosted database already exists and is selected
        try:
            cur.execute(stmt)
        except pymysql.MySQLError as exc:
            if exc.args[0] in IGNORABLE:
                continue
            raise
    print(f"applied {name}")


if __name__ == "__main__":
    conn = connect()
    cur = conn.cursor()
    if "--admin" in sys.argv:
        email = sys.argv[sys.argv.index("--admin") + 1]
        n = cur.execute("UPDATE users SET role='admin' WHERE email=%s", (email,))
        print("promoted" if n else "no user with that email (register first)")
        sys.exit()
    run_file(cur, "schema.sql")
    run_file(cur, "premium_migration.sql")
    if "--no-sample" not in sys.argv:
        run_file(cur, "sample_data.sql")
    print("Database ready.")
