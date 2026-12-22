"""Moteur de parsing des journaux HTTP (Apache, Nginx et formats personnalisés)."""

from __future__ import annotations

import csv
import io
import re
from typing import Any

from app.services.format_detector import (
    APACHE_COMBINED_REGEX,
    APACHE_COMMON_REGEX,
    NGINX_EXTENDED_REGEX,
)


class CustomFormatConfigError(ValueError):
    """Erreur de configuration pour un format personnalisé invalide ou dangereux."""


# Protection basique anti-ReDoS contre les quantificateurs imbriqués catastrophiques
_REDOS_SUSPECT_PATTERN = re.compile(r"\((?:[^()\\]|\\.)*[+*](?:[^()\\]|\\.)*\)\s*[+*]")

CANONICAL_FIELDS = {
    "timestamp",
    "ip",
    "method",
    "url",
    "protocol",
    "status",
    "size",
    "referrer",
    "user_agent",
    "request",
    "request_time",
    "ident",
    "auth_user",
}


def compile_safe_custom_regex(pattern_str: str) -> re.Pattern[str]:
    """Valide et compile une expression régulière personnalisée à groupes nommés."""
    if not pattern_str or not pattern_str.strip():
        raise CustomFormatConfigError("L'expression régulière personnalisée ne peut pas être vide.")
    if len(pattern_str) > 1000:
        raise CustomFormatConfigError("L'expression régulière personnalisée dépasse 1000 caractères.")
    if _REDOS_SUSPECT_PATTERN.search(pattern_str):
        raise CustomFormatConfigError(
            "Expression régulière refusée : présence de quantificateurs imbriqués risquant un ralentissement critique (ReDoS)."
        )
    try:
        compiled = re.compile(pattern_str)
    except re.error as exc:
        raise CustomFormatConfigError(f"Expression régulière invalide : {exc}") from exc

    if not compiled.groupindex:
        raise CustomFormatConfigError(
            "L'expression régulière doit contenir au moins un groupe nommé, par exemple (?P<ip>\\S+) ou (?P<status>\\d{3})."
        )
    return compiled


def _split_http_request(request_str: str | None) -> tuple[str | None, str | None, str | None]:
    """Extrait méthode, URL et version de protocole depuis le champ HTTP request."""
    if not request_str:
        return None, None, None
    cleaned = request_str.strip()
    if not cleaned or cleaned == "-":
        return None, None, None

    parts = cleaned.split()
    if len(parts) >= 3:
        method = parts[0]
        protocol = parts[-1] if parts[-1].upper().startswith("HTTP/") else None
        url = " ".join(parts[1:-1]) if protocol else parts[1]
        return method, url, protocol
    if len(parts) == 2:
        if parts[1].upper().startswith("HTTP/"):
            return None, parts[0], parts[1]
        return parts[0], parts[1], None
    return None, None, None


def _clean_dash(value: str | None) -> str | None:
    """Convertit '-' ou chaîne vide en None sans inventer de valeur."""
    if value is None:
        return None
    stripped = str(value).strip()
    if stripped == "" or stripped == "-":
        return None
    return stripped


