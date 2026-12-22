"""Filtrage cohérent des enregistrements nettoyés pour l'ensemble des modules."""

from __future__ import annotations

from typing import Any
import pandas as pd


def apply_filters(df: pd.DataFrame, filters: dict[str, Any] | None = None) -> pd.DataFrame:
    """Applique les filtres globaux (dates, statuts, méthodes, URL, client, User-Agent)."""
    if df is None or df.empty or not filters:
        return df

    mask = pd.Series(True, index=df.index)

    date_from = filters.get("date_from")
    if date_from and "timestamp" in df.columns:
        ts_from = pd.to_datetime(date_from, utc=True, errors="coerce")
        if pd.notna(ts_from):
            mask &= df["timestamp"] >= ts_from

    date_to = filters.get("date_to")
    if date_to and "timestamp" in df.columns:
        ts_to = pd.to_datetime(date_to, utc=True, errors="coerce")
        if pd.notna(ts_to):
            # Si seule une date YYYY-MM-DD est fournie, inclure toute la journée
            if isinstance(date_to, str) and len(date_to.strip()) == 10:
                ts_to = ts_to + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
            mask &= df["timestamp"] <= ts_to

    status_codes = filters.get("status_codes")
    if status_codes:
        codes = [int(c) for c in status_codes if str(c).isdigit()]
        if codes:
            mask &= df["status"].isin(codes)

    status_classes = filters.get("status_classes")
    if status_classes:
        classes = [str(c).strip() for c in status_classes if str(c).strip()]
        if classes:
            mask &= df["status_class"].isin(classes)

    methods = filters.get("methods")
    if methods:
        meths = [str(m).strip().upper() for m in methods if str(m).strip()]
        if meths:
            mask &= df["method"].isin(meths)

    url_search = filters.get("url_search")
    if url_search and str(url_search).strip():
        needle = str(url_search).strip()
        mask &= df["url"].fillna("").str.contains(needle, case=False, regex=False)

    client_id = filters.get("client_id")
    if client_id and str(client_id).strip():
        needle = str(client_id).strip()
        mask &= df["client_id"].fillna("").str.contains(needle, case=False, regex=False)

    user_agent = filters.get("user_agent")
    if user_agent and str(user_agent).strip():
        needle = str(user_agent).strip()
        mask &= df["user_agent"].fillna("").str.contains(needle, case=False, regex=False)

    return df.loc[mask].copy()


def apply_text_search(df: pd.DataFrame, query: str | None) -> pd.DataFrame:
    """Filtre les enregistrements par recherche textuelle libre (URL, User-Agent, client, méthode, statut)."""
    q = (query or "").strip()
    if not q or df is None or df.empty:
        return df

    q_mask = (
        df["url"].fillna("").astype(str).str.contains(q, case=False, regex=False)
        | df["user_agent"].fillna("").astype(str).str.contains(q, case=False, regex=False)
        | df["client_id"].fillna("").astype(str).str.contains(q, case=False, regex=False)
        | df["method"].fillna("").astype(str).str.contains(q, case=False, regex=False)
        | df["status"].fillna("").astype(str).str.contains(q, case=False, regex=False)
    )
    return df.loc[q_mask].copy()
