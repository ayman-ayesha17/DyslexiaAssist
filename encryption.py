"""Secure encryption and decryption for reading-session reports."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet


KEY_FILE = Path("report.key")


def _load_or_create_key() -> bytes:
    """Load the encryption key or create it on first use."""

    if KEY_FILE.exists():
        return KEY_FILE.read_bytes()

    key = Fernet.generate_key()

    KEY_FILE.write_bytes(key)

    return key


def encrypt_report(
    report: dict[str, Any],
    output_path: str | Path,
) -> Path:
    """Encrypt a report dictionary and save it to disk."""

    key = _load_or_create_key()

    cipher = Fernet(key)

    report_json = json.dumps(
        report,
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")

    encrypted_data = cipher.encrypt(
        report_json
    )

    output = Path(output_path)

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output.write_bytes(
        encrypted_data
    )

    return output


def decrypt_report(
    encrypted_path: str | Path,
) -> dict[str, Any]:
    """Decrypt an encrypted report."""

    key = _load_or_create_key()

    cipher = Fernet(key)

    encrypted_data = Path(
        encrypted_path
    ).read_bytes()

    decrypted_data = cipher.decrypt(
        encrypted_data
    )

    return json.loads(
        decrypted_data.decode("utf-8")
    )