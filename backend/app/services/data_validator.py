"""Validation des enregistrements extraits et normalisation des types."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from dateutil import parser as dateutil_parser


_APACHE_TS_FORMAT = "%d/%b/%Y:%H:%M:%S %z"
_APACHE_TS_NAIVE_FORMAT = "%d/%b/%Y:%H:%M:%S"

VALID_HTTP_METHODS = {
    "GET",
    "POST",
    "PUT",
    "DELETE",
    "PATCH",
    "HEAD",
    "OPTIONS",
    "CONNECT",
    "TRACE",
    "PROPFIND",
}


def parse_log_timestamp(ts_raw: str | None) -> datetime | None:
    """Parse et normalise un horodatage HTTP vers UTC."""
    if not ts_raw:
        return None
    text = str(ts_raw).strip()
    if not text:
        return None

    # Chemin rapide pour le format standard Apache / Nginx
    for fmt in (_APACHE_TS_FORMAT, _APACHE_TS_NAIVE_FORMAT):
        try:
            dt = datetime.strptime(text, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            else:
                dt = dt.astimezone(timezone.utc)
            if 1990 <= dt.year <= 2100:
                return dt
            return None
        except ValueError:
            pass

    # Fallback flexible via dateutil pour les formats personnalisés (ISO, etc.)
    try:
        dt = dateutil_parser.parse(text, fuzzy=False)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        if 1990 <= dt.year <= 2100:
            return dt
        return None
    except (ValueError, TypeError, OverflowError):
        return None


def parse_http_status(status_raw: str | None) -> int | None:
    """Valide qu'un code de statut HTTP est un entier compris entre 100 et 599."""
    if status_raw is None:
        return None
    text = str(status_raw).strip()
    if not text.isdigit():
        return None
    code = int(text)
    if 100 <= code <= 599:
        return code
    return None


def parse_response_size(size_raw: str | None) -> tuple[int | None, bool]:
    """
    Convertit la taille de réponse en entier positif ou None.
    Retourne (valeur, est_invalide). '-' ou None donne (None, False).
    """
    if size_raw is None:
        return None, False
    text = str(size_raw).strip()
    if text == "" or text == "-":
        return None, False
    try:
        val = int(float(text))
        if val < 0:
            return None, True
        return val, False
    except ValueError:
        return None, True


def parse_request_time(rt_raw: str | None) -> float | None:
    """Convertit un temps de réponse (request_time) en flottant positif."""
    if rt_raw is None:
        return None
    try:
        val = float(str(rt_raw).strip())
        return round(val, 6) if val >= 0 else None
    except ValueError:
        return None


def validate_record(record: dict[str, Any], require_method: bool = True) -> tuple[bool, str | None]:
    """
    Valide les champs obligatoires d'un enregistrement parsé.
    Retourne (est_valide, motif_rejet_fr).
    """
    if not record.get("parsed_ok"):
        return False, record.get("parse_error") or "Ligne malformée"

    if not record.get("timestamp_raw"):
        return False, "Champ obligatoire manquant : horodatage"

    dt = parse_log_timestamp(record.get("timestamp_raw"))
    if dt is None:
        return False, "Horodatage invalide ou illisible"

    if not record.get("url"):
        return False, "Champ obligatoire manquant : URL ou ressource demandée"

    if require_method:
        method = record.get("method")
        if not method:
            return False, "Champ obligatoire manquant : méthode HTTP"
        if method not in VALID_HTTP_METHODS and not method.isalpha():
            return False, f"Méthode HTTP invalide ({method})"

    if record.get("status_raw") is None:
        return False, "Champ obligatoire manquant : code de statut HTTP"

    status = parse_http_status(record.get("status_raw"))
    if status is None:
        return False, f"Code de statut HTTP invalide ({record.get('status_raw')})"

    return True, None
