"""Routes API pour l'exécution des analyses, le filtrage dynamique et l'explorateur de logs."""

from typing import Any
from flask import Blueprint, jsonify, request
import pandas as pd

from app.routes.dependencies import get_orchestrator, get_storage_service
from app.services.filter_service import apply_filters, apply_text_search
from app.services.log_parser import CustomFormatConfigError


analysis_bp = Blueprint("analysis", __name__)


def extract_filters_from_args(args) -> dict[str, Any]:
    """Extrait les filtres de requête HTTP de manière uniforme."""
    status_codes_raw = args.get("status_codes", "")
    status_classes_raw = args.get("status_classes", "")
    methods_raw = args.get("methods", "")

    return {
        "date_from": args.get("date_from") or None,
        "date_to": args.get("date_to") or None,
        "status_codes": [s.strip() for s in status_codes_raw.split(",") if s.strip()],
        "status_classes": [s.strip() for s in status_classes_raw.split(",") if s.strip()],
        "methods": [s.strip() for s in methods_raw.split(",") if s.strip()],
        "url_search": args.get("url_search") or None,
        "client_id": args.get("client_id") or None,
        "user_agent": args.get("user_agent") or None,
    }


@analysis_bp.post("/analysis/run")
def run_analysis():
    """Déclenche le parsing, le nettoyage et l'analyse complète d'un fichier importé."""
    body = request.get_json(silent=True) or {}
    file_id = body.get("file_id")
    if not file_id:
        return jsonify({"status": "error", "message": "Identifiant de fichier (file_id) manquant."}), 400

    selected_format = body.get("format_type") or None
    custom_config = body.get("custom_config") or None
    deduplicate = body.get("deduplicate_exact_lines", True)
    source_origin = (body.get("source_origin") or "").strip() or None

    try:
        payload = get_orchestrator().run_analysis(
            file_id=file_id,
            selected_format=selected_format,
            custom_config=custom_config,
            deduplicate_exact_lines=bool(deduplicate),
            source_origin=source_origin,
        )
        return jsonify({"status": "ok", "analysis": payload}), 201
    except FileNotFoundError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 404
    except (CustomFormatConfigError, ValueError) as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Erreur lors de l'analyse : {exc}"}), 500


@analysis_bp.get("/analysis/<analysis_id>")
def get_analysis(analysis_id: str):
    """Retourne l'analyse complète, recalculée dynamiquement si des filtres sont actifs."""
    filters = extract_filters_from_args(request.args)
    try:
        payload = get_orchestrator().get_filtered_analysis(analysis_id, filters)
        return jsonify({"status": "ok", "analysis": payload})
    except FileNotFoundError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 404


@analysis_bp.get("/analysis/<analysis_id>/logs")
def explore_logs(analysis_id: str):
    """Explorateur paginé, triable et filtrable des enregistrements nettoyés et anonymisés."""
    storage = get_storage_service()
    df = storage.load_valid_dataframe(analysis_id)
    if df is None:
        return jsonify({"status": "error", "message": "Session d'analyse introuvable ou expirée."}), 404

    filters = extract_filters_from_args(request.args)
    df_filtered = apply_filters(df, filters)

    # Recherche texte globale optionnelle (dans url, user_agent, client_id, method, status)
    df_filtered = apply_text_search(df_filtered, request.args.get("q"))

    # Tri sécurisé
    allowed_sort = {"line_number", "timestamp", "client_id", "method", "url", "status", "size"}
    sort_by = request.args.get("sort_by", "timestamp")
    if sort_by not in allowed_sort:
        sort_by = "timestamp"
    sort_dir = request.args.get("sort_dir", "asc").lower()
    ascending = sort_dir != "desc"

    if not df_filtered.empty:
        df_filtered = df_filtered.sort_values(by=sort_by, ascending=ascending, na_position="last")

    try:
        page = max(1, int(request.args.get("page", 1)))
        page_size = min(200, max(5, int(request.args.get("page_size", 25))))
    except ValueError:
        page, page_size = 1, 25

    total_items = int(len(df_filtered))
    total_pages = max(1, (total_items + page_size - 1) // page_size)
    page = min(page, total_pages)
    start = (page - 1) * page_size
    end = start + page_size

    slice_df = df_filtered.iloc[start:end].copy()
    records = []
    for _, row in slice_df.iterrows():
        ts_val = row["timestamp"].isoformat() if pd.notna(row["timestamp"]) else None
        records.append(
            {
                "line_number": int(row["line_number"]) if pd.notna(row["line_number"]) else None,
                "timestamp": ts_val,
                "client_id": None if pd.isna(row.get("client_id")) else str(row["client_id"]),
                "method": None if pd.isna(row.get("method")) else str(row["method"]),
                "url": None if pd.isna(row.get("url")) else str(row["url"]),
                "protocol": None if pd.isna(row.get("protocol")) else str(row["protocol"]),
                "status": int(row["status"]) if pd.notna(row.get("status")) else None,
                "status_class": None if pd.isna(row.get("status_class")) else str(row["status_class"]),
                "size": int(row["size"]) if pd.notna(row.get("size")) else None,
                "referrer": None if pd.isna(row.get("referrer")) else str(row["referrer"]),
                "user_agent": None if pd.isna(row.get("user_agent")) else str(row["user_agent"]),
                "request_time": float(row["request_time"]) if pd.notna(row.get("request_time")) else None,
            }
        )

    return jsonify(
        {
            "status": "ok",
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_items": total_items,
                "total_pages": total_pages,
            },
            "records": records,
        }
    )
