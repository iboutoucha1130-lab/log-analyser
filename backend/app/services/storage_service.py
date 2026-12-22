"""Service de stockage des sessions d'analyse et politique de rétention."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
import pandas as pd


class StorageService:
    """Gère la persistance des fichiers importés, jeux nettoyés et résultats d'analyse."""

    def __init__(self, upload_folder: Path, processed_folder: Path, reports_folder: Path, retention_hours: int = 24):
        self.upload_folder = Path(upload_folder)
        self.processed_folder = Path(processed_folder)
        self.reports_folder = Path(reports_folder)
        self.retention_hours = retention_hours
        for folder in (self.upload_folder, self.processed_folder, self.reports_folder):
            folder.mkdir(parents=True, exist_ok=True)

    def purge_expired_files(self) -> int:
        """Supprime les fichiers plus anciens que la durée de rétention configurée."""
        if self.retention_hours <= 0:
            return 0
        cutoff = datetime.now(timezone.utc) - timedelta(hours=self.retention_hours)
        removed = 0
        for folder in (self.upload_folder, self.processed_folder, self.reports_folder):
            for item in folder.iterdir():
                if item.name == ".gitkeep" or not item.is_file():
                    continue
                mtime = datetime.fromtimestamp(item.stat().st_mtime, tz=timezone.utc)
                if mtime < cutoff:
                    try:
                        item.unlink()
                        removed += 1
                    except OSError:
                        pass
        return removed

    def save_upload_metadata(self, file_id: str, metadata: dict[str, Any]) -> Path:
        """Enregistre les métadonnées d'un fichier importé."""
        meta_path = self.upload_folder / f"{file_id}.meta.json"
        meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        return meta_path

    def load_upload_metadata(self, file_id: str) -> dict[str, Any] | None:
        """Charge les métadonnées d'un fichier importé."""
        meta_path = self.upload_folder / f"{file_id}.meta.json"
        if not meta_path.exists():
            return None
        return json.loads(meta_path.read_text(encoding="utf-8"))

    def get_raw_file_path(self, file_id: str) -> Path | None:
        """Retourne le chemin du fichier brut original s'il existe."""
        meta = self.load_upload_metadata(file_id)
        if not meta:
            return None
        raw_path = self.upload_folder / meta["stored_filename"]
        return raw_path if raw_path.exists() else None

    def save_analysis(
        self,
        analysis_id: str,
        df_valid: pd.DataFrame,
        df_rejected: pd.DataFrame,
        analysis_summary: dict[str, Any],
    ) -> None:
        """Sauvegarde les données nettoyées, les rejets et le résumé d'analyse."""
        valid_path = self.processed_folder / f"{analysis_id}_valid.csv.gz"
        rejected_path = self.processed_folder / f"{analysis_id}_rejected.csv.gz"
        summary_path = self.processed_folder / f"{analysis_id}_summary.json"

        df_valid.to_csv(valid_path, index=False, compression="gzip", encoding="utf-8")
        df_rejected.to_csv(rejected_path, index=False, compression="gzip", encoding="utf-8")
        summary_path.write_text(json.dumps(analysis_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    def load_analysis_summary(self, analysis_id: str) -> dict[str, Any] | None:
        """Charge le résumé analytique JSON d'une session."""
        summary_path = self.processed_folder / f"{analysis_id}_summary.json"
        if not summary_path.exists():
            return None
        return json.loads(summary_path.read_text(encoding="utf-8"))

    def load_valid_dataframe(self, analysis_id: str) -> pd.DataFrame | None:
        """Charge le DataFrame des enregistrements valides et anonymisés."""
        valid_path = self.processed_folder / f"{analysis_id}_valid.csv.gz"
        if not valid_path.exists():
            return None
        df = pd.read_csv(valid_path, compression="gzip", encoding="utf-8", low_memory=False)
        if "timestamp" in df.columns and not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
        return df

    def load_rejected_dataframe(self, analysis_id: str) -> pd.DataFrame | None:
        """Charge le DataFrame des lignes rejetées avec leurs motifs."""
        rejected_path = self.processed_folder / f"{analysis_id}_rejected.csv.gz"
        if not rejected_path.exists():
            return None
        return pd.read_csv(rejected_path, compression="gzip", encoding="utf-8", low_memory=False)
