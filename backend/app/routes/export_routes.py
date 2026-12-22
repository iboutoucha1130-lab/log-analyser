"""Routes API pour l'exportation CSV des enregistrements filtrés et du rapport PDF."""

import io
from flask import Blueprint, jsonify, request, send_file

from app.routes.analysis_routes import extract_filters_from_args
from app.routes.dependencies import get_orchestrator, get_report_generator, get_storage_service
from app.services.filter_service import apply_filters, apply_text_search


export_bp = Blueprint("export", __name__)


@export_bp.get("/export/<analysis_id>/csv")
def export_csv(analysis_id: str):
    """Exporte en CSV les enregistrements anonymisés correspondant aux filtres actifs."""
    storage = get_storage_service()
    df = storage.load_valid_dataframe(analysis_id)
    if df is None:
        return jsonify({"status": "error", "message": "Session d'analyse introuvable ou expirée."}), 404

    filters = extract_filters_from_args(request.args)
    df_filtered = apply_filters(df, filters)
    df_filtered = apply_text_search(df_filtered, request.args.get("q"))

    csv_bytes = get_report_generator().generate_csv_bytes(df_filtered)
    return send_file(
        io.BytesIO(csv_bytes),
        mimetype="text/csv; charset=utf-8",
        as_attachment=True,
        download_name=f"log_analyzer_{analysis_id}_logs.csv",
    )


@export_bp.get("/export/<analysis_id>/pdf")
def export_pdf(analysis_id: str):
    """Génère et télécharge le rapport analytique complet au format PDF en français."""
    filters = extract_filters_from_args(request.args)
    try:
        payload = get_orchestrator().get_filtered_analysis(analysis_id, filters)
        pdf_bytes = get_report_generator().generate_pdf_bytes(payload)
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"log_analyzer_{analysis_id}_rapport.pdf",
        )
    except FileNotFoundError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 404
    except Exception as exc:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Erreur lors de la génération du rapport PDF : {exc}",
                }
            ),
            500,
        )
