"""Basic security and privacy utilities for the reading assistant."""

from __future__ import annotations

import hashlib
import secrets
from pathlib import Path


def hash_text(text: str) -> str:
    """Return a SHA-256 hash of text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def generate_session_id() -> str:
    """Generate a unique random session identifier."""
    return secrets.token_hex(16)


def is_safe_path(path: str | Path, allowed_directory: str | Path) -> bool:
    """Check whether a path stays inside the allowed directory."""

    target = Path(path).resolve()
    allowed = Path(allowed_directory).resolve()

    try:
        target.relative_to(allowed)
        return True
    except ValueError:
        return False


def validate_text(text: str, max_length: int = 10000) -> bool:
    """Validate text before processing or storing it."""

    if not isinstance(text, str):
        return False

    if len(text) > max_length:
        return False

    return True