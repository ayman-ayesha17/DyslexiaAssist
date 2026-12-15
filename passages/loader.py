"""Utilities for loading reading passages."""

from pathlib import Path


def load_passage(path: str | Path) -> str:
    """Load and return a reading passage."""

    passage_path = Path(path)

    if not passage_path.exists():
        raise FileNotFoundError(
            f"Passage file not found: {passage_path}"
        )

    text = passage_path.read_text(
        encoding="utf-8"
    ).strip()

    if not text:
        raise ValueError(
            f"Passage is empty: {passage_path}"
        )

    return text