"""Service d'importation sécurisée, validation de fichiers et aperçu brut."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.services.storage_service import StorageService


class UploadValidationError(ValueError):
    """Erreur levée lorsqu'un fichier importé ne respecte pas les règles de sécurité ou de format."""


def detect_encoding_and_read_lines(file_path: Path, max_lines: int | None = None) -> tuple[str, list[str]]:
    """Détecte l'encodage probable (UTF-8 / Latin-1) et lit les lignes du fichier."""
    raw_bytes = file_path.read_bytes()
    encoding = "utf-8"
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = raw_bytes.decode("cp1252")
            encoding = "cp1252"
        except UnicodeDecodeError:
            text = raw_bytes.decode("latin-1", errors="replace")
            encoding = "latin-1"

    lines = text.splitlines()
    if max_lines is not None:
        return encoding, lines[:max_lines]
    return encoding, lines


def _is_likely_binary(sample_bytes: bytes) -> bool:
    """Vérifie si un échantillon d'octets contient des caractères binaires non textuels."""
    if not sample_bytes:
        return False
    if b"\x00" in sample_bytes:
        return True
    non_text = sum(1 for b in sample_bytes if b < 9 or (13 < b < 32))
    return (non_text / len(sample_bytes)) > 0.15


def format_file_size(size_bytes: int) -> str:
    """Formate une taille en octets de manière lisible en français."""
    if size_bytes < 1024:
        return f"{size_bytes} o"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} Ko"
    return f"{size_bytes / (1024 * 1024):.2f} Mo"


class UploadService:
    """Valide, stocke de façon isolée et prépare l'aperçu des fichiers de logs importés."""

    def __init__(
        self,
        storage: StorageService,
        allowed_extensions: set[str],
        max_content_length: int,
    ):
        self.storage = storage
        self.allowed_extensions = {ext.lower() for ext in allowed_extensions}
        self.max_content_length = max_content_length

    def handle_upload(self, file_obj: FileStorage | None) -> dict[str, Any]:
        """Valide le fichier reçu, le stocke de manière sécurisée et retourne ses métadonnées."""
        self.storage.purge_expired_files()

        if file_obj is None or not file_obj.filename:
            raise UploadValidationError("Aucun fichier n'a été fourni dans la requête.")

        safe_name = secure_filename(file_obj.filename)
        if not safe_name:
            raise UploadValidationError("Le nom du fichier est invalide.")

        ext = Path(safe_name).suffix.lower()
        if ext not in self.allowed_extensions:
            allowed_str = ", ".join(sorted(self.allowed_extensions))
            raise UploadValidationError(
                f"Extension '{ext or 'aucune'}' non prise en charge. Extensions acceptées : {allowed_str}."
            )

        file_id = uuid.uuid4().hex[:12]
        stored_filename = f"{file_id}_{safe_name}"
        dest_path = self.storage.upload_folder / stored_filename
        file_obj.save(dest_path)

        size_bytes = dest_path.stat().st_size
        if size_bytes == 0:
            dest_path.unlink(missing_ok=True)
            raise UploadValidationError(
                "Le fichier importé est vide (0 octet). Veuillez fournir un journal HTTP contenant au moins une ligne."
            )

        if size_bytes > self.max_content_length:
            dest_path.unlink(missing_ok=True)
            max_mb = self.max_content_length // (1024 * 1024)
            raise UploadValidationError(
                f"Le fichier dépasse la limite autorisée de {max_mb} Mo."
            )

        with dest_path.open("rb") as fh:
            head_bytes = fh.read(8192)
        if _is_likely_binary(head_bytes):
            dest_path.unlink(missing_ok=True)
            raise UploadValidationError(
                "Le fichier semble contenir des données binaires et non un journal texte HTTP."
            )

        encoding, lines = detect_encoding_and_read_lines(dest_path)
        non_empty_lines = [line for line in lines if line.strip()]
        if not non_empty_lines:
            dest_path.unlink(missing_ok=True)
            raise UploadValidationError(
                "Le fichier ne contient aucune ligne exploitable (uniquement des lignes vides ou espaces)."
            )

        metadata = {
            "file_id": file_id,
            "original_filename": safe_name,
            "stored_filename": stored_filename,
            "extension": ext,
            "size_bytes": size_bytes,
            "size_human": format_file_size(size_bytes),
            "encoding": encoding,
            "total_lines": len(lines),
            "non_empty_lines": len(non_empty_lines),
            "preview_lines": lines[:25],
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "retention_hours": self.storage.retention_hours,
        }
        self.storage.save_upload_metadata(file_id, metadata)
        return metadata

    def register_local_sample(self, sample_path: Path) -> dict[str, Any]:
        """Enregistre un fichier d'exemple local dans la session d'upload sécurisée."""
        self.storage.purge_expired_files()
        if not sample_path.exists():
            raise UploadValidationError("Le fichier d'exemple demandé est introuvable.")

        safe_name = secure_filename(sample_path.name)
        file_id = uuid.uuid4().hex[:12]
        stored_filename = f"{file_id}_{safe_name}"
        dest_path = self.storage.upload_folder / stored_filename
        dest_path.write_bytes(sample_path.read_bytes())

        size_bytes = dest_path.stat().st_size
        if size_bytes == 0:
            dest_path.unlink(missing_ok=True)
            raise UploadValidationError("Le fichier d'exemple est vide (0 octet).")

        encoding, lines = detect_encoding_and_read_lines(dest_path)
        non_empty_lines = [line for line in lines if line.strip()]
        metadata = {
            "file_id": file_id,
            "original_filename": safe_name,
            "stored_filename": stored_filename,
            "extension": Path(safe_name).suffix.lower(),
            "size_bytes": size_bytes,
            "size_human": format_file_size(size_bytes),
            "encoding": encoding,
            "total_lines": len(lines),
            "non_empty_lines": len(non_empty_lines),
            "preview_lines": lines[:25],
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "retention_hours": self.storage.retention_hours,
            "is_sample": True,
        }
        self.storage.save_upload_metadata(file_id, metadata)
        return metadata
