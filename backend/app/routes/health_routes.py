"""Routes de santé et d'information système."""

from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health_check():
    """Retourne l'état de fonctionnement du backend et les paramètres publics."""
    return jsonify(
        {
            "status": "ok",
            "application": current_app.config["APP_NAME"],
            "version": current_app.config["API_VERSION"],
            "language": current_app.config["DEFAULT_LANGUAGE"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "Le service d'analyse Log Analyzer est opérationnel.",
        }
    )