class LogParser:
    """Parse des lignes brutes selon le format Apache, Nginx ou personnalisé."""

    def parse_lines(
        self,
        lines: list[str],
        format_type: str,
        custom_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Parse toutes les lignes du fichier et retourne les enregistrements bruts structurés."""
        custom_config = custom_config or {}
        records: list[dict[str, Any]] = []
        extracted_fields: set[str] = set()

        if format_type == "custom_regex":
            compiled_regex = compile_safe_custom_regex(custom_config.get("regex", ""))
            return self._parse_with_regex(lines, compiled_regex, format_type)

        if format_type == "custom_delimited":
            return self._parse_delimited(lines, custom_config)

        # Formats Apache / Nginx standards
        for line_no, raw_line in enumerate(lines, start=1):
            stripped = raw_line.rstrip("\r\n")
            if not stripped.strip():
                records.append(
                    {
                        "line_number": line_no,
                        "raw_line": stripped,
                        "parsed_ok": False,
                        "parse_error": "Ligne vide",
                    }
                )
                continue

            match = None
            extra_raw = None
            if format_type in {"apache_combined", "nginx_combined"}:
                match = NGINX_EXTENDED_REGEX.match(stripped) or APACHE_COMBINED_REGEX.match(stripped)
            elif format_type in {"apache_common", "nginx_common"}:
                match = APACHE_COMMON_REGEX.match(stripped)
            else:
                raise CustomFormatConfigError(f"Format de log non pris en charge : {format_type}")

            if not match:
                records.append(
                    {
                        "line_number": line_no,
                        "raw_line": stripped,
                        "parsed_ok": False,
                        "parse_error": f"La ligne ne correspond pas à la structure attendue ({format_type})",
                    }
                )
                continue

            gd = match.groupdict()
            method, url, protocol = _split_http_request(gd.get("request"))
            extra_raw = _clean_dash(gd.get("extra"))
            request_time = None
            if extra_raw:
                rt_match = re.search(r"(?:rt=)?(\d+\.\d+)", extra_raw)
                if rt_match:
                    request_time = rt_match.group(1)

            rec: dict[str, Any] = {
                "line_number": line_no,
                "raw_line": stripped,
                "parsed_ok": True,
                "parse_error": None,
                "ip_raw": _clean_dash(gd.get("ip")),
                "ident": _clean_dash(gd.get("ident")),
                "auth_user": _clean_dash(gd.get("auth_user")),
                "timestamp_raw": _clean_dash(gd.get("timestamp")),
                "request_raw": _clean_dash(gd.get("request")),
                "method": method.upper() if method else None,
                "url": url,
                "protocol": protocol.upper() if protocol else None,
                "status_raw": _clean_dash(gd.get("status")),
                "size_raw": _clean_dash(gd.get("size")),
                "referrer": _clean_dash(gd.get("referrer")) if "referrer" in gd else None,
                "user_agent": _clean_dash(gd.get("user_agent")) if "user_agent" in gd else None,
                "request_time_raw": request_time,
            }
            for key, check_key in (
                ("ip", "ip_raw"),
                ("timestamp", "timestamp_raw"),
                ("method", "method"),
                ("url", "url"),
                ("protocol", "protocol"),
                ("status", "status_raw"),
                ("size", "size_raw"),
                ("referrer", "referrer"),
                ("user_agent", "user_agent"),
                ("request_time", "request_time_raw"),
            ):
                if rec.get(check_key) is not None:
                    extracted_fields.add(key)
            records.append(rec)

        return {
            "format_type": format_type,
            "total_lines": len(lines),
            "records": records,
            "extracted_fields": sorted(extracted_fields),
        }

    def _parse_with_regex(
        self,
        lines: list[str],
        compiled_regex: re.Pattern[str],
        format_type: str,
    ) -> dict[str, Any]:
        records: list[dict[str, Any]] = []
        extracted_fields: set[str] = set()

        for line_no, raw_line in enumerate(lines, start=1):
            stripped = raw_line.rstrip("\r\n")
            if not stripped.strip():
                records.append(
                    {
                        "line_number": line_no,
                        "raw_line": stripped,
                        "parsed_ok": False,
                        "parse_error": "Ligne vide",
                    }
                )
                continue

            match = compiled_regex.search(stripped)
            if not match:
                records.append(
                    {
                        "line_number": line_no,
                        "raw_line": stripped,
                        "parsed_ok": False,
                        "parse_error": "Aucune correspondance avec l'expression régulière personnalisée",
                    }
                )
                continue

            gd = match.groupdict()
            method = _clean_dash(gd.get("method"))
            url = _clean_dash(gd.get("url"))
            protocol = _clean_dash(gd.get("protocol"))
            if "request" in gd and (not method or not url):
                req_m, req_u, req_p = _split_http_request(gd.get("request"))
                method = method or req_m
                url = url or req_u
                protocol = protocol or req_p

            rec: dict[str, Any] = {
                "line_number": line_no,
                "raw_line": stripped,
                "parsed_ok": True,
                "parse_error": None,
                "ip_raw": _clean_dash(gd.get("ip")),
                "timestamp_raw": _clean_dash(gd.get("timestamp")),
                "request_raw": _clean_dash(gd.get("request")),
                "method": method.upper() if method else None,
                "url": url,
                "protocol": protocol.upper() if protocol else None,
                "status_raw": _clean_dash(gd.get("status")),
                "size_raw": _clean_dash(gd.get("size")),
                "referrer": _clean_dash(gd.get("referrer")),
                "user_agent": _clean_dash(gd.get("user_agent")),
                "request_time_raw": _clean_dash(gd.get("request_time")),
            }

            # Champs supplémentaires personnalisés éventuels
            for k, v in gd.items():
                if k not in CANONICAL_FIELDS and _clean_dash(v) is not None:
                    rec[f"extra_{k}"] = _clean_dash(v)
                    extracted_fields.add(k)

            for key, check_key in (
                ("ip", "ip_raw"),
                ("timestamp", "timestamp_raw"),
                ("method", "method"),
                ("url", "url"),
                ("protocol", "protocol"),
                ("status", "status_raw"),
                ("size", "size_raw"),
                ("referrer", "referrer"),
                ("user_agent", "user_agent"),
                ("request_time", "request_time_raw"),
            ):
                if rec.get(check_key) is not None:
                    extracted_fields.add(key)
            records.append(rec)

        return {
            "format_type": format_type,
            "total_lines": len(lines),
            "records": records,
            "extracted_fields": sorted(extracted_fields),
        }

    def _parse_delimited(self, lines: list[str], custom_config: dict[str, Any]) -> dict[str, Any]:
        delimiter = custom_config.get("delimiter", "|")
        if delimiter == "\\t":
            delimiter = "\t"
        if not delimiter or len(delimiter) > 3:
            raise CustomFormatConfigError("Délimiteur personnalisé invalide.")

        has_header = bool(custom_config.get("has_header", False))
        field_mapping: list[str] = custom_config.get("field_mapping") or []
        if not field_mapping:
            raise CustomFormatConfigError(
                "Le mappage des colonnes est requis pour un format personnalisé à délimiteur."
            )

        records: list[dict[str, Any]] = []
        extracted_fields: set[str] = set()

        for line_no, raw_line in enumerate(lines, start=1):
            stripped = raw_line.rstrip("\r\n")
            if not stripped.strip():
                records.append(
                    {
                        "line_number": line_no,
                        "raw_line": stripped,
                        "parsed_ok": False,
                        "parse_error": "Ligne vide",
                    }
                )
                continue

            if has_header and line_no == 1:
                continue

            try:
                cols = next(csv.reader(io.StringIO(stripped), delimiter=delimiter))
            except Exception:
                cols = stripped.split(delimiter)

            if len(cols) < len(field_mapping):
                records.append(
                    {
                        "line_number": line_no,
                        "raw_line": stripped,
                        "parsed_ok": False,
                        "parse_error": (
                            f"Nombre de colonnes insuffisant ({len(cols)} trouvées, {len(field_mapping)} attendues)"
                        ),
                    }
                )
                continue

            mapped: dict[str, str | None] = {}
            for idx, field_name in enumerate(field_mapping):
                if idx < len(cols):
                    mapped[field_name] = _clean_dash(cols[idx])

            method = mapped.get("method")
            url = mapped.get("url")
            protocol = mapped.get("protocol")
            if mapped.get("request") and (not method or not url):
                req_m, req_u, req_p = _split_http_request(mapped.get("request"))
                method = method or req_m
                url = url or req_u
                protocol = protocol or req_p

            rec: dict[str, Any] = {
                "line_number": line_no,
                "raw_line": stripped,
                "parsed_ok": True,
                "parse_error": None,
                "ip_raw": mapped.get("ip"),
                "timestamp_raw": mapped.get("timestamp"),
                "request_raw": mapped.get("request"),
                "method": method.upper() if method else None,
                "url": url,
                "protocol": protocol.upper() if protocol else None,
                "status_raw": mapped.get("status"),
                "size_raw": mapped.get("size"),
                "referrer": mapped.get("referrer"),
                "user_agent": mapped.get("user_agent"),
                "request_time_raw": mapped.get("request_time"),
            }
            for key, check_key in (
                ("ip", "ip_raw"),
                ("timestamp", "timestamp_raw"),
                ("method", "method"),
                ("url", "url"),
                ("protocol", "protocol"),
                ("status", "status_raw"),
                ("size", "size_raw"),
                ("referrer", "referrer"),
                ("user_agent", "user_agent"),
                ("request_time", "request_time_raw"),
            ):
                if rec.get(check_key) is not None:
                    extracted_fields.add(key)
            records.append(rec)

        return {
            "format_type": "custom_delimited",
            "total_lines": len(lines),
            "records": records,
            "extracted_fields": sorted(extracted_fields),
        }
