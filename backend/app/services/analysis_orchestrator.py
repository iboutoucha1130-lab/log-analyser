"""Orchestrateur du pipeline complet d'analyse et de recalcul filtré."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import pandas as pd

from app.services.data_cleaner import DataCleaner
from app.services.filter_service import apply_filters
from app.services.format_detector import FIELD_DESCRIPTIONS_FR, FORMAT_CATALOG, FormatDetector
from app.services.interpretation_engine import InterpretationEngine
from app.services.log_parser import LogParser
from app.services.resource_analyzer import ResourceAnalyzer
from app.services.stats_calculator import StatsCalculator
from app.services.status_analyzer import StatusAnalyzer
from app.services.storage_service import StorageService
from app.services.traffic_analyzer import TrafficAnalyzer
from app.services.upload_service import detect_encoding_and_read_lines
from app.services.user_agent_analyzer import UserAgentAnalyzer
from app.services.visualization_service import VisualizationService
from app.utils.anonymizer import IpAnonymizer


class AnalysisOrchestrator:
    """Coordonne détection, parsing, nettoyage, calculs statistiques, interprétations et graphiques."""

    def __init__(self, storage: StorageService, instance_dir: Path):
        self.storage = storage
        self.anonymizer = IpAnonymizer(instance_dir)
        self.detector = FormatDetector()
        self.parser = LogParser()
        self.cleaner = DataCleaner(self.anonymizer)
        self.stats_calc = StatsCalculator()
        self.traffic_analyzer = TrafficAnalyzer()
        self.status_analyzer = StatusAnalyzer()
        self.resource_analyzer = ResourceAnalyzer()
        self.ua_analyzer = UserAgentAnalyzer()
        self.interp_engine = InterpretationEngine()
        self.viz_service = VisualizationService()

    def detect_format_for_file(self, file_id: str) -> dict[str, Any]:
        """Exécute la détection automatique sur un fichier déjà importé."""
        meta = self.storage.load_upload_metadata(file_id)
        raw_path = self.storage.get_raw_file_path(file_id)
        if not meta or not raw_path:
            raise FileNotFoundError("Fichier importé introuvable ou expiré.")

        _, lines = detect_encoding_and_read_lines(raw_path, max_lines=150)
        return self.detector.detect(lines, filename=meta.get("original_filename", ""))

    def run_analysis(
        self,
        file_id: str,
        selected_format: str | None = None,
        custom_config: dict[str, Any] | None = None,
        deduplicate_exact_lines: bool = True,
        source_origin: str | None = None,
    ) -> dict[str, Any]:
        """Exécute le pipeline complet sur le fichier et persiste les résultats."""
        meta = self.storage.load_upload_metadata(file_id)
        raw_path = self.storage.get_raw_file_path(file_id)
        if not meta or not raw_path:
            raise FileNotFoundError("Fichier importé introuvable ou expiré.")

        resolved_origin = source_origin or (
            "Jeu d'exemple pédagogique" if meta.get("is_sample") else "Serveur HTTP / Mini-site Web"
        )
        meta = {**meta, "source_origin": resolved_origin}

        _, lines = detect_encoding_and_read_lines(raw_path)
        auto_detection = self.detector.detect(lines, filename=meta.get("original_filename", ""))

        fmt_to_use = selected_format or auto_detection["detected_format"]
        if fmt_to_use == "unknown":
            raise ValueError(
                "Le format de ce fichier n'a pas pu être détecté automatiquement. "
                "Veuillez sélectionner un format manuellement ou configurer un format personnalisé."
            )

        effective_custom_config = custom_config
        if fmt_to_use == "custom_delimited" and not effective_custom_config:
            effective_custom_config = auto_detection.get("custom_suggestion")

        parsed = self.parser.parse_lines(lines, fmt_to_use, effective_custom_config)
        cleaned = self.cleaner.clean(parsed, deduplicate_exact_lines=deduplicate_exact_lines)

        df_valid: pd.DataFrame = cleaned["df_valid"]
        df_rejected: pd.DataFrame = cleaned["df_rejected"]
        quality_summary: dict[str, Any] = cleaned["quality_summary"]

        fmt_meta = FORMAT_CATALOG.get(
            fmt_to_use,
            {"id": fmt_to_use, "label": fmt_to_use, "description": ""},
        )
        format_info = {
            **auto_detection,
            "used_format": fmt_to_use,
            "format_label": fmt_meta["label"],
            "format_description": fmt_meta["description"],
            "manual_override": selected_format is not None and selected_format != auto_detection["detected_format"],
        }

        extracted_fields = parsed["extracted_fields"]
        extracted_fields_details = [
            {
                "field": f,
                "description": FIELD_DESCRIPTIONS_FR.get(f, "Champ extrait du journal HTTP."),
            }
            for f in extracted_fields
        ]

        analysis_id = uuid.uuid4().hex[:12]
        payload = self._compute_analytics_from_df(
            df_valid=df_valid,
            df_rejected=df_rejected,
            metadata=meta,
            format_info=format_info,
            quality_summary=quality_summary,
            extracted_fields=extracted_fields,
            extracted_fields_details=extracted_fields_details,
            analysis_id=analysis_id,
            filters_applied={},
        )
        payload["created_at"] = datetime.now(timezone.utc).isoformat()
        payload["filter_options"] = self._extract_filter_options(df_valid)

        self.storage.save_analysis(analysis_id, df_valid, df_rejected, payload)
        return payload

    def get_filtered_analysis(self, analysis_id: str, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Recalcule de manière cohérente tous les indicateurs, graphiques et interprétations selon les filtres."""
        base_summary = self.storage.load_analysis_summary(analysis_id)
        df_valid = self.storage.load_valid_dataframe(analysis_id)
        df_rejected = self.storage.load_rejected_dataframe(analysis_id)
        if base_summary is None or df_valid is None:
            raise FileNotFoundError("Session d'analyse introuvable ou expirée.")

        if df_rejected is None:
            df_rejected = pd.DataFrame(columns=["line_number", "reason", "raw_line"])

        active_filters = {k: v for k, v in (filters or {}).items() if v not in (None, "", [])}
        if not active_filters:
            return base_summary

        df_filtered = apply_filters(df_valid, active_filters)
        payload = self._compute_analytics_from_df(
            df_valid=df_filtered,
            df_rejected=df_rejected,
            metadata=base_summary["metadata"],
            format_info=base_summary["format_detection"],
            quality_summary=base_summary["data_quality"],
            extracted_fields=base_summary["extracted_fields"],
            extracted_fields_details=base_summary["extracted_fields_details"],
            analysis_id=analysis_id,
            filters_applied=active_filters,
            unfiltered_total=int(len(df_valid)),
        )
        payload["created_at"] = base_summary.get("created_at")
        payload["filter_options"] = base_summary.get("filter_options", {})
        payload["unfiltered_total_requests"] = int(len(df_valid))
        return payload

    def _compute_analytics_from_df(
        self,
        df_valid: pd.DataFrame,
        df_rejected: pd.DataFrame,
        metadata: dict[str, Any],
        format_info: dict[str, Any],
        quality_summary: dict[str, Any],
        extracted_fields: list[str],
        extracted_fields_details: list[dict[str, str]],
        analysis_id: str,
        filters_applied: dict[str, Any],
        unfiltered_total: int | None = None,
    ) -> dict[str, Any]:
        stats = self.stats_calc.calculate(df_valid)
        traffic = self.traffic_analyzer.analyze(df_valid)
        status = self.status_analyzer.analyze(df_valid)
        resources = self.resource_analyzer.analyze(df_valid)
        user_agents = self.ua_analyzer.analyze(df_valid)
        interpretations = self.interp_engine.generate(
            stats=stats,
            status_data=status,
            resource_data=resources,
            traffic_data=traffic,
            ua_data=user_agents,
            quality_summary=quality_summary,
            format_info=format_info,
            filters_applied=filters_applied,
            unfiltered_total=unfiltered_total,
        )
        charts = self.viz_service.build_charts(
            stats=stats,
            traffic_data=traffic,
            status_data=status,
            resource_data=resources,
            ua_data=user_agents,
        )

        rejected_preview = []
        if df_rejected is not None and not df_rejected.empty:
            rejected_preview = df_rejected.head(100).fillna("").to_dict(orient="records")

        return {
            "analysis_id": analysis_id,
            "metadata": metadata,
            "format_detection": format_info,
            "extracted_fields": extracted_fields,
            "extracted_fields_details": extracted_fields_details,
            "data_quality": quality_summary,
            "rejected_samples": rejected_preview,
            "general_stats": stats,
            "traffic_analysis": traffic,
            "status_analysis": status,
            "resource_analysis": resources,
            "user_agent_analysis": user_agents,
            "interpretations": interpretations,
            "charts": charts,
            "filters_applied": filters_applied,
        }

    def _extract_filter_options(self, df: pd.DataFrame) -> dict[str, Any]:
        if df.empty:
            return {"methods": [], "status_codes": [], "status_classes": [], "min_date": None, "max_date": None}
        methods = sorted(df["method"].dropna().astype(str).unique().tolist())
        codes = sorted([int(c) for c in df["status"].dropna().unique().tolist()])
        classes = sorted(df["status_class"].dropna().astype(str).unique().tolist())
        min_date = df["timestamp"].min().strftime("%Y-%m-%d") if df["timestamp"].notna().any() else None
        max_date = df["timestamp"].max().strftime("%Y-%m-%d") if df["timestamp"].notna().any() else None
        return {
            "methods": methods,
            "status_codes": codes,
            "status_classes": classes,
            "min_date": min_date,
            "max_date": max_date,
        }
