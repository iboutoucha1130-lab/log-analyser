"""Enregistrement modulaire des blueprints de l'API REST."""

from flask import Flask

from app.routes.analysis_routes import analysis_bp
from app.routes.export_routes import export_bp
from app.routes.health_routes import health_bp
from app.routes.upload_routes import upload_bp


def register_blueprints(app: Flask) -> None:
    """Enregistre tous les blueprints API sur l'application Flask."""
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(upload_bp, url_prefix="/api")
    app.register_blueprint(analysis_bp, url_prefix="/api")
    app.register_blueprint(export_bp, url_prefix="/api")
