"""Session report generation, progress tracking, and encrypted storage."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from encryption import decrypt_report, encrypt_report


DEFAULT_REPORT_DIRECTORY = Path("reports")
ENCRYPTED_REPORT_DIRECTORY = DEFAULT_REPORT_DIRECTORY / "encrypted"


def _get_event_data(event: dict[str, Any]) -> dict[str, Any]:
    data = event.get("data", {})

    if isinstance(data, dict):
        return data

    return {}


def generate_summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Generate a summary from session events."""

    transcript_events = [
        event
        for event in events
        if event.get("event_type") == "transcript"
    ]

    struggle_events = [
        event
        for event in events
        if event.get("event_type") == "struggle"
    ]

    attention_events = [
        event
        for event in events
        if event.get("event_type") == "attention"
    ]

    distraction_events = [
        event
        for event in events
        if event.get("event_type") == "distraction"
    ]

    correct_word_events = [
        event
        for event in events
        if event.get("event_type") == "word_correct"
    ]

    attempt_events = [
        event
        for event in events
        if event.get("event_type") == "reading_attempt"
    ]

    correct_word_count = len(correct_word_events)
    struggle_count = len(struggle_events)

    completed_word_count = (
        correct_word_count + struggle_count
    )

    difficult_words: list[str] = []

    for event in struggle_events:
        data = _get_event_data(event)

        expected_word = data.get("expected", "")

        if not expected_word:
            expected_word = event.get("expected", "")

        word = str(expected_word).strip().lower()

        if word:
            difficult_words.append(word)

    return {
        "total_events": len(events),
        "transcript_count": len(transcript_events),
        "struggle_count": struggle_count,
        "attention_count": len(attention_events),
        "distraction_count": len(distraction_events),
        "correct_word_count": correct_word_count,
        "reading_attempt_count": len(attempt_events),
        "completed_word_count": completed_word_count,
        "difficult_words": difficult_words,
    }


def _find_previous_reports(
    output_path: str | Path,
) -> list[Path]:
    """Find encrypted reports except the current report."""

    output = Path(output_path)

    encrypted_directory = output.parent / "encrypted"

    if not encrypted_directory.exists():
        return []

    current_encrypted_path = (
        encrypted_directory / f"{output.stem}.enc"
    )

    reports = []

    for report_path in encrypted_directory.glob("*.enc"):
        if report_path.resolve() == current_encrypted_path.resolve():
            continue

        reports.append(report_path)

    reports.sort(
        key=lambda path: path.stat().st_mtime
    )

    return reports


def _load_previous_reports(
    output_path: str | Path,
) -> list[dict[str, Any]]:
    """Load previous encrypted reports into memory."""

    previous_paths = _find_previous_reports(
        output_path
    )

    previous_reports = []

    for report_path in previous_paths:
        try:
            report = decrypt_report(report_path)

            if isinstance(report, dict):
                previous_reports.append(report)

        except Exception:
            continue

    return previous_reports


def _extract_report_summary(
    report: dict[str, Any],
) -> dict[str, Any]:
    """Extract or rebuild a report summary."""

    summary = report.get("summary", {})

    if not isinstance(summary, dict):
        summary = {}

    events = report.get("events", [])

    if isinstance(events, list):
        calculated = generate_summary(events)

        for key, value in calculated.items():
            summary[key] = value

    return summary


