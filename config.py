
import os

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:

    SECRET_KEY = os.getenv("SECRET_KEY")

    DATABASE = Path(
        os.getenv("DATABASE_PATH")
        or BASE_DIR / "database" / "fleettrack.db"
    ).resolve()

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = os.getenv(
        "COOKIE_SECURE", "False"
    ).lower() == "true"
