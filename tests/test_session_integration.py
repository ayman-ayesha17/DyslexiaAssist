from aligner import align_text
from logger import SessionLogger
from passages.loader import load_passage
from report import generate_report
from struggle import detect_struggles


def test_complete_session(tmp_path) -> None:
    expected_text = load_passage("passages/sample.txt")

    whisper_text = (
        "The little boy walked to school every morning. "
        "He carried a small blue bag and enjoyed reading books "
        "with his friends. His teacher encouraged him to read "
        "slowly and clearly."
    )

    alignment = align_text(
        expected_text,
        whisper_text,
    )

    struggles = detect_struggles(alignment)

    session = SessionLogger(
        session_id="test_session",
    )

    session.log_event(
        "transcript",
        {"text": whisper_text},
        timestamp=1.0,
    )

    for struggle in struggles:
        session.log_event(
            "struggle",
            struggle.to_dict(),
            timestamp=1.0,
        )

    report_path = tmp_path / "session_report.json"

    generate_report(
        session.get_events(),
        report_path,
    )

    assert report_path.exists()
    assert len(session.get_events()) >= 1
    assert len(struggles) == 0