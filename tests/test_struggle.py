"""Tests for struggle.py."""

from aligner import AlignmentResult, align_text
from struggle import StruggleEvent, detect_struggles


def test_no_struggle_for_correct_reading() -> None:
    results = align_text(
        "The little boy",
        "The little boy",
    )

    events = detect_struggles(results)

    assert events == []


def test_substitution_detected() -> None:
    results = align_text(
        "The boy went home",
        "The boy go home",
    )

    events = detect_struggles(results)

    assert len(events) == 1
    assert events[0].event_type == "substitution"
    assert events[0].expected == "went"
    assert events[0].actual == "go"
    assert events[0].severity == "medium"


def test_omission_detected() -> None:
    results = align_text(
        "The boy went home",
        "The boy home",
    )

    events = detect_struggles(results)

    assert any(
        event.event_type == "omission"
        and event.expected == "went"
        for event in events
    )


def test_insertion_detected() -> None:
    results = align_text(
        "The boy went home",
        "The boy quickly went home",
    )

    events = detect_struggles(results)

    assert any(
        event.event_type == "insertion"
        and event.actual == "quickly"
        and event.severity == "low"
        for event in events
    )


def test_struggle_event_to_dict() -> None:
    event = StruggleEvent(
        event_type="substitution",
        expected="went",
        actual="go",
        severity="medium",
    )

    assert event.to_dict() == {
        "event_type": "substitution",
        "expected": "went",
        "actual": "go",
        "severity": "medium",
    }


def test_multiple_struggles() -> None:
    results = align_text(
        "The boy went to school",
        "The boy go school",
    )

    events = detect_struggles(results)

    assert len(events) == 2
    assert events[0].event_type == "substitution"
    assert events[1].event_type == "omission"