"""Calcul des indicateurs statistiques généraux obligatoires et complémentaires."""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd


def format_bytes_fr(num_bytes: float | int | None) -> str:
    """Formate un volume en octets en unité lisible (o, Ko, Mo, Go)."""
    if num_bytes is None or pd.isna(num_bytes):
        return "Non disponible"
    val = float(num_bytes)
    if val < 1024:
        return f"{val:.0f} o"
    if val < 1024 ** 2:
        return f"{val / 1024:.2f} Ko"
    if val < 1024 ** 3:
        return f"{val / (1024 ** 2):.2f} Mo"
    return f"{val / (1024 ** 3):.2f} Go"


def choose_time_granularity(df: pd.DataFrame) -> tuple[str, str, str, int]:
    """Détermine la granularité temporelle adaptée et le nombre d'intervalles couverts."""
    if df.empty or df["timestamp"].isna().all():
        return "1h", "heure", "requêtes/heure", 1
    valid_ts = df["timestamp"].dropna()
    t_min = valid_ts.min()
    t_max = valid_ts.max()
    span_seconds = max(1.0, (t_max - t_min).total_seconds())
    if span_seconds <= 3 * 3600:
        freq, unit, label = "1min", "minute", "requêtes/minute"
    elif span_seconds <= 7 * 86400:
        freq, unit, label = "1h", "heure", "requêtes/heure"
    else:
        freq, unit, label = "1D", "jour", "requêtes/jour"

    b_min = t_min.floor(freq)
    b_max = t_max.floor(freq)
    buckets = max(1, int((b_max - b_min) // pd.Timedelta(freq)) + 1)
    return freq, unit, label, buckets


class StatsCalculator:
    """Calcule tous les indicateurs généraux obligatoires avec leurs formules explicites."""

    def calculate(self, df: pd.DataFrame) -> dict[str, Any]:
        """Calcule les indicateurs généraux, distributions complémentaires et formules."""
        if df.empty:
            return {
                "empty": True,
                "total_requests": 0,
                "successful_requests": 0,
                "redirect_requests": 0,
                "client_error_requests": 0,
                "server_error_requests": 0,
                "success_rate": 0.0,
                "redirect_rate": 0.0,
                "client_error_rate": 0.0,
                "server_error_rate": 0.0,
                "total_transferred_bytes": None,
                "total_transferred_human": "Non disponible",
                "average_response_size": None,
                "average_response_size_human": "Non disponible",
                "min_response_size": None,
                "max_response_size": None,
                "median_response_size": None,
                "size_available": False,
                "average_requests_per_interval": 0.0,
                "interval_unit": "heure",
                "interval_label": "requêtes/heure",
                "unique_resources": 0,
                "unique_anonymized_clients": 0,
                "time_range": None,
                "methods_distribution": [],
                "protocols_distribution": [],
                "referrers_summary": {"available": False, "top_referrers": []},
                "response_size_histogram": [],
                "top_clients": [],
                "formulas": self._get_formulas("heure"),
            }

        total = int(len(df))
        status = df["status"].dropna()
        success_2xx = int(((status >= 200) & (status < 300)).sum())
        redirect_3xx = int(((status >= 300) & (status < 400)).sum())
        client_4xx = int(((status >= 400) & (status < 500)).sum())
        server_5xx = int(((status >= 500) & (status < 600)).sum())

        success_rate = round((success_2xx / total) * 100, 2)
        redirect_rate = round((redirect_3xx / total) * 100, 2)
        client_error_rate = round((client_4xx / total) * 100, 2)
        server_error_rate = round((server_5xx / total) * 100, 2)

        valid_sizes = df["size"].dropna()
        size_available = not valid_sizes.empty
        if size_available:
            total_bytes = int(valid_sizes.sum())
            avg_size = round(float(valid_sizes.mean()), 2)
            min_size = int(valid_sizes.min())
            max_size = int(valid_sizes.max())
            median_size = round(float(valid_sizes.median()), 2)
        else:
            total_bytes = None
            avg_size = None
            min_size = None
            max_size = None
            median_size = None

        _, unit_name, interval_label, bucket_count = choose_time_granularity(df)
        avg_req_interval = round(total / bucket_count, 2)

        unique_resources = int(df["url"].dropna().nunique())
        unique_clients = int(df["client_id"].dropna().nunique()) if "client_id" in df.columns else 0

        t_min = df["timestamp"].min()
        t_max = df["timestamp"].max()
        duration_sec = max(0.0, (t_max - t_min).total_seconds())
        time_range = {
            "start": t_min.isoformat(),
            "end": t_max.isoformat(),
            "duration_seconds": round(duration_sec, 1),
            "duration_human": self._format_duration_fr(duration_sec),
        }

        # Distribution des méthodes HTTP (lorsque présentes)
        methods_dist = []
        valid_methods = df["method"].dropna()
        if not valid_methods.empty:
            vc = valid_methods.value_counts()
            methods_dist = [
                {
                    "method": str(m),
                    "count": int(c),
                    "percentage": round((int(c) / total) * 100, 2),
                }
                for m, c in vc.items()
            ]

        # Distribution des protocoles HTTP
        protocols_dist = []
        valid_protos = df["protocol"].dropna()
        if not valid_protos.empty:
            vc = valid_protos.value_counts()
            protocols_dist = [
                {
                    "protocol": str(p),
                    "count": int(c),
                    "percentage": round((int(c) / int(valid_protos.shape[0])) * 100, 2),
                }
                for p, c in vc.items()
            ]

        # Analyse des referrers (uniquement si disponibles)
        referrers_summary = self._analyze_referrers(df, total)

        # Histogramme de distribution des tailles de réponse
        size_histogram = self._build_size_histogram(valid_sizes)

        # Top clients anonymisés (avec rappel méthodologique IP != visiteur unique)
        top_clients = []
        valid_clients = df["client_id"].dropna()
        if not valid_clients.empty:
            vc = valid_clients.value_counts().head(10)
            top_clients = [
                {
                    "client_id": str(cid),
                    "requests": int(cnt),
                    "percentage": round((int(cnt) / total) * 100, 2),
                }
                for cid, cnt in vc.items()
            ]

        return {
            "empty": False,
            "total_requests": total,
            "successful_requests": success_2xx,
            "redirect_requests": redirect_3xx,
            "client_error_requests": client_4xx,
            "server_error_requests": server_5xx,
            "success_rate": success_rate,
            "redirect_rate": redirect_rate,
            "client_error_rate": client_error_rate,
            "server_error_rate": server_error_rate,
            "total_transferred_bytes": total_bytes,
            "total_transferred_human": format_bytes_fr(total_bytes),
            "average_response_size": avg_size,
            "average_response_size_human": format_bytes_fr(avg_size),
            "min_response_size": min_size,
            "max_response_size": max_size,
            "median_response_size": median_size,
            "size_available": size_available,
            "size_valid_count": int(valid_sizes.shape[0]),
            "average_requests_per_interval": avg_req_interval,
            "interval_unit": unit_name,
            "interval_label": interval_label,
            "unique_resources": unique_resources,
            "unique_anonymized_clients": unique_clients,
            "time_range": time_range,
            "methods_distribution": methods_dist,
            "protocols_distribution": protocols_dist,
            "referrers_summary": referrers_summary,
            "response_size_histogram": size_histogram,
            "top_clients": top_clients,
            "formulas": self._get_formulas(unit_name),
        }

    def _analyze_referrers(self, df: pd.DataFrame, total: int) -> dict[str, Any]:
        if "referrer" not in df.columns or df["referrer"].dropna().empty:
            return {
                "available": False,
                "reason": "Le champ Referer n'est pas présent ou est entièrement vide dans ce journal.",
                "top_referrers": [],
            }
        non_null = df["referrer"].dropna()
        vc = non_null.value_counts().head(10)
        return {
            "available": True,
            "with_referrer_count": int(non_null.shape[0]),
            "without_referrer_count": int(total - non_null.shape[0]),
            "top_referrers": [
                {
                    "referrer": str(ref),
                    "count": int(cnt),
                    "percentage": round((int(cnt) / total) * 100, 2),
                }
                for ref, cnt in vc.items()
            ],
        }

    def _build_size_histogram(self, valid_sizes: pd.Series) -> list[dict[str, Any]]:
        if valid_sizes.empty:
            return []
        bins = [-1, 512, 1024, 10 * 1024, 50 * 1024, 250 * 1024, 1024 * 1024, float("inf")]
        labels = [
            "0 – 512 o",
            "512 o – 1 Ko",
            "1 – 10 Ko",
            "10 – 50 Ko",
            "50 – 250 Ko",
            "250 Ko – 1 Mo",
            "> 1 Mo",
        ]
        cats = pd.cut(valid_sizes, bins=bins, labels=labels)
        counts = cats.value_counts(sort=False)
        total_sized = int(valid_sizes.shape[0])
        return [
            {
                "bucket": str(label),
                "count": int(counts.get(label, 0)),
                "percentage": round((int(counts.get(label, 0)) / total_sized) * 100, 2),
            }
            for label in labels
        ]

    def _format_duration_fr(self, seconds: float) -> str:
        if seconds < 60:
            return f"{int(seconds)} seconde(s)"
        if seconds < 3600:
            return f"{seconds / 60:.1f} minute(s)"
        if seconds < 86400:
            return f"{seconds / 3600:.1f} heure(s)"
        return f"{seconds / 86400:.1f} jour(s)"

    def _get_formulas(self, interval_unit: str) -> list[dict[str, str]]:
        return [
            {
                "indicator": "Nombre total de requêtes HTTP",
                "formula": "N = card(enregistrements valides après nettoyage)",
            },
            {
                "indicator": "Taux de succès (2xx)",
                "formula": "(Nombre de requêtes 2xx / N) × 100",
            },
            {
                "indicator": "Taux d'erreurs client (4xx)",
                "formula": "(Nombre de requêtes 4xx / N) × 100",
            },
            {
                "indicator": "Taux d'erreurs serveur (5xx)",
                "formula": "(Nombre de requêtes 5xx / N) × 100",
            },
            {
                "indicator": "Volume total de données transférées",
                "formula": "Σ taille_réponse_i (sur les enregistrements ayant une taille valide)",
            },
            {
                "indicator": "Taille moyenne des réponses",
                "formula": "Σ taille_réponse_i / N_tailles_valides",
            },
            {
                "indicator": f"Débit moyen (requêtes / {interval_unit})",
                "formula": f"N / Durée totale observée exprimée en {interval_unit}s (minimum 1)",
            },
            {
                "indicator": "Nombre de ressources distinctes",
                "formula": "card({url_i}) — ensemble des URLs uniques observées",
            },
        ]
