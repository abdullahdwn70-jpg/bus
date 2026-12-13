import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app
from extensions import mysql


def main():
    sql = (Path(__file__).with_name("premium_migration.sql")).read_text(encoding="utf-8")
    with app.app_context():
        cur = mysql.connection.cursor()
        try:
            for statement in sql.split(";"):
                statement = statement.strip()
                if statement:
                    try:
                        cur.execute(statement)
                    except Exception as exc:
                        code = getattr(exc, "args", (None,))[0]
                        if code in (1060, 1061):
                            continue
                        raise
            mysql.connection.commit()
            print("Premium database migration applied successfully.")
        except Exception as exc:
            mysql.connection.rollback()
            print(f"Migration failed: {exc}")
            raise
        finally:
            cur.close()


if __name__ == "__main__":
    main()
