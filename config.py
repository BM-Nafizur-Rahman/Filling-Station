import os

class Config:
    # --- MySQL connection settings ---
    # Override any of these with real environment variables in production.
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "fuelstation")

    # --- Flask settings ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-to-a-random-secret-in-production")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
