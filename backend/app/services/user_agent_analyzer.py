"""Analyse des chaînes User-Agent, navigateurs, OS et robots avec limites méthodologiques."""

from __future__ import annotations

import re
from typing import Any
import pandas as pd


BOT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Googlebot", re.compile(r"googlebot|adsbot-google|mediapartners-google", re.I)),
    ("Bingbot", re.compile(r"bingbot|msnbot", re.I)),
    ("DuckDuckBot", re.compile(r"duckduckbot", re.I)),
    ("YandexBot", re.compile(r"yandexbot", re.I)),
    ("Baiduspider", re.compile(r"baiduspider", re.I)),
    ("AhrefsBot", re.compile(r"ahrefsbot", re.I)),
    ("SemrushBot", re.compile(r"semrushbot", re.I)),
    ("GPTBot / IA", re.compile(r"gptbot|chatgpt-user|claudebot|anthropic-ai", re.I)),
    ("cURL / Script HTTP", re.compile(r"\bcurl/|\bwget/|python-requests|httpx|aiohttp|java/|go-http-client", re.I)),
    ("Outil de monitoring / sécurité", re.compile(r"uptimerobot|pingdom|nagios|zabbix|nmap|nikto|sqlmap|zgrab|masscan", re.I)),
    ("Autre robot / crawler déclaré", re.compile(r"\bbot\b|crawler|spider|scraper|headless|slurp|lighthouse", re.I)),
]


def classify_user_agent(ua: str | None) -> dict[str, str]:
    """Classe une chaîne User-Agent de façon prudente sans jamais affirmer l'identité humaine réelle."""
    if not ua or not str(ua).strip():
        return {
            "browser": "Non renseigné",
            "os": "Non renseigné",
            "client_category": "Indéterminé",
            "bot_name": "",
        }

    text = str(ua).strip()

    # 1. Détection d'automates / bots / scripts identifiables
    for bot_label, pattern in BOT_PATTERNS:
        if pattern.search(text):
            return {
                "browser": bot_label,
                "os": _detect_os(text),
                "client_category": "Automatisé / Robot déclaré",
                "bot_name": bot_label,
            }

    # 2. Détection de navigateur déclaré
    browser = "Autre client"
    if re.search(r"Edg/|Edge/", text):
        browser = "Microsoft Edge"
    elif re.search(r"OPR/|Opera", text):
        browser = "Opera"
    elif re.search(r"Firefox/", text) and not re.search(r"Seamonkey", text):
        browser = "Mozilla Firefox"
    elif re.search(r"Chromium/", text):
        browser = "Chromium"
    elif re.search(r"Chrome/|CriOS/", text):
        browser = "Google Chrome"
    elif re.search(r"Safari/", text) and not re.search(r"Chrome/|Chromium", text):
        browser = "Apple Safari"
    elif re.search(r"MSIE|Trident/", text):
        browser = "Internet Explorer"
    elif re.search(r"PostmanRuntime|Insomnia", text, re.I):
        return {
            "browser": "Client API (Postman/Insomnia)",
            "os": _detect_os(text),
            "client_category": "Automatisé / Outil technique",
            "bot_name": "Client API",
        }

    category = (
        "Navigateur déclaré (trafic présumé interactif)"
        if browser != "Autre client"
        else "Indéterminé"
    )
    return {
        "browser": browser,
        "os": _detect_os(text),
        "client_category": category,
        "bot_name": "",
    }


def _detect_os(text: str) -> str:
    if re.search(r"Windows NT|Win64|Win32|Windows", text, re.I):
        return "Windows"
    if re.search(r"iPhone|iPad|iOS", text, re.I):
        return "iOS"
    if re.search(r"Android", text, re.I):
        return "Android"
    if re.search(r"Mac OS X|Macintosh", text, re.I):
        return "macOS"
    if re.search(r"Linux|Ubuntu|Debian|X11", text, re.I):
        return "Linux"
    return "Autre / Non spécifié"


class UserAgentAnalyzer:
    """Analyse la distribution des User-Agents lorsque le champ est disponible."""

    def analyze(self, df: pd.DataFrame) -> dict[str, Any]:
        """Calcule navigateurs, OS, bots et catégories avec avertissement sur les limites."""
        if df.empty or "user_agent" not in df.columns or df["user_agent"].dropna().empty:
            return {
                "available": False,
                "reason": (
                    "Le champ User-Agent est absent ou entièrement vide dans ce jeu de logs "
                    "(ex. format Apache Common CLF). L'analyse des navigateurs, OS et robots n'est donc pas réalisable."
                ),
                "total_with_ua": 0,
                "browsers": [],
                "operating_systems": [],
                "bots": [],
                "client_categories": [],
                "top_user_agents": [],
                "limitation_notice": (
                    "La classification par User-Agent repose uniquement sur un en-tête HTTP déclaratif "
                    "facilement modifiable (spoofing) et ne prouve jamais qu'une requête provient d'un humain réel."
                ),
            }

        ua_series = df["user_agent"].dropna().astype(str)
        total_ua = int(ua_series.shape[0])
        classified = ua_series.apply(classify_user_agent)
        cdf = pd.DataFrame(classified.tolist(), index=ua_series.index)

        def _count_series(series: pd.Series, key_name: str, limit: int = 12) -> list[dict[str, Any]]:
            vc = series.value_counts().head(limit)
            return [
                {
                    key_name: str(name),
                    "count": int(cnt),
                    "percentage": round((int(cnt) / total_ua) * 100, 2),
                }
                for name, cnt in vc.items()
            ]

        bots_only = cdf[cdf["bot_name"] != ""]["bot_name"]
        top_raw_ua = ua_series.value_counts().head(15)

        return {
            "available": True,
            "total_with_ua": total_ua,
            "missing_ua_count": int(len(df) - total_ua),
            "browsers": _count_series(cdf["browser"], "browser"),
            "operating_systems": _count_series(cdf["os"], "os"),
            "bots": _count_series(bots_only, "bot") if not bots_only.empty else [],
            "bots_total": int(bots_only.shape[0]),
            "bots_percentage": round((int(bots_only.shape[0]) / total_ua) * 100, 2),
            "client_categories": _count_series(cdf["client_category"], "category"),
            "top_user_agents": [
                {
                    "user_agent": str(ua),
                    "count": int(cnt),
                    "percentage": round((int(cnt) / total_ua) * 100, 2),
                }
                for ua, cnt in top_raw_ua.items()
            ],
            "limitation_notice": (
                "Avertissement méthodologique : le champ User-Agent est envoyé librement par le client HTTP "
                "et peut être modifié ou imité (ex. un script utilisant l'en-tête d'un navigateur Chrome). "
                "La distinction « navigateur déclaré » vs « robot déclaré » indique des signatures probables, "
                "sans jamais certifier l'identité humaine ou automatisée réelle de l'émetteur."
            ),
        }
