import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # --- Database settings ---
    # Prefer the bundled SQLite database for local development so the site runs without
    # a MySQL server. Override with MySQL env vars if you want to use MySQL instead.
    DB_BACKEND = os.environ.get("DB_BACKEND", "sqlite").lower()
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "fuelstation")
    SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(os.path.dirname(__file__), "fuelstation.db"))

    # --- Flask settings ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-to-a-random-secret-in-production")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
