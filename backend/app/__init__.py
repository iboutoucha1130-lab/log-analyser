"""Fabrique d'application Flask pour Log Analyzer."""

from pathlib import Path
from flask import Flask, jsonify
from flask_cors import CORS

from app.config import Config
from app.routes import register_blueprints


def _ensure_directories(app: Flask) -> None:
    """Crée les répertoires de travail nécessaires s'ils n'existent pas."""
    for key in ("UPLOAD_FOLDER", "PROCESSED_FOLDER", "REPORTS_FOLDER"):
        path = Path(app.config[key])
        path.mkdir(parents=True, exist_ok=True)


def create_app(config_class: type[Config] = Config) -> Flask:
    """Instancie et configure l'application Flask."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    _ensure_directories(app)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
    )

    register_blueprints(app)

    @app.errorhandler(413)
    def handle_file_too_large(_error):
        max_mb = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        return (
            jsonify(
                {
                    "status": "error",
                    "message": (
                        f"Le fichier dépasse la taille maximale autorisée ({max_mb} Mo)."
                    ),
                }
            ),
            413,
        )

    @app.errorhandler(404)
    def handle_not_found(_error):
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Ressource API introuvable.",
                }
            ),
            404,
        )

    return app
