"""Détection automatique du format des journaux serveur HTTP."""

from __future__ import annotations

import re
from typing import Any


# Définitions canoniques des formats supportés
APACHE_COMMON_REGEX = re.compile(
    r'^(?P<ip>\S+)\s+(?P<ident>\S+)\s+(?P<auth_user>\S+)\s+\[(?P<timestamp>[^\]]+)\]\s+"(?P<request>[^"]*)"\s+(?P<status>\S+)\s+(?P<size>\S+)\s*$'
)

APACHE_COMBINED_REGEX = re.compile(
    r'^(?P<ip>\S+)\s+(?P<ident>\S+)\s+(?P<auth_user>\S+)\s+\[(?P<timestamp>[^\]]+)\]\s+"(?P<request>[^"]*)"\s+(?P<status>\S+)\s+(?P<size>\S+)\s+"(?P<referrer>[^"]*)"\s+"(?P<user_agent>[^"]*)"\s*$'
)

# Nginx étendu avec champs complémentaires fréquents (ex. request_time, upstream_time, x-forwarded-for)
NGINX_EXTENDED_REGEX = re.compile(
    r'^(?P<ip>\S+)\s+(?P<ident>\S+)\s+(?P<auth_user>\S+)\s+\[(?P<timestamp>[^\]]+)\]\s+"(?P<request>[^"]*)"\s+(?P<status>\S+)\s+(?P<size>\S+)\s+"(?P<referrer>[^"]*)"\s+"(?P<user_agent>[^"]*)"\s+(?P<extra>.+)$'
)

# Format clé=valeur (ex: timestamp=... ip=... method=... url=... status=... size=...)
KEY_VALUE_TOKEN_REGEX = re.compile(r'(\w+)=("([^"]*)"|\S+)')

FIELD_DESCRIPTIONS_FR = {
    "timestamp": "Horodatage de la requête reçue par le serveur (date, heure et fuseau horaire).",
    "ip": "Adresse IP du client (immédiatement anonymisée avant affichage ou export).",
    "method": "Méthode HTTP employée (GET, POST, HEAD, PUT, DELETE, etc.).",
    "url": "Ressource ou chemin URL demandé par le client.",
    "protocol": "Version du protocole HTTP utilisée (ex. HTTP/1.1, HTTP/2.0).",
    "status": "Code de statut HTTP retourné par le serveur (200, 301, 404, 500, etc.).",
    "size": "Taille du corps de la réponse en octets (hors en-têtes dans la plupart des formats).",
    "referrer": "URL d'origine transmise via l'en-tête HTTP Referer (lorsqu'elle est présente).",
    "user_agent": "Chaîne User-Agent déclarée par le client (navigateur, outil ou robot).",
    "ident": "Identifiant client RFC 1413 (généralement absent et représenté par '-').",
    "auth_user": "Utilisateur authentifié HTTP Basic/Digest (généralement '-' sans authentification).",
    "request_time": "Durée de traitement côté serveur (champ étendu Nginx lorsque disponible).",
}

FORMAT_CATALOG = {
    "apache_combined": {
        "id": "apache_combined",
        "label": "Apache Combined Log Format",
        "description": (
            "Format combiné standard Apache incluant l'adresse IP, l'horodatage, la requête HTTP, "
            "le code de statut, la taille de réponse, le Referer et le User-Agent."
        ),
        "fields": ["ip", "ident", "auth_user", "timestamp", "method", "url", "protocol", "status", "size", "referrer", "user_agent"],
    },
    "apache_common": {
        "id": "apache_common",
        "label": "Apache Common Log Format (CLF)",
        "description": (
            "Format commun minimal (7 champs) sans Referer ni User-Agent. "
            "Les indicateurs de navigateurs ou de provenance ne peuvent donc pas être calculés."
        ),
        "fields": ["ip", "ident", "auth_user", "timestamp", "method", "url", "protocol", "status", "size"],
    },
    "nginx_combined": {
        "id": "nginx_combined",
        "label": "Nginx Access Log (Combined)",
        "description": (
            "Journal d'accès Nginx au format combiné (avec ou sans métriques complémentaires telles que request_time)."
        ),
        "fields": ["ip", "ident", "auth_user", "timestamp", "method", "url", "protocol", "status", "size", "referrer", "user_agent"],
    },
    "nginx_common": {
        "id": "nginx_common",
        "label": "Nginx Access Log (Common)",
        "description": (
            "Journal d'accès Nginx compact sans en-têtes Referer ni User-Agent."
        ),
        "fields": ["ip", "ident", "auth_user", "timestamp", "method", "url", "protocol", "status", "size"],
    },
    "custom_delimited": {
        "id": "custom_delimited",
        "label": "Format personnalisé à délimiteur",
        "description": (
            "Fichier structuré par séparateur (virgule, point-virgule, pipe '|' ou tabulation) "
            "avec correspondance configurable des colonnes."
        ),
        "fields": [],
    },
    "custom_regex": {
        "id": "custom_regex",
        "label": "Format personnalisé par expression régulière",
        "description": (
            "Format défini manuellement par expression régulière à groupes nommés."
        ),
        "fields": [],
    },
}


