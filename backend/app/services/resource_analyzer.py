"""Analyse des ressources et URLs demandées."""

from __future__ import annotations

from typing import Any
import pandas as pd

from app.services.stats_calculator import format_bytes_fr


class ResourceAnalyzer:
    """Analyse les URLs les plus/moins demandées, en erreur et consommatrices de bande passante."""

    def analyze(self, df: pd.DataFrame) -> dict[str, Any]:
        """Calcule les indicateurs par ressource URL."""
        if df.empty or df["url"].dropna().empty:
            return {
                "empty": True,
                "unique_urls": 0,
                "top_urls": [],
                "least_requested_urls": [],
                "error_resources": [],
                "top_bandwidth_urls": [],
                "concentration_top5_pct": 0.0,
                "all_resources": [],
            }

        total = int(len(df))
        work = df.copy()
        work["is_error"] = (work["status"] >= 400) & (work["status"] < 600)
        work["is_4xx"] = (work["status"] >= 400) & (work["status"] < 500)
        work["is_5xx"] = (work["status"] >= 500) & (work["status"] < 600)

        grouped = (
            work.groupby("url", dropna=True)
            .agg(
                requests=("status", "count"),
                errors=("is_error", "sum"),
                errors_4xx=("is_4xx", "sum"),
                errors_5xx=("is_5xx", "sum"),
                size_count=("size", "count"),
                total_bytes=("size", "sum"),
                avg_bytes=("size", "mean"),
            )
            .reset_index()
        )
        grouped["percentage"] = (grouped["requests"] / total * 100).round(2)
        grouped["error_rate"] = (grouped["errors"] / grouped["requests"] * 100).round(2)

        top_df = grouped.sort_values(["requests", "url"], ascending=[False, True])
        least_df = grouped.sort_values(["requests", "url"], ascending=[True, True]).head(15)
        err_df = grouped[grouped["errors"] > 0].sort_values(["errors", "requests"], ascending=[False, False]).head(20)
        bw_df = grouped[(grouped["size_count"] > 0) & (grouped["total_bytes"] > 0)].sort_values("total_bytes", ascending=False).head(15)

        def to_item(row: pd.Series) -> dict[str, Any]:
            has_size = int(row["size_count"]) > 0
            tb = int(row["total_bytes"]) if has_size and pd.notna(row["total_bytes"]) else None
            ab = round(float(row["avg_bytes"]), 2) if has_size and pd.notna(row["avg_bytes"]) else None
            return {
                "url": str(row["url"]),
                "requests": int(row["requests"]),
                "percentage": float(row["percentage"]),
                "errors": int(row["errors"]),
                "errors_4xx": int(row["errors_4xx"]),
                "errors_5xx": int(row["errors_5xx"]),
                "error_rate": float(row["error_rate"]),
                "total_bytes": tb if tb is not None else 0,
                "total_bytes_available": has_size,
                "total_bytes_human": format_bytes_fr(tb),
                "avg_bytes": ab,
                "avg_bytes_human": format_bytes_fr(ab),
            }

        top_urls = [to_item(r) for _, r in top_df.head(20).iterrows()]
        top5_requests = sum(item["requests"] for item in top_urls[:5])
        top5_pct = round((top5_requests / total) * 100, 2) if total > 0 else 0.0

        return {
            "empty": False,
            "unique_urls": int(len(grouped)),
            "top_urls": top_urls,
            "least_requested_urls": [to_item(r) for _, r in least_df.iterrows()],
            "error_resources": [to_item(r) for _, r in err_df.iterrows()],
            "top_bandwidth_urls": [to_item(r) for _, r in bw_df.iterrows()],
            "concentration_top5_pct": top5_pct,
            "all_resources": [to_item(r) for _, r in top_df.head(250).iterrows()],
        }