def generate_progress(
    previous_reports: list[dict[str, Any]],
    current_summary: dict[str, Any],
) -> dict[str, Any]:
    """Calculate progress across all sessions."""

    session_summaries: list[dict[str, Any]] = []

    for report in previous_reports:
        summary = _extract_report_summary(report)

        if isinstance(summary, dict):
            session_summaries.append(summary)

    session_summaries.append(current_summary)

    session_count = len(session_summaries)

    total_completed_words = sum(
        int(
            summary.get(
                "completed_word_count",
                0,
            )
        )
        for summary in session_summaries
    )

    total_correct_words = sum(
        int(
            summary.get(
                "correct_word_count",
                0,
            )
        )
        for summary in session_summaries
    )

    total_struggles = sum(
        int(
            summary.get(
                "struggle_count",
                0,
            )
        )
        for summary in session_summaries
    )

    difficult_word_counter: Counter[str] = Counter()

    for summary in session_summaries:
        words = summary.get(
            "difficult_words",
            [],
        )

        if not isinstance(words, list):
            continue

        unique_words = {
            str(word).strip().lower()
            for word in words
            if str(word).strip()
        }

        for word in unique_words:
            difficult_word_counter[word] += 1

    repeated_difficult_words = [
        {
            "word": word,
            "struggle_sessions": count,
        }
        for word, count in difficult_word_counter.most_common()
        if count >= 2
    ]

    all_difficult_words = [
        {
            "word": word,
            "struggle_sessions": count,
        }
        for word, count in difficult_word_counter.most_common()
    ]

    session_history = []

    for index, summary in enumerate(
        session_summaries,
        start=1,
    ):
        session_history.append(
            {
                "session_number": index,
                "correct_word_count": int(
                    summary.get(
                        "correct_word_count",
                        0,
                    )
                ),
                "completed_word_count": int(
                    summary.get(
                        "completed_word_count",
                        0,
                    )
                ),
                "struggle_count": int(
                    summary.get(
                        "struggle_count",
                        0,
                    )
                ),
                "reading_attempt_count": int(
                    summary.get(
                        "reading_attempt_count",
                        0,
                    )
                ),
                "difficult_words": summary.get(
                    "difficult_words",
                    [],
                ),
            }
        )

    current_completed = int(
        current_summary.get(
            "completed_word_count",
            0,
        )
    )

    current_struggles = int(
        current_summary.get(
            "struggle_count",
            0,
        )
    )

    previous_completed = 0
    previous_struggles = 0

    if len(session_summaries) >= 2:
        previous_summary = session_summaries[-2]

        previous_completed = int(
            previous_summary.get(
                "completed_word_count",
                0,
            )
        )

        previous_struggles = int(
            previous_summary.get(
                "struggle_count",
                0,
            )
        )

    completed_change = (
        current_completed
        - previous_completed
    )

    struggle_change = (
        current_struggles
        - previous_struggles
    )

    if session_count == 1:
        trend = "first_session"

    elif (
        completed_change > 0
        and struggle_change <= 0
    ):
        trend = "improving"

    elif struggle_change > 0:
        trend = "needs_attention"

    else:
        trend = "stable"

    return {
        "sessions_analyzed": session_count,

        "current_completed_word_count": (
            current_completed
        ),

        "current_correct_word_count": int(
            current_summary.get(
                "correct_word_count",
                0,
            )
        ),

        "current_struggle_count": (
            current_struggles
        ),

        "total_completed_words": (
            total_completed_words
        ),

        "total_correct_words": (
            total_correct_words
        ),

        "total_struggles": (
            total_struggles
        ),

        "completed_change_from_previous": (
            completed_change
        ),

        "struggle_change_from_previous": (
            struggle_change
        ),

        "trend": trend,

        "repeated_difficult_words": (
            repeated_difficult_words
        ),

        "all_difficult_words": (
            all_difficult_words
        ),

        "session_history": (
            session_history
        ),
    }


def generate_report(
    events: list[dict[str, Any]],
    output_path: str | Path,
) -> Path:
    """Generate and encrypt the current session report."""

    output = Path(output_path)

    current_summary = generate_summary(events)

    previous_reports = _load_previous_reports(
        output
    )

    progress = generate_progress(
        previous_reports,
        current_summary,
    )

    report = {
        "report_version": 4,
        "summary": current_summary,
        "progress": progress,
        "events": events,
    }

    encrypted_directory = (
        output.parent / "encrypted"
    )

    encrypted_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    encrypted_output = (
        encrypted_directory
        / f"{output.stem}.enc"
    )

    encrypt_report(
        report,
        encrypted_output,
    )

    return encrypted_output


