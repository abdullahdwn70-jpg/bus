import os
import pymysql
import pymysql.cursors
from flask import g, current_app
from flask_login import LoginManager


class _Connection:
    """Thin wrapper so existing code (mysql.connection.cursor/commit/rollback/begin) keeps working."""

    def __init__(self, conn):
        self._c = conn

    def cursor(self):
        return self._c.cursor()

    def commit(self):
        self._c.commit()

    def rollback(self):
        self._c.rollback()

    def begin(self):
        self._c.begin()

    def close(self):
        try:
            self._c.close()
        except Exception:
            pass


class MySQL:
    """Per-request PyMySQL connection (pure Python, works on Vercel serverless)."""

    def init_app(self, app):
        app.teardown_appcontext(self._teardown)

    @property
    def connection(self):
        if "db" not in g:
            cfg = current_app.config
            ssl = None
            if cfg["MYSQL_SSL"]:
                import certifi
                ssl = {"ca": certifi.where()}
            g.db = _Connection(pymysql.connect(
                host=cfg["MYSQL_HOST"], port=cfg["MYSQL_PORT"], user=cfg["MYSQL_USER"],
                password=cfg["MYSQL_PASSWORD"], database=cfg["MYSQL_DB"], charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor, autocommit=False, ssl=ssl,
                connect_timeout=10))
        return g.db

    @staticmethod
    def _teardown(exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()


mysql = MySQL()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"
