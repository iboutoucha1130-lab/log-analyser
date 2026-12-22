"""Fabriques légères pour les services injectés dans les routes Flask."""

from pathlib import Path
from flask import current_app

from app.services.analysis_orchestrator import AnalysisOrchestrator
from app.services.report_generator import ReportGenerator
from app.services.storage_service import StorageService
from app.services.upload_service import UploadService


def get_storage_service() -> StorageService:
    """Construit un StorageService basé sur la configuration courante de Flask."""
    return StorageService(
        upload_folder=Path(current_app.config["UPLOAD_FOLDER"]),
        processed_folder=Path(current_app.config["PROCESSED_FOLDER"]),
        reports_folder=Path(current_app.config["REPORTS_FOLDER"]),
        retention_hours=int(current_app.config.get("RETENTION_HOURS", 24)),
    )


def get_upload_service() -> UploadService:
    """Construit un UploadService configuré."""
    return UploadService(
        storage=get_storage_service(),
        allowed_extensions=set(current_app.config["ALLOWED_EXTENSIONS"]),
        max_content_length=int(current_app.config["MAX_CONTENT_LENGTH"]),
    )


def get_orchestrator() -> AnalysisOrchestrator:
    """Construit l'orchestrateur d'analyse."""
    storage = get_storage_service()
    instance_dir = Path(current_app.config["UPLOAD_FOLDER"]).parent
    return AnalysisOrchestrator(storage=storage, instance_dir=instance_dir)


def get_report_generator() -> ReportGenerator:
    """Construit le générateur de rapports CSV/PDF."""
    return ReportGenerator()
