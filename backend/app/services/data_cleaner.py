"""Pipeline de nettoyage, déduplication justifiée, anonymisation et contrôle qualité."""

from __future__ import annotations

from collections import Counter
from typing import Any
import pandas as pd

from app.services.data_validator import (
    parse_http_status,
    parse_log_timestamp,
    parse_request_time,
    parse_response_size,
    validate_record,
)
from app.utils.anonymizer import IpAnonymizer


class DataCleaner:
    """Nettoie les enregistrements parsés et produit un rapport détaillé de qualité des données."""

    def __init__(self, anonymizer: IpAnonymizer):
        self.anonymizer = anonymizer

    def clean(
        self,
        parsed_result: dict[str, Any],
        deduplicate_exact_lines: bool = True,
    ) -> dict[str, Any]:
        """Valide, nettoie, anonymise et contrôle la qualité des données extraites."""
        raw_records: list[dict[str, Any]] = parsed_result["records"]
        total_original_lines = parsed_result["total_lines"]
        extracted_fields: list[str] = parsed_result["extracted_fields"]
        require_method = "method" in extracted_fields or parsed_result["format_type"] in {
            "apache_common",
            "apache_combined",
            "nginx_common",
            "nginx_combined",
        }

        valid_rows: list[dict[str, Any]] = []
        rejected_rows: list[dict[str, Any]] = []
        rejection_reasons: Counter[str] = Counter()

        seen_raw_lines: set[str] = set()
        duplicates_detected = 0
        duplicates_removed = 0
        invalid_size_count = 0

        for rec in raw_records:
            line_no = rec["line_number"]
            raw_line = rec["raw_line"]

            is_valid, reason = validate_record(rec, require_method=require_method)
            if not is_valid:
                # Ne compter les lignes vides que dans les lignes originales, tout en les isolant
                final_reason = reason or "Enregistrement invalide"
                rejection_reasons[final_reason] += 1
                rejected_rows.append(
                    {
                        "line_number": line_no,
                        "reason": final_reason,
                        "raw_line": raw_line[:500],
                    }
                )
                continue

            # Détection des doublons exacts (lignes rigoureusement identiques)
            if raw_line in seen_raw_lines:
                duplicates_detected += 1
                if deduplicate_exact_lines:
                    duplicates_removed += 1
                    dup_reason = "Doublon exact détecté (ligne strictement identique déjà présente)"
                    rejection_reasons[dup_reason] += 1
                    rejected_rows.append(
                        {
                            "line_number": line_no,
                            "reason": dup_reason,
                            "raw_line": raw_line[:500],
                        }
                    )
                    continue
            else:
                seen_raw_lines.add(raw_line)

            dt = parse_log_timestamp(rec.get("timestamp_raw"))
            status = parse_http_status(rec.get("status_raw"))
            size_val, size_invalid = parse_response_size(rec.get("size_raw"))
            if size_invalid:
                invalid_size_count += 1

            request_time = parse_request_time(rec.get("request_time_raw"))
            client_id = self.anonymizer.anonymize(rec.get("ip_raw"))

            url_full = str(rec["url"]).strip()
            url_path = url_full.split("?", 1)[0] if url_full else None

            row = {
                "line_number": line_no,
                "timestamp": dt.isoformat() if dt else None,
                "client_id": client_id,
                "method": rec.get("method"),
                "url": url_full,
                "url_path": url_path,
                "protocol": rec.get("protocol"),
                "status": status,
                "status_class": f"{status // 100}xx" if status else None,
                "size": size_val,
                "referrer": rec.get("referrer"),
                "user_agent": rec.get("user_agent"),
                "request_time": request_time,
            }
            valid_rows.append(row)

        df_valid = pd.DataFrame(valid_rows)
        if not df_valid.empty:
            df_valid["timestamp"] = pd.to_datetime(df_valid["timestamp"], utc=True)
            df_valid["status"] = df_valid["status"].astype("Int64")
            df_valid["size"] = pd.to_numeric(df_valid["size"], errors="coerce")
            df_valid["request_time"] = pd.to_numeric(df_valid["request_time"], errors="coerce")
            df_valid = df_valid.sort_values("timestamp", kind="mergesort").reset_index(drop=True)
        else:
            df_valid = pd.DataFrame(
                columns=[
                    "line_number",
                    "timestamp",
                    "client_id",
                    "method",
                    "url",
                    "url_path",
                    "protocol",
                    "status",
                    "status_class",
                    "size",
                    "referrer",
                    "user_agent",
                    "request_time",
                ]
            )

        df_rejected = pd.DataFrame(rejected_rows, columns=["line_number", "reason", "raw_line"])

        valid_count = int(len(df_valid))
        discarded_count = int(len(df_rejected))
        invalid_records = max(0, discarded_count - duplicates_removed)

        # Comptage des champs manquants sur les enregistrements valides
        tracked_optional = ["client_id", "method", "protocol", "size", "referrer", "user_agent"]
        missing_breakdown: dict[str, int] = {}
        records_with_missing_fields = 0
        if not df_valid.empty:
            missing_mask = pd.Series(False, index=df_valid.index)
            relevant_cols = [c for c in tracked_optional if c in extracted_fields or (c == "client_id" and "ip" in extracted_fields)]
            for col in relevant_cols:
                col_missing = int(df_valid[col].isna().sum())
                missing_breakdown[col] = col_missing
                missing_mask = missing_mask | df_valid[col].isna()
            # Vérifier aussi 'size' même si toujours attendu en HTTP
            if "size" not in relevant_cols:
                size_missing = int(df_valid["size"].isna().sum())
                if size_missing > 0:
                    missing_breakdown["size"] = size_missing
                    missing_mask = missing_mask | df_valid["size"].isna()
            records_with_missing_fields = int(missing_mask.sum())

        cleaning_success_rate = round((valid_count / total_original_lines) * 100, 2) if total_original_lines > 0 else 0.0

        reasons_list = [
            {
                "reason": reason,
                "count": count,
                "percentage": round((count / discarded_count) * 100, 2) if discarded_count > 0 else 0.0,
            }
            for reason, count in rejection_reasons.most_common()
        ]

        cleaning_operations = [
            {
                "step": "Validation syntaxique et structurelle",
                "description": (
                    "Chaque ligne brute a été comparée au format sélectionné ; les lignes vides ou ne respectant pas "
                    "la structure attendue ont été isolées avec leur motif exact."
                ),
            },
            {
                "step": "Normalisation temporelle (UTC / ISO-8601)",
                "description": (
                    "Les horodatages valides ont été convertis en objets datetime UTC normalisés ; les dates illisibles "
                    "ou hors plage (1990–2100) ont été rejetées."
                ),
            },
            {
                "step": "Contrôle des codes HTTP et typage numérique",
                "description": (
                    "Seuls les codes de statut entiers compris entre 100 et 599 ont été conservés. "
                    f"Les tailles manquantes ('-') ou invalides ({invalid_size_count} détectée(s)) restent à valeur nulle "
                    "afin de ne jamais fausser la moyenne par des zéros artificiels."
                ),
            },
            {
                "step": "Déduplication justifiée des lignes identiques",
                "description": (
                    f"{duplicates_detected} doublon(s) exact(s) de ligne complète ont été détectés "
                    f"({duplicates_removed} écarté(s)) afin d'éviter le double comptage lors d'exports ou de fusions de journaux. "
                    "Les requêtes légitimes survenant dans la même seconde mais différant par un champ ne sont pas supprimées."
                ),
            },
            {
                "step": "Anonymisation cryptographique des adresses IP",
                "description": (
                    "Toutes les adresses IP brutes ont été transformées en pseudonymes HMAC-SHA256 irréversibles "
                    "(ex. client_a1b2c3d4e5f6) avant stockage analytique, affichage ou export."
                ),
            },
        ]

        quality_summary = {
            "total_original_lines": total_original_lines,
            "valid_records": valid_count,
            "invalid_records": invalid_records,
            "discarded_records": discarded_count,
            "records_with_missing_fields": records_with_missing_fields,
            "missing_fields_breakdown": missing_breakdown,
            "invalid_size_values": invalid_size_count,
            "duplicates_detected": duplicates_detected,
            "duplicates_removed": duplicates_removed,
            "cleaning_success_rate": cleaning_success_rate,
            "rejection_reasons": reasons_list,
            "cleaning_operations": cleaning_operations,
            "anonymization_applied": "ip" in extracted_fields,
            "raw_file_preserved": True,
        }

        return {
            "df_valid": df_valid,
            "df_rejected": df_rejected,
            "quality_summary": quality_summary,
        }
