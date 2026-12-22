"""Configuration centralisée du backend Log Analyzer."""

from pathlib import Path
import os


BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"


class Config:
    """Configuration par défaut de l'application Flask."""

    APP_NAME = "Log Analyzer"
    API_VERSION = "1.0.0"
    DEFAULT_LANGUAGE = "fr"

    SECRET_KEY = os.environ.get("WEBLOG_SECRET_KEY", "dev-weblog-analyzer-secret-change-in-prod")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 Mo maximum par défaut
    ALLOWED_EXTENSIONS = {".log", ".txt", ".csv", ".access"}

    UPLOAD_FOLDER = INSTANCE_DIR / "uploads"
    PROCESSED_FOLDER = INSTANCE_DIR / "processed"
    REPORTS_FOLDER = INSTANCE_DIR / "reports"
    RETENTION_HOURS = int(os.environ.get("WEBLOG_RETENTION_HOURS", "24"))

    CORS_ORIGINS = os.environ.get(
        "WEBLOG_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")


class TestingConfig(Config):
    """Configuration dédiée aux tests automatisés."""

    TESTING = True
    RETENTION_HOURS = 1
