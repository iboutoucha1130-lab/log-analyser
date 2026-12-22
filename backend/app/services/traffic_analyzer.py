"""Analyse temporelle, pics de trafic, périodes creuses, heatmap et anomalies."""

from __future__ import annotations

from typing import Any
import pandas as pd

from app.services.stats_calculator import choose_time_granularity


FRENCH_WEEKDAYS = {
    0: "Lundi",
    1: "Mardi",
    2: "Mercredi",
    3: "Jeudi",
    4: "Vendredi",
    5: "Samedi",
    6: "Dimanche",
}


class TrafficAnalyzer:
    """Analyse l'évolution temporelle du trafic HTTP et détecte les pics et anomalies."""

    def analyze(self, df: pd.DataFrame) -> dict[str, Any]:
        """Calcule la chronologie adaptative, distributions horaire/journalière, heatmap et anomalies."""
        if df.empty or df["timestamp"].isna().all():
            return {
                "empty": True,
                "granularity": "heure",
                "timeline": [],
                "by_hour": [],
                "by_day_of_week": [],
                "by_date": [],
                "peaks": [],
                "low_periods": [],
                "heatmap": {"available": False, "reason": "Aucune donnée temporelle disponible.", "cells": []},
                "anomalies": [],
            }

        freq, granularity, _, total_span_buckets = choose_time_granularity(df)
        if granularity == "minute":
            fmt_label = "%H:%M"
        elif granularity == "heure":
            fmt_label = "%d/%m %Hh"
        else:
            fmt_label = "%Y-%m-%d"

        work = df.copy()
        work["bucket"] = work["timestamp"].dt.floor(freq)
        work["is_2xx"] = (work["status"] >= 200) & (work["status"] < 300)
        work["is_3xx"] = (work["status"] >= 300) & (work["status"] < 400)
        work["is_4xx"] = (work["status"] >= 400) & (work["status"] < 500)
        work["is_5xx"] = (work["status"] >= 500) & (work["status"] < 600)

        active_grouped = (
            work.groupby("bucket", sort=True)
            .agg(
                requests=("status", "count"),
                success_2xx=("is_2xx", "sum"),
                redirect_3xx=("is_3xx", "sum"),
                client_error_4xx=("is_4xx", "sum"),
                server_error_5xx=("is_5xx", "sum"),
                bytes_transferred=("size", "sum"),
            )
            .reset_index()
        )
        active_grouped["errors_total"] = active_grouped["client_error_4xx"] + active_grouped["server_error_5xx"]

        # Remplissage des intervalles vides jusqu'à 720 points pour une chronologie honnête
        if total_span_buckets <= 720 and not active_grouped.empty:
            full_index = pd.date_range(
                start=active_grouped["bucket"].min(),
                end=active_grouped["bucket"].max(),
                freq=freq,
            )
            grouped = (
                active_grouped.set_index("bucket")
                .reindex(full_index, fill_value=0)
                .rename_axis("bucket")
                .reset_index()
            )
            is_continuous = True
        else:
            grouped = active_grouped
            is_continuous = False

        timeline = [
            {
                "timestamp": row["bucket"].isoformat(),
                "label": row["bucket"].strftime(fmt_label),
                "requests": int(row["requests"]),
                "success_2xx": int(row["success_2xx"]),
                "redirect_3xx": int(row["redirect_3xx"]),
                "client_error_4xx": int(row["client_error_4xx"]),
                "server_error_5xx": int(row["server_error_5xx"]),
                "errors_total": int(row["errors_total"]),
                "bytes_transferred": int(row["bytes_transferred"]) if pd.notna(row["bytes_transferred"]) else 0,
            }
            for _, row in grouped.iterrows()
        ]

        # Trafic par heure (0 à 23h)
        work["hour"] = work["timestamp"].dt.hour
        hour_counts = work.groupby("hour").agg(
            requests=("status", "count"),
            errors=("status", lambda s: int(((s >= 400) & (s < 600)).sum())),
        )
        by_hour = [
            {
                "hour": h,
                "label": f"{h:02d}h",
                "requests": int(hour_counts.loc[h, "requests"]) if h in hour_counts.index else 0,
                "errors": int(hour_counts.loc[h, "errors"]) if h in hour_counts.index else 0,
            }
            for h in range(24)
        ]

        # Trafic par jour de la semaine
        work["weekday"] = work["timestamp"].dt.dayofweek
        day_counts = work.groupby("weekday").agg(
            requests=("status", "count"),
            errors=("status", lambda s: int(((s >= 400) & (s < 600)).sum())),
        )
        by_day_of_week = [
            {
                "day_index": d,
                "day": FRENCH_WEEKDAYS[d],
                "requests": int(day_counts.loc[d, "requests"]) if d in day_counts.index else 0,
                "errors": int(day_counts.loc[d, "errors"]) if d in day_counts.index else 0,
            }
            for d in range(7)
        ]

        # Trafic par date (YYYY-MM-DD)
        work["date_str"] = work["timestamp"].dt.strftime("%Y-%m-%d")
        date_counts = work.groupby("date_str", sort=True).agg(
            requests=("status", "count"),
            errors=("status", lambda s: int(((s >= 400) & (s < 600)).sum())),
        )
        by_date = [
            {
                "date": str(d),
                "requests": int(row["requests"]),
                "errors": int(row["errors"]),
            }
            for d, row in date_counts.iterrows()
        ]

        # Pics et creux de trafic (calculés sur les intervalles actifs et cohérents avec la moyenne globale)
        mean_req = round(float(len(work)) / max(1, total_span_buckets), 2)
        active_mean_req = float(active_grouped["requests"].mean()) if not active_grouped.empty else 0.0
        peaks_df = active_grouped.sort_values(["requests", "bucket"], ascending=[False, True]).head(5)
        peaks = [
            {
                "timestamp": row["bucket"].isoformat(),
                "label": row["bucket"].strftime("%Y-%m-%d %H:%M"),
                "requests": int(row["requests"]),
                "ratio_vs_mean": round(float(row["requests"]) / mean_req, 2) if mean_req > 0 else 1.0,
            }
            for _, row in peaks_df.iterrows()
        ]

        peak_timestamps = {p["timestamp"] for p in peaks[:1]} if len(active_grouped) > 1 else set()
        low_candidates = active_grouped[
            (active_grouped["requests"] <= max(active_mean_req, 1.0))
            & (~active_grouped["bucket"].apply(lambda b: b.isoformat()).isin(peak_timestamps))
        ]
        low_df = low_candidates.sort_values(["requests", "bucket"], ascending=[True, True]).head(5)
        low_periods = [
            {
                "timestamp": row["bucket"].isoformat(),
                "label": row["bucket"].strftime("%Y-%m-%d %H:%M"),
                "requests": int(row["requests"]),
            }
            for _, row in low_df.iterrows()
        ]

        # Heatmap jour × heure (toujours construite dès qu'il y a des horodatages valides)
        unique_dates = int(work["date_str"].nunique())
        unique_hours = int(work["hour"].nunique())
        heatmap = self._build_heatmap(work, unique_dates, unique_hours)

        # Détection d'anomalies factuelles (sur les intervalles actifs)
        anomalies = self._detect_anomalies(work, active_grouped)

        return {
            "empty": False,
            "granularity": granularity,
            "bucket_count": int(total_span_buckets),
            "active_bucket_count": int(len(active_grouped)),
            "timeline_continuous": is_continuous,
            "mean_requests_per_bucket": mean_req,
            "mean_requests_per_active_bucket": round(active_mean_req, 2),
            "timeline": timeline,
            "by_hour": by_hour,
            "by_day_of_week": by_day_of_week,
            "by_date": by_date,
            "peaks": peaks,
            "low_periods": low_periods,
            "heatmap": heatmap,
            "anomalies": anomalies,
        }

    def _build_heatmap(self, work: pd.DataFrame, unique_dates: int, unique_hours: int) -> dict[str, Any]:
        if work.empty:
            return {
                "available": False,
                "reason": "Aucune donnée temporelle disponible pour construire la carte thermique.",
                "cells": [],
                "max_value": 0,
                "partial_coverage": True,
                "unique_dates": 0,
                "unique_hours": 0,
            }

        pivot = work.groupby(["weekday", "hour"]).size().to_dict()
        cells = []
        max_val = 0
        for d in range(7):
            for h in range(24):
                val = int(pivot.get((d, h), 0))
                if val > max_val:
                    max_val = val
                cells.append(
                    {
                        "day_index": d,
                        "day": FRENCH_WEEKDAYS[d],
                        "hour": h,
                        "requests": val,
                    }
                )
        return {
            "available": True,
            "cells": cells,
            "max_value": max_val,
            "partial_coverage": unique_dates < 2,
            "unique_dates": unique_dates,
            "unique_hours": unique_hours,
        }

    def _detect_anomalies(self, work: pd.DataFrame, grouped: pd.DataFrame) -> list[dict[str, Any]]:
        anomalies: list[dict[str, Any]] = []

        # 1. Pics statistiques de trafic (IQR / médiane + seuil plancher pour éviter les faux positifs sur faible volume)
        if len(grouped) >= 4:
            counts = grouped["requests"].astype(float)
            q1 = float(counts.quantile(0.25))
            q3 = float(counts.quantile(0.75))
            iqr = q3 - q1
            median = float(counts.median())
            threshold = max(q3 + 1.5 * iqr, median * 2.5 if median > 0 else 0, 5.0)
            spikes = grouped[grouped["requests"] > threshold]
            for _, row in spikes.head(5).iterrows():
                anomalies.append(
                    {
                        "type": "traffic_spike",
                        "severity": "warning",
                        "title": f"Pic de trafic inhabituel ({row['bucket'].strftime('%Y-%m-%d %H:%M')})",
                        "metric": f"{int(row['requests'])} requêtes",
                        "detail": (
                            f"Volume de {int(row['requests'])} requêtes sur cet intervalle, "
                            f"nettement supérieur à la médiane active ({median:.1f} req/intervalle)."
                        ),
                    }
                )

        # 2. Poussées d'erreurs 5xx
        server_err_buckets = grouped[grouped["server_error_5xx"] >= 3]
        for _, row in server_err_buckets.head(5).iterrows():
            rate = round((float(row["server_error_5xx"]) / max(1, int(row["requests"]))) * 100, 1)
            anomalies.append(
                {
                    "type": "server_error_burst",
                    "severity": "critical",
                    "title": f"Concentration d'erreurs serveur 5xx ({row['bucket'].strftime('%Y-%m-%d %H:%M')})",
                    "metric": f"{int(row['server_error_5xx'])} erreurs 5xx ({rate} %)",
                    "detail": (
                        f"{int(row['server_error_5xx'])} erreurs serveur ont été enregistrées sur cet intervalle, "
                        "pouvant signaler une saturation applicative, un timeout ou un incident backend."
                    ),
                }
            )

        # 3. Client anonymisé générant un volume élevé d'erreurs 4xx (possible scan / automatisation)
        if "client_id" in work.columns and not work["client_id"].dropna().empty:
            err_4xx = work[(work["status"] >= 400) & (work["status"] < 500)]
            if not err_4xx.empty:
                by_client = err_4xx.groupby("client_id").size().sort_values(ascending=False)
                for cid, cnt in by_client.head(3).items():
                    if cnt >= 10:
                        anomalies.append(
                            {
                                "type": "client_4xx_concentration",
                                "severity": "warning",
                                "title": f"Forte concentration d'erreurs 4xx pour {cid}",
                                "metric": f"{int(cnt)} erreurs 4xx",
                                "detail": (
                                    f"L'identifiant anonymisé {cid} cumule {int(cnt)} réponses 4xx. "
                                    "Cela peut correspondre à un script automatisé, un robot d'exploration "
                                    "ou une recherche de ressources inexistantes (hypothèse non confirmable sans corrélation applicative)."
                                ),
                            }
                        )

        return anomalies
