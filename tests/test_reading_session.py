from pathlib import Path

from reading_session import ReadingSession


PASSAGE_PATH = Path("passages/sample.txt")


def test_reading_session_initialization():
    session = ReadingSession(
        PASSAGE_PATH,
        enable_speech=False,
        enable_attention=False,
    )

    assert session.passage
    assert session.session_id
    assert session.is_running is False


def test_reading_session_start_stop():
    session = ReadingSession(
        PASSAGE_PATH,
        enable_speech=False,
        enable_attention=False,
    )

    session.start()

    assert session.is_running is True

    session.stop()

    assert session.is_running is False


def test_reading_session_records_lifecycle_events():
    session = ReadingSession(
        PASSAGE_PATH,
        enable_speech=False,
        enable_attention=False,
    )

    session.start()
    session.stop()

    events = session.get_events()

    assert len(events) == 2
    assert events[0]["event_type"] == "session_start"
    assert events[1]["event_type"] == "session_end"


def test_reading_session_processes_transcript():
    session = ReadingSession(
        PASSAGE_PATH,
        enable_speech=False,
        enable_attention=False,
    )

    session.start()

    session._handle_transcript(
        "The little boy walked to school every morning",
        1000.0,
    )

    session.stop()

    transcripts = session.get_transcripts()
    struggles = session.get_struggles()

    assert len(transcripts) == 1
    assert transcripts[0]["data"]["text"] == (
        "The little boy walked to school every morning"
    )

    assert len(struggles) > 0


def test_reading_session_generates_report(tmp_path):
    session = ReadingSession(
        PASSAGE_PATH,
        enable_speech=False,
        enable_attention=False,
    )

    session.start()

    session._handle_transcript(
        "The little boy walked to school every morning",
        1000.0,
    )

    session.stop()

    report_path = tmp_path / "session_report.json"

    result = session.generate_report(
        report_path
    )

    assert result == report_path
    assert report_path.exists()