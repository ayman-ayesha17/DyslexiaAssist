"""Tests for aligner.py."""

from aligner import AlignmentResult, align_text, normalize_text


def test_normalize_text() -> None:
    assert normalize_text("Hello WORLD") == [
        "hello",
        "world",
    ]


def test_correct_words() -> None:
    results = align_text(
        "The little boy",
        "The little boy",
    )

    assert all(
        result.status == "correct"
        for result in results
    )


def test_substitution() -> None:
    results = align_text(
        "The little boy went",
        "The little boy go",
    )

    assert results[-1].status == "substitution"
    assert results[-1].expected == "went"
    assert results[-1].actual == "go"


def test_omission() -> None:
    results = align_text(
        "The little boy went",
        "The little boy",
    )

    assert results[-1].status == "omission"
    assert results[-1].expected == "went"


def test_insertion() -> None:
    results = align_text(
        "The little boy",
        "The little little boy",
    )

    insertions = [
        result
        for result in results
        if result.status == "insertion"
    ]

    assert len(insertions) == 1
    assert insertions[0].actual == "little"
    assert insertions[0].expected == ""


def test_alignment_to_dict() -> None:
    result = AlignmentResult(
        expected="went",
        actual="go",
        status="substitution",
    )

    assert result.to_dict() == {
        "expected": "went",
        "actual": "go",
        "status": "substitution",
    }