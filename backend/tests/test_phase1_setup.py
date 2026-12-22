"""Tests de vérification de la Phase 1 : configuration et santé de l'API."""

from pathlib import Path
from app import create_app
from app.config import TestingConfig


def test_app_creation_and_directories(tmp_path):
    """Vérifie l'instanciation de l'application et la création des répertoires."""
    class LocalTestConfig(TestingConfig):
        UPLOAD_FOLDER = tmp_path / "uploads"
        PROCESSED_FOLDER = tmp_path / "processed"
        REPORTS_FOLDER = tmp_path / "reports"

    app = create_app(LocalTestConfig)
    assert app.config["TESTING"] is True
    assert app.config["DEFAULT_LANGUAGE"] == "fr"
    assert Path(app.config["UPLOAD_FOLDER"]).exists()
    assert Path(app.config["PROCESSED_FOLDER"]).exists()
    assert Path(app.config["REPORTS_FOLDER"]).exists()


def test_health_endpoint():
    """Vérifie que GET /api/health répond 200 avec les métadonnées attendues."""
    app = create_app(TestingConfig)
    client = app.test_client()

    response = client.get("/api/health")
    assert response.status_code == 200

    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["application"] == "Log Analyzer"
    assert payload["language"] == "fr"
    assert "timestamp" in payload


def test_unknown_api_route_returns_french_404():
    """Vérifie qu'une route API inconnue retourne une erreur 404 en français."""
    app = create_app(TestingConfig)
    client = app.test_client()

    response = client.get("/api/inexistant")
    assert response.status_code == 404
    payload = response.get_json()
    assert payload["status"] == "error"
    assert "introuvable" in payload["message"].lower()
