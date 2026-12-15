"""Integration test for alignment, struggle detection, logging and reporting."""

from aligner import align_text
from logger import SessionLogger
from report import generate_report
from struggle import detect_struggles


def test_full_reading_pipeline(tmp_path) -> None:
    expected = "The little boy went home"
    actual = "The little boy go home"

    # 1. Align expected text with Whisper transcript.
    alignment = align_text(expected, actual)

    # 2. Detect reading struggles.
    struggles = detect_struggles(alignment)

    # 3. Log transcript and struggles.
    session_logger = SessionLogger(session_id="integration_test")

    session_logger.log_event(
        "transcript",
        {"text": actual},
        timestamp=1.0,
    )

    for struggle in struggles:
        session_logger.log_event(
            "struggle",
            struggle.to_dict(),
            timestamp=1.0,
        )

    # 4. Verify struggles were detected.
    assert len(struggles) > 0

    # 5. Generate report.
    report_path = tmp_path / "report.json"

    result = generate_report(
        session_logger.get_events(),
        report_path,
    )

    # 6. Verify report exists.
    assert result.exists()

    # 7. Verify logged data.
    events = session_logger.get_events()

    assert len(events) >= 2
    assert events[0]["event_type"] == "transcript"
    assert any(
        event["event_type"] == "struggle"
        for event in events
    )