def _infer_delimited_format(sample_lines: list[str]) -> dict[str, Any] | None:
    """Tente de détecter un journal personnalisé structuré par délimiteur (|, ;, \\t, ,)."""
    candidates = ["|", "\t", ";", ","]
    best = None

    for delim in candidates:
        counts = [len(line.split(delim)) for line in sample_lines if line.strip()]
        if not counts:
            continue
        first_count = counts[0]
        if first_count < 4:
            continue
        consistent = sum(1 for c in counts if c == first_count)
        ratio = consistent / len(counts)
        if ratio < 0.75:
            continue

        header_tokens = [tok.strip().lower() for tok in sample_lines[0].split(delim)]
        known_aliases = {
            "timestamp": {"timestamp", "time", "date", "datetime", "date_heure", "horodatage"},
            "ip": {"ip", "client_ip", "remote_addr", "host", "adresse_ip"},
            "method": {"method", "http_method", "methode", "verb"},
            "url": {"url", "uri", "path", "resource", "ressource", "request_uri"},
            "status": {"status", "status_code", "code", "http_status"},
            "size": {"size", "bytes", "body_bytes_sent", "taille", "response_size"},
            "referrer": {"referrer", "referer", "http_referer"},
            "user_agent": {"user_agent", "ua", "http_user_agent", "agent"},
            "protocol": {"protocol", "proto", "http_version"},
        }

        mapping: list[str] = []
        matched_header = False
        for idx, tok in enumerate(header_tokens):
            mapped = f"col_{idx}"
            for canonical, aliases in known_aliases.items():
                if tok in aliases:
                    mapped = canonical
                    matched_header = True
                    break
            mapping.append(mapped)

        has_header = matched_header
        if not has_header:
            # Inférence heuristique des colonnes sur les premières données
            mapping = _infer_columns_by_content(sample_lines[0].split(delim))

        recognized = [col for col in mapping if not col.startswith("col_")]
        if len(recognized) >= 3:
            score = round(min(92.0, ratio * 75 + len(recognized) * 3), 1)
            candidate = {
                "delimiter": delim,
                "has_header": has_header,
                "field_mapping": mapping,
                "recognized_fields": recognized,
                "confidence": score,
                "consistency_ratio": round(ratio * 100, 1),
            }
            if best is None or candidate["confidence"] > best["confidence"]:
                best = candidate

    return best


def _infer_columns_by_content(tokens: list[str]) -> list[str]:
    """Associe heuristiquement des colonnes sans en-tête à des champs HTTP connus."""
    mapping: list[str] = []
    ip_re = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$|^[0-9a-fA-F:]+$")
    method_set = {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "CONNECT", "TRACE"}
    status_re = re.compile(r"^[1-5]\d{2}$")
    date_hint_re = re.compile(r"\d{4}[-/]\d{2}[-/]\d{2}|\d{2}/[A-Za-z]{3}/\d{4}")

    used: set[str] = set()
    for idx, raw_tok in enumerate(tokens):
        tok = raw_tok.strip().strip('"')
        if "timestamp" not in used and date_hint_re.search(tok):
            mapping.append("timestamp")
            used.add("timestamp")
        elif "ip" not in used and ip_re.match(tok):
            mapping.append("ip")
            used.add("ip")
        elif "method" not in used and tok.upper() in method_set:
            mapping.append("method")
            used.add("method")
        elif "status" not in used and status_re.match(tok):
            mapping.append("status")
            used.add("status")
        elif "url" not in used and tok.startswith("/"):
            mapping.append("url")
            used.add("url")
        elif "size" not in used and tok.isdigit():
            mapping.append("size")
            used.add("size")
        elif "protocol" not in used and tok.upper().startswith("HTTP/"):
            mapping.append("protocol")
            used.add("protocol")
        elif "user_agent" not in used and ("Mozilla" in tok or "bot" in tok.lower() or "curl" in tok.lower()):
            mapping.append("user_agent")
            used.add("user_agent")
        else:
            mapping.append(f"col_{idx}")
    return mapping