def load_progress_history(
    reports_directory: str | Path = DEFAULT_REPORT_DIRECTORY,
) -> dict[str, Any]:
    """Load progress from all encrypted session reports."""

    reports_directory = Path(
        reports_directory
    )

    encrypted_directory = (
        reports_directory / "encrypted"
    )

    if not encrypted_directory.exists():
        return {
            "sessions_analyzed": 0,
            "session_history": [],
            "message": "No previous sessions found.",
        }

    report_paths = sorted(
        encrypted_directory.glob("*.enc"),
        key=lambda path: path.stat().st_mtime,
    )

    session_history = []

    for index, report_path in enumerate(
        report_paths,
        start=1,
    ):
        try:
            report = decrypt_report(
                report_path
            )

            if not isinstance(report, dict):
                continue

            summary = _extract_report_summary(
                report
            )

            session_history.append(
                {
                    "session_number": index,
                    "report_file": report_path.name,

                    "correct_word_count": int(
                        summary.get(
                            "correct_word_count",
                            0,
                        )
                    ),

                    "completed_word_count": int(
                        summary.get(
                            "completed_word_count",
                            0,
                        )
                    ),

                    "struggle_count": int(
                        summary.get(
                            "struggle_count",
                            0,
                        )
                    ),

                    "reading_attempt_count": int(
                        summary.get(
                            "reading_attempt_count",
                            0,
                        )
                    ),

                    "difficult_words": summary.get(
                        "difficult_words",
                        [],
                    ),
                }
            )

        except Exception:
            continue

    if not session_history:
        return {
            "sessions_analyzed": 0,
            "session_history": [],
            "message": "No readable previous sessions found.",
        }

    total_completed = sum(
        item["completed_word_count"]
        for item in session_history
    )

    total_correct = sum(
        item["correct_word_count"]
        for item in session_history
    )

    total_struggles = sum(
        item["struggle_count"]
        for item in session_history
    )

    word_counter: Counter[str] = Counter()

    for session in session_history:
        words = session.get(
            "difficult_words",
            [],
        )

        if not isinstance(words, list):
            continue

        unique_words = {
            str(word).strip().lower()
            for word in words
            if str(word).strip()
        }

        for word in unique_words:
            word_counter[word] += 1

    repeated_words = [
        {
            "word": word,
            "struggle_sessions": count,
        }
        for word, count in word_counter.most_common()
        if count >= 2
    ]

    if len(session_history) == 1:
        trend = "first_session"

    else:
        first = session_history[0]
        latest = session_history[-1]

        completed_change = (
            latest["completed_word_count"]
            - first["completed_word_count"]
        )

        struggle_change = (
            latest["struggle_count"]
            - first["struggle_count"]
        )

        if (
            completed_change > 0
            and struggle_change <= 0
        ):
            trend = "improving"

        elif struggle_change > 0:
            trend = "needs_attention"

        else:
            trend = "stable"

    return {
        "sessions_analyzed": len(
            session_history
        ),

        "total_completed_words": (
            total_completed
        ),

        "total_correct_words": (
            total_correct
        ),

        "total_struggles": (
            total_struggles
        ),

        "trend": trend,

        "repeated_difficult_words": (
            repeated_words
        ),

        "session_history": (
            session_history
        ),
    }


def main() -> None:
    print()
    print("=" * 60)
    print("             REPORT MODULE TEST")
    print("=" * 60)
    print()

    sample_events = [
        {
            "event_type": "word_correct",
            "timestamp": 1000.0,
            "data": {
                "word": "the",
                "index": 0,
            },
        },
        {
            "event_type": "word_correct",
            "timestamp": 1002.0,
            "data": {
                "word": "little",
                "index": 1,
            },
        },
        {
            "event_type": "struggle",
            "timestamp": 1015.0,
            "data": {
                "expected": "boy",
                "actual": "",
                "severity": "medium",
            },
        },
    ]

    summary = generate_summary(
        sample_events
    )

    print(
        "Correct words:",
        summary["correct_word_count"],
    )

    print(
        "Completed words:",
        summary["completed_word_count"],
    )

    print(
        "Struggles:",
        summary["struggle_count"],
    )

    print(
        "Difficult words:",
        summary["difficult_words"],
    )

    print()
    print("=" * 60)
    print("                 TEST COMPLETE")
    print("=" * 60)
    print()


if __name__ == "__main__":
    main()