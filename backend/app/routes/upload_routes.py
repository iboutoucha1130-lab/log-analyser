"""Routes API pour l'importation, la validation et la détection de format."""

from pathlib import Path
from flask import Blueprint, current_app, jsonify, request
from werkzeug.utils import secure_filename

from app.routes.dependencies import get_orchestrator, get_storage_service, get_upload_service
from app.services.format_detector import FORMAT_CATALOG
from app.services.log_parser import CustomFormatConfigError, LogParser
from app.services.upload_service import UploadValidationError, detect_encoding_and_read_lines


upload_bp = Blueprint("upload", __name__)


def _sample_logs_dir() -> Path:
    return Path(current_app.root_path).parent.parent / "sample_logs"


@upload_bp.post("/upload")
def upload_log_file():
    """Reçoit un fichier de logs, le valide et exécute la détection automatique de format."""
    try:
        upload_service = get_upload_service()
        file_obj = request.files.get("file")
        metadata = upload_service.handle_upload(file_obj)

        orchestrator = get_orchestrator()
        detection = orchestrator.detect_format_for_file(metadata["file_id"])

        return (
            jsonify(
                {
                    "status": "ok",
                    "message": "Fichier importé et validé avec succès.",
                    "metadata": metadata,
                    "format_detection": detection,
                }
            ),
            201,
        )
    except UploadValidationError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    except Exception as exc:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Erreur inattendue lors de l'importation du fichier : {exc}",
                }
            ),
            500,
        )


@upload_bp.get("/upload/<file_id>/detect")
def detect_uploaded_format(file_id: str):
    """Ré-exécute la détection de format et retourne l'aperçu du fichier."""
    try:
        storage = get_storage_service()
        meta = storage.load_upload_metadata(file_id)
        if not meta:
            return jsonify({"status": "error", "message": "Fichier introuvable ou expiré."}), 404
        detection = get_orchestrator().detect_format_for_file(file_id)
        return jsonify(
            {
                "status": "ok",
                "metadata": meta,
                "format_detection": detection,
            }
        )
    except FileNotFoundError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 404


@upload_bp.post("/upload/test-custom")
def test_custom_format():
    """Teste une expression régulière ou un mappage de délimiteur sur les lignes d'aperçu."""
    body = request.get_json(silent=True) or {}
    file_id = body.get("file_id")
    format_type = body.get("format_type")
    custom_config = body.get("custom_config") or {}

    if not file_id or format_type not in {"custom_regex", "custom_delimited"}:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Paramètres invalides : file_id et format_type personnalisé requis.",
                }
            ),
            400,
        )

    storage = get_storage_service()
    raw_path = storage.get_raw_file_path(file_id)
    if not raw_path:
        return jsonify({"status": "error", "message": "Fichier introuvable ou expiré."}), 404

    try:
        _, lines = detect_encoding_and_read_lines(raw_path, max_lines=20)
        parser = LogParser()
        parsed = parser.parse_lines(lines, format_type, custom_config)
        matched = [r for r in parsed["records"] if r.get("parsed_ok")]
        sample_preview = [
            {
                "line_number": r["line_number"],
                "timestamp": r.get("timestamp_raw"),
                "method": r.get("method"),
                "url": r.get("url"),
                "status": r.get("status_raw"),
                "size": r.get("size_raw"),
                "user_agent": r.get("user_agent"),
            }
            for r in matched[:5]
        ]
        return jsonify(
            {
                "status": "ok",
                "sampled_lines": len(lines),
                "matched_lines": len(matched),
                "extracted_fields": parsed["extracted_fields"],
                "preview": sample_preview,
                "message": (
                    f"{len(matched)}/{len(lines)} lignes d'aperçu reconnues avec cette configuration."
                ),
            }
        )
    except CustomFormatConfigError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400


@upload_bp.get("/formats")
def list_supported_formats():
    """Retourne le catalogue des formats pris en charge et leurs descriptions en français."""
    return jsonify({"status": "ok", "formats": list(FORMAT_CATALOG.values())})


@upload_bp.get("/samples")
def list_sample_logs():
    """Liste les jeux de logs de démonstration disponibles dans sample_logs/."""
    samples_dir = _sample_logs_dir()
    if not samples_dir.exists():
        return jsonify({"status": "ok", "samples": []})

    descriptions = {
        "apache_combined.log": "Apache Combined standard (navigateurs, robots, 200/301/404/500)",
        "apache_common.log": "Apache Common (CLF minimal à 7 champs, sans User-Agent ni Referer)",
        "nginx_access.log": "Nginx Access Log étendu (trafic API, erreurs, temps de réponse)",
        "custom_pipe.log": "Format personnalisé structuré avec séparateur '|'",
        "mixed_errors_anomalies.log": "Jeu mixte avec lignes malformées, doublons, pics et rafales 404/500",
    }
    items = []
    for f in sorted(samples_dir.iterdir()):
        if f.is_file() and f.suffix in {".log", ".txt", ".csv"} and f.stat().st_size > 0:
            items.append(
                {
                    "name": f.name,
                    "size_bytes": f.stat().st_size,
                    "description": descriptions.get(f.name, "Jeu de données d'exemple HTTP"),
                }
            )
    return jsonify({"status": "ok", "samples": items})


@upload_bp.post("/upload/sample/<sample_name>")
def load_sample_file(sample_name: str):
    """Charge un fichier de test de sample_logs/ via le même pipeline sécurisé."""
    safe = secure_filename(sample_name)
    sample_path = _sample_logs_dir() / safe
    try:
        metadata = get_upload_service().register_local_sample(sample_path)
        detection = get_orchestrator().detect_format_for_file(metadata["file_id"])
        return (
            jsonify(
                {
                    "status": "ok",
                    "message": f"Fichier d'exemple « {safe} » chargé et validé.",
                    "metadata": metadata,
                    "format_detection": detection,
                }
            ),
            201,
        )
    except UploadValidationError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 404