class FormatDetector:
    """Inspecte un échantillon de lignes d'un fichier de logs et identifie le format le plus probable."""

    def detect(self, lines: list[str], filename: str = "") -> dict[str, Any]:
        """Analyse jusqu'à 100 lignes non vides pour estimer le format et le niveau de confiance."""
        sample = [line.rstrip("\r\n") for line in lines if line.strip()][:100]
        if not sample:
            return {
                "detected_format": "unknown",
                "format_label": "Format non reconnu (fichier vide)",
                "confidence": 0.0,
                "reliable": False,
                "explanation": "Aucune ligne non vide n'a pu être inspectée.",
                "limitations": ["Le fichier ne contient pas de données analysables."],
                "detected_fields": [],
                "field_descriptions": {},
                "sample_match_stats": {},
                "custom_suggestion": None,
                "available_formats": list(FORMAT_CATALOG.values()),
            }

        total = len(sample)
        nginx_ext_matches = sum(1 for ln in sample if NGINX_EXTENDED_REGEX.match(ln))
        combined_matches = sum(1 for ln in sample if APACHE_COMBINED_REGEX.match(ln))
        common_matches = sum(1 for ln in sample if APACHE_COMMON_REGEX.match(ln))

        filename_lower = filename.lower()
        is_nginx_hint = "nginx" in filename_lower
        is_apache_hint = "apache" in filename_lower or "httpd" in filename_lower

        stats = {
            "sampled_lines": total,
            "combined_matches": combined_matches,
            "common_matches": common_matches,
            "nginx_extended_matches": nginx_ext_matches,
        }

        # 1. Nginx étendu (champs supplémentaires en fin de ligne)
        if nginx_ext_matches / total >= 0.5:
            conf = round((nginx_ext_matches / total) * 100, 1)
            fields = FORMAT_CATALOG["nginx_combined"]["fields"] + ["request_time"]
            limitations = [
                f"{nginx_ext_matches} ligne(s) sur {total} correspondent à une syntaxe Nginx étendue.",
            ]
            if conf < 90:
                limitations.append(
                    "Certaines lignes de l'échantillon s'écartent du motif principal et seront isolées lors du nettoyage."
                )
            return self._build_result(
                fmt_id="nginx_combined",
                confidence=conf,
                fields=fields,
                explanation=(
                    f"Format détecté : Nginx Access Log (Combined étendu) avec {nginx_ext_matches}/{total} "
                    f"lignes conformes dans l'échantillon ({conf} %)."
                ),
                limitations=limitations,
                stats=stats,
            )

        # 2. Combined standard (Apache Combined / Nginx Combined ont la même syntaxe par défaut)
        if combined_matches / total >= 0.5:
            conf = round((combined_matches / total) * 100, 1)
            if is_nginx_hint and not is_apache_hint:
                fmt_id = "nginx_combined"
                hint_note = "Le nom du fichier évoque Nginx ; la syntaxe Combined est identique à celle d'Apache Combined."
            else:
                fmt_id = "apache_combined"
                hint_note = (
                    "Remarque : les formats Apache Combined et Nginx Combined partagent exactement la même "
                    "structure à 9 champs par défaut. Vous pouvez basculer manuellement entre les deux si nécessaire."
                )

            fields = FORMAT_CATALOG[fmt_id]["fields"]
            limitations = [hint_note]
            if conf < 95:
                limitations.append(
                    f"{total - combined_matches} ligne(s) sur {total} n'ont pas correspondu à la structure Combined."
                )
            return self._build_result(
                fmt_id=fmt_id,
                confidence=conf,
                fields=fields,
                explanation=(
                    f"Format détecté : {FORMAT_CATALOG[fmt_id]['label']} ({combined_matches}/{total} lignes reconnues, "
                    f"soit {conf} % de correspondance)."
                ),
                limitations=limitations,
                stats=stats,
            )

        # 3. Common Log Format (Apache Common / Nginx Common)
        if common_matches / total >= 0.5:
            conf = round((common_matches / total) * 100, 1)
            fmt_id = "nginx_common" if (is_nginx_hint and not is_apache_hint) else "apache_common"
            fields = FORMAT_CATALOG[fmt_id]["fields"]
            limitations = [
                "Ce format Common (CLF) ne contient ni Referer ni User-Agent : l'analyse des navigateurs, OS et robots ne sera pas disponible.",
                "Apache Common et Nginx Common partagent la même syntaxe de base.",
            ]
            if conf < 95:
                limitations.append(
                    f"{total - common_matches} ligne(s) sur {total} présentent une structure différente ou malformée."
                )
            return self._build_result(
                fmt_id=fmt_id,
                confidence=conf,
                fields=fields,
                explanation=(
                    f"Format détecté : {FORMAT_CATALOG[fmt_id]['label']} ({common_matches}/{total} lignes reconnues, "
                    f"soit {conf} %)."
                ),
                limitations=limitations,
                stats=stats,
            )

        # 4. Format personnalisé à délimiteur (CSV, TSV, pipe |, point-virgule ;)
        delimited = _infer_delimited_format(sample)
        if delimited is not None:
            fields = delimited["recognized_fields"]
            limitations = [
                f"Séparateur détecté automatiquement : '{delimited['delimiter']}' (cohérence de colonnes : {delimited['consistency_ratio']} %).",
                "Vérifiez le mappage des colonnes avant de lancer l'analyse et ajustez-le si un champ est mal associé.",
            ]
            return self._build_result(
                fmt_id="custom_delimited",
                confidence=delimited["confidence"],
                fields=fields,
                explanation=(
                    f"Format personnalisé structuré par délimiteur '{delimited['delimiter']}' détecté avec "
                    f"{len(fields)} champ(s) HTTP identifié(s) ({', '.join(fields)})."
                ),
                limitations=limitations,
                stats=stats,
                custom_suggestion={
                    "mode": "delimited",
                    "delimiter": delimited["delimiter"],
                    "has_header": delimited["has_header"],
                    "field_mapping": delimited["field_mapping"],
                },
            )

        # 5. Format non reconnu avec certitude -> guidage manuel
        return {
            "detected_format": "unknown",
            "format_label": "Format non reconnu automatiquement",
            "confidence": 0.0,
            "reliable": False,
            "explanation": (
                "Aucune des structures HTTP standards (Apache Common/Combined, Nginx, CSV/délimiteur structuré) "
                "n'a atteint un seuil de reconnaissance suffisant sur les premières lignes."
            ),
            "limitations": [
                "Le fichier peut utiliser un format serveur spécifique, contenir majoritairement des lignes corrompues ou ne pas être un journal HTTP.",
                "Sélectionnez un format manuellement ou configurez un format personnalisé (expression régulière ou séparateur de colonnes) ci-dessous.",
            ],
            "detected_fields": [],
            "field_descriptions": {},
            "sample_match_stats": stats,
            "custom_suggestion": None,
            "available_formats": list(FORMAT_CATALOG.values()),
        }

    def _build_result(
        self,
        fmt_id: str,
        confidence: float,
        fields: list[str],
        explanation: str,
        limitations: list[str],
        stats: dict[str, Any],
        custom_suggestion: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        meta = FORMAT_CATALOG[fmt_id]
        descriptions = {f: FIELD_DESCRIPTIONS_FR.get(f, "Champ complémentaire extrait du journal.") for f in fields}
        return {
            "detected_format": fmt_id,
            "format_label": meta["label"],
            "format_description": meta["description"],
            "confidence": confidence,
            "reliable": confidence >= 60.0,
            "explanation": explanation,
            "limitations": limitations,
            "detected_fields": fields,
            "field_descriptions": descriptions,
            "sample_match_stats": stats,
            "custom_suggestion": custom_suggestion,
            "available_formats": list(FORMAT_CATALOG.values()),
        }
