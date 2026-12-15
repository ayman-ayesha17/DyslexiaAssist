"""Tests for logger.py."""

import json

from logger import SessionLogger


def test_create_logger() -> None:
    logger = SessionLogger(session_id="test_session")

    assert logger.session_id == "test_session"
    assert logger.get_events() == []


def test_log_event() -> None:
    logger = SessionLogger(session_id="test_session")

    event = logger.log_event(
        event_type="transcript",
        data={
            "text": "Hello world",
        },
        timestamp=10.5,
    )

    assert event["event_type"] == "transcript"
    assert event["timestamp"] == 10.5
    assert event["data"]["text"] == "Hello world"


def test_get_events() -> None:
    logger = SessionLogger(session_id="test_session")

    logger.log_event(
        "transcript",
        {"text": "Hello"},
        timestamp=1.0,
    )

    logger.log_event(
        "struggle",
        {"type": "substitution"},
        timestamp=2.0,
    )

    events = logger.get_events()

    assert len(events) == 2
    assert events[0]["event_type"] == "transcript"
    assert events[1]["event_type"] == "struggle"


def test_get_events_by_type() -> None:
    logger = SessionLogger(session_id="test_session")

    logger.log_event(
        "transcript",
        {"text": "Hello"},
    )

    logger.log_event(
        "struggle",
        {"type": "omission"},
    )

    logger.log_event(
        "struggle",
        {"type": "substitution"},
    )

    struggles = logger.get_events_by_type("struggle")

    assert len(struggles) == 2


def test_save_session(tmp_path) -> None:
    logger = SessionLogger(session_id="test_session")

    logger.log_event(
        "transcript",
        {"text": "Hello"},
        timestamp=1.0,
    )

    file_path = logger.save(tmp_path)

    assert file_path.exists()
    assert file_path.name == "test_session.json"

    with file_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        data = json.load(file)

    assert len(data) == 1
    assert data[0]["event_type"] == "transcript"


def test_clear() -> None:
    logger = SessionLogger(session_id="test_session")

    logger.log_event(
        "transcript",
        {"text": "Hello"},
    )

    assert len(logger.get_events()) == 1

    logger.clear()

    assert logger.get_events() == []