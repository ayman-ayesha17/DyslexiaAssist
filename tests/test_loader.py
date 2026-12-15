from pathlib import Path

import pytest

from passages.loader import load_passage


def test_load_passage() -> None:
    text = load_passage("passages/sample.txt")

    assert text
    assert "The little boy" in text


def test_load_passage_returns_string() -> None:
    text = load_passage("passages/sample.txt")

    assert isinstance(text, str)


def test_missing_passage() -> None:
    with pytest.raises(FileNotFoundError):
        load_passage("passages/missing.txt")


def test_empty_passage(tmp_path: Path) -> None:
    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("", encoding="utf-8")

    with pytest.raises(ValueError):
        load_passage(empty_file)