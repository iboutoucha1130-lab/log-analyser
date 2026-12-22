"""Analyse détaillée des codes de statut HTTP."""

from __future__ import annotations

from typing import Any
import pandas as pd


KEY_STATUS_CODES = [200, 301, 302, 400, 401, 403, 404, 500, 502, 503]

STATUS_DESCRIPTIONS_FR = {
    200: ("OK", "Requête traitée avec succès par le serveur."),
    201: ("Created", "Ressource créée avec succès suite à la requête."),
    204: ("No Content", "Requête réussie sans corps de réponse renvoyé."),
    206: ("Partial Content", "Transfert partiel de la ressource (ex. reprise de téléchargement ou flux média)."),
    301: ("Moved Permanently", "Redirection permanente vers une autre URL."),
    302: ("Found", "Redirection temporaire vers une autre URL."),
    304: ("Not Modified", "Ressource non modifiée depuis la dernière mise en cache côté client."),
    307: ("Temporary Redirect", "Redirection temporaire conservant la méthode HTTP."),
    308: ("Permanent Redirect", "Redirection permanente conservant la méthode HTTP."),
    400: ("Bad Request", "Requête syntaxiquement malformée ou invalide."),
    401: ("Unauthorized", "Authentification requise ou identifiants manquants/invalides."),
    403: ("Forbidden", "Accès refusé par le serveur malgré la compréhension de la requête."),
    404: ("Not Found", "Ressource demandée introuvable sur le serveur."),
    405: ("Method Not Allowed", "Méthode HTTP non autorisée pour cette ressource."),
    429: ("Too Many Requests", "Limitation de débit déclenchée (trop de requêtes dans un intervalle court)."),
    500: ("Internal Server Error", "Erreur interne inattendue du serveur ou de l'application."),
    502: ("Bad Gateway", "Réponse invalide reçue d'un serveur amont (reverse proxy / passerelle)."),
    503: ("Service Unavailable", "Service temporairement indisponible ou surchargé."),
    504: ("Gateway Timeout", "Délai d'attente dépassé lors de la communication avec un serveur amont."),
}

CLASS_LABELS_FR = {
    "2xx": "Succès (2xx)",
    "3xx": "Redirections (3xx)",
    "4xx": "Erreurs client (4xx)",
    "5xx": "Erreurs serveur (5xx)",
    "1xx": "Information (1xx)",
}


class StatusAnalyzer:
    """Analyse la distribution des codes HTTP et les ressources associées aux erreurs."""

    def analyze(self, df: pd.DataFrame) -> dict[str, Any]:
        """Calcule la distribution des codes réellement présents, classes et URLs en erreur."""
        if df.empty or df["status"].dropna().empty:
            return {
                "empty": True,
                "class_comparison": [],
                "status_distribution": [],
                "key_codes_present": [],
                "error_urls": [],
                "total_error_rate": 0.0,
                "client_error_rate": 0.0,
                "server_error_rate": 0.0,
            }

        total = int(len(df))
        status_counts = df["status"].dropna().astype(int).value_counts()

        # Comparaison par classe 2xx / 3xx / 4xx / 5xx (uniquement classes présentes ou 4 classes principales)
        class_counts = df["status_class"].dropna().value_counts()
        class_comparison = []
        for cls in ("2xx", "3xx", "4xx", "5xx", "1xx"):
            cnt = int(class_counts.get(cls, 0))
            if cls == "1xx" and cnt == 0:
                continue
            class_comparison.append(
                {
                    "status_class": cls,
                    "label": CLASS_LABELS_FR.get(cls, cls),
                    "count": cnt,
                    "percentage": round((cnt / total) * 100, 2),
                }
            )

        # Uniquement les codes réellement observés dans le fichier importé
        status_distribution = []
        for code, cnt in status_counts.items():
            code_int = int(code)
            title, desc = STATUS_DESCRIPTIONS_FR.get(
                code_int,
                (f"HTTP {code_int}", f"Code de réponse HTTP {code_int}."),
            )
            status_distribution.append(
                {
                    "code": code_int,
                    "label": f"{code_int} ({title})",
                    "status_class": f"{code_int // 100}xx",
                    "description": desc,
                    "count": int(cnt),
                    "percentage": round((int(cnt) / total) * 100, 2),
                }
            )

        # Codes clés observés parmi [200, 301, 302, 400, 401, 403, 404, 500, 502, 503]
        key_codes_present = []
        for code in KEY_STATUS_CODES:
            if code in status_counts.index:
                cnt = int(status_counts[code])
                title, desc = STATUS_DESCRIPTIONS_FR[code]
                affected_urls = (
                    df[df["status"] == code]["url"]
                    .dropna()
                    .value_counts()
                    .head(5)
                    .to_dict()
                )
                key_codes_present.append(
                    {
                        "code": code,
                        "title": title,
                        "description": desc,
                        "status_class": f"{code // 100}xx",
                        "count": cnt,
                        "percentage": round((cnt / total) * 100, 2),
                        "top_urls": [
                            {"url": str(u), "count": int(c)} for u, c in affected_urls.items()
                        ],
                    }
                )

        # URLs générant le plus d'erreurs (4xx / 5xx)
        err_df = df[(df["status"] >= 400) & (df["status"] < 600)]
        error_urls = []
        if not err_df.empty:
            grouped_err = (
                err_df.groupby(["url", "status"])
                .size()
                .reset_index(name="count")
                .sort_values("count", ascending=False)
                .head(20)
            )
            for _, row in grouped_err.iterrows():
                code_int = int(row["status"])
                error_urls.append(
                    {
                        "url": str(row["url"]),
                        "status": code_int,
                        "status_class": f"{code_int // 100}xx",
                        "count": int(row["count"]),
                    }
                )

        c4 = int(((df["status"] >= 400) & (df["status"] < 500)).sum())
        c5 = int(((df["status"] >= 500) & (df["status"] < 600)).sum())

        return {
            "empty": False,
            "class_comparison": class_comparison,
            "status_distribution": status_distribution,
            "key_codes_present": key_codes_present,
            "error_urls": error_urls,
            "client_error_rate": round((c4 / total) * 100, 2),
            "server_error_rate": round((c5 / total) * 100, 2),
            "total_error_rate": round(((c4 + c5) / total) * 100, 2),
        }
