import os
from dotenv import load_dotenv

load_dotenv()
_host = os.getenv("MYSQL_HOST", "localhost")


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-only-change-me")
    MYSQL_HOST = _host
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB = os.getenv("MYSQL_DB", "busgo")
    # Hosted MySQL providers require TLS; local MySQL usually does not.
    MYSQL_SSL = os.getenv("MYSQL_SSL", "false" if _host in ("localhost", "127.0.0.1") else "true").lower() == "true"
    PAYMENT_MODE = os.getenv("PAYMENT_MODE", "demo").lower()
    SAFEPAY_ENV = os.getenv("SAFEPAY_ENV", "sandbox").lower()
    SAFEPAY_SECRET_KEY = os.getenv("SAFEPAY_SECRET_KEY", "")
    SAFEPAY_CLIENT_KEY = os.getenv("SAFEPAY_CLIENT_KEY", "")
    SAFEPAY_WEBHOOK_SECRET = os.getenv("SAFEPAY_WEBHOOK_SECRET", "")
    BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:5000")
    SESSION_COOKIE_SECURE = bool(os.getenv("VERCEL"))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
