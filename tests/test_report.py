"""Tests for report.py."""

import json

from report import generate_report, generate_summary


def sample_events() -> list[dict]:
    return [
        {
            "event_type": "transcript",
            "timestamp": 1.0,
            "data": {"text": "Hello"},
        },
        {
            "event_type": "struggle",
            "timestamp": 2.0,
            "data": {"type": "substitution"},
        },
        {
            "event_type": "attention",
            "timestamp": 3.0,
            "data": {"looking_away": True},
        },
        {
            "event_type": "transcript",
            "timestamp": 4.0,
            "data": {"text": "How are you?"},
        },
    ]


def test_generate_summary() -> None:
    summary = generate_summary(sample_events())

    assert summary["total_events"] == 4
    assert summary["transcript_count"] == 2
    assert summary["struggle_count"] == 1
    assert summary["attention_count"] == 1


def test_generate_empty_summary() -> None:
    summary = generate_summary([])

    assert summary == {
        "total_events": 0,
        "transcript_count": 0,
        "struggle_count": 0,
        "attention_count": 0,
    }


def test_generate_report(tmp_path) -> None:
    output_path = tmp_path / "session_report.json"

    result = generate_report(
        sample_events(),
        output_path,
    )

    assert result.exists()
    assert result == output_path


def test_report_contents(tmp_path) -> None:
    output_path = tmp_path / "session_report.json"

    generate_report(
        sample_events(),
        output_path,
    )

    with output_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        report = json.load(file)

    assert "summary" in report
    assert "events" in report

    assert report["summary"]["total_events"] == 4
    assert len(report["events"]) == 4


def test_report_preserves_event_data(tmp_path) -> None:
    output_path = tmp_path / "session_report.json"

    generate_report(
        sample_events(),
        output_path,
    )

    with output_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        report = json.load(file)

    assert report["events"][0]["data"]["text"] == "Hello"
    assert report["events"][1]["data"]["type"] == "substitution"