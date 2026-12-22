"""Utilitaires d'anonymisation irréversible des adresses IP clientes."""

import hashlib
import hmac
import secrets
from pathlib import Path


def _load_or_create_salt(instance_dir: Path) -> bytes:
    """Charge ou génère un sel cryptographique persistant dans instance/."""
    salt_path = instance_dir / ".anon_salt"
    salt_path.parent.mkdir(parents=True, exist_ok=True)
    if salt_path.exists():
        data = salt_path.read_bytes().strip()
        if data:
            return data
    new_salt = secrets.token_bytes(32)
    salt_path.write_bytes(new_salt)
    return new_salt


class IpAnonymizer:
    """Anonymise les adresses IP via HMAC-SHA256 avec sel persistant."""

    def __init__(self, instance_dir: Path):
        self._salt = _load_or_create_salt(instance_dir)

    def anonymize(self, ip_value: str | None) -> str | None:
        """Retourne un identifiant pseudonyme déterministe (ex. client_a1b2c3d4e5f6)."""
        if ip_value is None:
            return None
        cleaned = str(ip_value).strip()
        if not cleaned or cleaned == "-" or cleaned.lower() in {"nan", "none", "null"}:
            return None
        digest = hmac.new(self._salt, cleaned.encode("utf-8"), hashlib.sha256).hexdigest()
        return f"client_{digest[:12]}"
