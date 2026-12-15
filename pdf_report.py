"""Generate a human-readable PDF from encrypted reading-session reports."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    ParagraphStyle,
    getSampleStyleSheet,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from encryption import decrypt_report
from report import load_progress_history


PDF_REPORT_DIRECTORY = Path("reports") / "pdf"


def _safe_int(
    value: Any,
    default: int = 0,
) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _get_summary(
    report: dict[str, Any],
) -> dict[str, Any]:
    summary = report.get(
        "summary",
        {},
    )

    if isinstance(summary, dict):
        return summary

    return {}


def _get_difficult_words(
    summary: dict[str, Any],
) -> list[str]:

    words = summary.get(
        "difficult_words",
        [],
    )

    if not isinstance(words, list):
        return []

    result = []

    for word in words:
        clean_word = str(
            word
        ).strip().lower()

        if clean_word and clean_word not in result:
            result.append(clean_word)

    return result


def _table_style(
    header: bool = False,
) -> TableStyle:

    commands = [
        (
            "BACKGROUND",
            (0, 0),
            (0, -1),
            colors.lightgrey,
        ),
        (
            "FONTNAME",
            (0, 0),
            (0, -1),
            "Helvetica-Bold",
        ),
        (
            "FONTSIZE",
            (0, 0),
            (-1, -1),
            9,
        ),
        (
            "GRID",
            (0, 0),
            (-1, -1),
            0.5,
            colors.grey,
        ),
        (
            "PADDING",
            (0, 0),
            (-1, -1),
            6,
        ),
    ]

    if header:
        commands.extend(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.lightgrey,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
            ]
        )

    return TableStyle(commands)


def create_pdf_report(
    encrypted_report_path: str | Path,
    output_path: str | Path | None = None,
) -> Path:

    encrypted_path = Path(
        encrypted_report_path
    )

    if not encrypted_path.exists():
        raise FileNotFoundError(
            f"Encrypted report not found: {encrypted_path}"
        )

    report = decrypt_report(
        encrypted_path
    )

    if not isinstance(report, dict):
        raise ValueError(
            "Encrypted report does not contain valid report data."
        )

    summary = _get_summary(
        report
    )

    progress = load_progress_history(
        encrypted_path.parent.parent
    )

    if output_path is None:

        PDF_REPORT_DIRECTORY.mkdir(
            parents=True,
            exist_ok=True,
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        output_path = (
            PDF_REPORT_DIRECTORY
            / f"reading_report_{timestamp}.pdf"
        )

    output = Path(
        output_path
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    document = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Dyslexia-Aware Reading Progress Report",
        author="Dyslexia-Aware Reading Assistant",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=20,
        leading=24,
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=10,
        leading=14,
        spaceAfter=18,
    )

    heading_style = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        spaceBefore=12,
        spaceAfter=8,
    )

    normal_style = ParagraphStyle(
        "ReportNormal",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        spaceAfter=6,
    )

    small_style = ParagraphStyle(
        "ReportSmall",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
        spaceAfter=4,
    )

    story = []

    story.append(
        Paragraph(
            "Dyslexia-Aware Reading Assistant",
            title_style,
        )
    )

    story.append(
        Paragraph(
            "Reading Progress Report",
            subtitle_style,
        )
    )

    # =========================================================
    # SESSION INFORMATION
    # =========================================================

    story.append(
        Paragraph(
            "Session Information",
            heading_style,
        )
    )

    session_id = report.get(
        "session_id"
    )

    if not session_id:
        session_id = encrypted_path.stem

    generated_at = datetime.now().strftime(
        "%d %B %Y, %I:%M %p"
    )

    session_table = Table(
        [
            [
                "Session ID",
                str(session_id),
            ],
            [
                "Report Generated",
                generated_at,
            ],
        ],
        colWidths=[
            45 * mm,
            125 * mm,
        ],
    )

    session_table.setStyle(
        _table_style()
    )

    story.append(
        session_table
    )

    # =========================================================
    # CURRENT SESSION
    # =========================================================

    story.append(
        Paragraph(
            "Current Session Summary",
            heading_style,
        )
    )

    completed_words = _safe_int(
        summary.get(
            "completed_word_count",
            0,
        )
    )

    correct_words = _safe_int(
        summary.get(
            "correct_word_count",
            0,
        )
    )

    struggles = _safe_int(
        summary.get(
            "struggle_count",
            0,
        )
    )

    attempts = _safe_int(
        summary.get(
            "reading_attempt_count",
            0,
        )
    )

    transcripts = _safe_int(
        summary.get(
            "transcript_count",
            0,
        )
    )

    total_events = _safe_int(
        summary.get(
            "total_events",
            0,
        )
    )

    attention_events = _safe_int(
        summary.get(
            "attention_count",
            0,
        )
    )

    distraction_events = _safe_int(
        summary.get(
            "distraction_count",
            0,
        )
    )

    current_table = Table(
        [
            [
                "Words Completed",
                str(completed_words),
            ],
            [
                "Words Completed Without Struggle",
                str(correct_words),
            ],
            [
                "Words Needing Support",
                str(struggles),
            ],
            [
                "Reading Attempts",
                str(attempts),
            ],
            [
                "Transcripts",
                str(transcripts),
            ],
            [
                "Total Events",
                str(total_events),
            ],
            [
                "Attention Events",
                str(attention_events),
            ],
            [
                "Distraction Events",
                str(distraction_events),
            ],
        ],
        colWidths=[
            90 * mm,
            80 * mm,
        ],
    )

    current_table.setStyle(
        _table_style()
    )

    story.append(
        current_table
    )

    # =========================================================
    # SUPPORT WORDS
    # =========================================================

    story.append(
        Paragraph(
            "Words That Needed Support",
            heading_style,
        )
    )

    difficult_words = _get_difficult_words(
        summary
    )

    if difficult_words:

        for word in difficult_words:
            story.append(
                Paragraph(
                    f"• {word}",
                    normal_style,
                )
            )

    else:

        story.append(
            Paragraph(
                "No words required support in this session.",
                normal_style,
            )
        )

    # =========================================================
    # OVERALL PROGRESS
    # =========================================================

    story.append(
        Paragraph(
            "Progress Across Sessions",
            heading_style,
        )
    )

    sessions_analyzed = _safe_int(
        progress.get(
            "sessions_analyzed",
            0,
        )
    )

    total_completed = _safe_int(
        progress.get(
            "total_completed_words",
            0,
        )
    )

    total_correct = _safe_int(
        progress.get(
            "total_correct_words",
            0,
        )
    )

    total_struggles = _safe_int(
        progress.get(
            "total_struggles",
            0,
        )
    )

    trend = str(
        progress.get(
            "trend",
            "unknown",
        )
    ).replace(
        "_",
        " ",
    ).title()

    completed_change = _safe_int(
        progress.get(
            "completed_change_from_previous",
            0,
        )
    )

    struggle_change = _safe_int(
        progress.get(
            "struggle_change_from_previous",
            0,
        )
    )

    progress_table = Table(
        [
            [
                "Sessions Analyzed",
                str(sessions_analyzed),
            ],
            [
                "Total Words Completed",
                str(total_completed),
            ],
            [
                "Total Words Completed Without Struggle",
                str(total_correct),
            ],
            [
                "Total Words Needing Support",
                str(total_struggles),
            ],
            [
                "Completed Words Change",
                f"{completed_change:+d}",
            ],
            [
                "Struggles Change",
                f"{struggle_change:+d}",
            ],
            [
                "Progress Trend",
                trend,
            ],
        ],
        colWidths=[
            105 * mm,
            65 * mm,
        ],
    )

    progress_table.setStyle(
        _table_style()
    )

    story.append(
        progress_table
    )

    # =========================================================
    # REPEATED DIFFICULT WORDS
    # =========================================================

    story.append(
        Paragraph(
            "Repeated Difficult Words",
            heading_style,
        )
    )

    repeated_words = progress.get(
        "repeated_difficult_words",
        [],
    )

    if (
        isinstance(repeated_words, list)
        and repeated_words
    ):

        repeated_table_data = [
            [
                "Word",
                "Sessions With Difficulty",
            ]
        ]

        for item in repeated_words:

            if not isinstance(
                item,
                dict,
            ):
                continue

            word = str(
                item.get(
                    "word",
                    "",
                )
            ).strip()

            count = _safe_int(
                item.get(
                    "struggle_sessions",
                    0,
                )
            )

            if word:
                repeated_table_data.append(
                    [
                        word,
                        str(count),
                    ]
                )

        if len(repeated_table_data) > 1:

            repeated_table = Table(
                repeated_table_data,
                colWidths=[
                    90 * mm,
                    80 * mm,
                ],
            )

            repeated_table.setStyle(
                _table_style(
                    header=True
                )
            )

            story.append(
                repeated_table
            )

    else:

        story.append(
            Paragraph(
                "No repeated difficult words identified yet.",
                normal_style,
            )
        )

    # =========================================================
    # SESSION HISTORY
    # =========================================================

    session_history = progress.get(
        "session_history",
        [],
    )

    if (
        isinstance(session_history, list)
        and session_history
    ):

        story.append(
            Paragraph(
                "Session History",
                heading_style,
            )
        )

        history_table_data = [
            [
                "Session",
                "Completed",
                "No Struggle",
                "Support Needed",
            ]
        ]

        for session in session_history:

            if not isinstance(
                session,
                dict,
            ):
                continue

            session_number = session.get(
                "session_number",
                "",
            )

            completed = _safe_int(
                session.get(
                    "completed_word_count",
                    0,
                )
            )

            correct = _safe_int(
                session.get(
                    "correct_word_count",
                    0,
                )
            )

            struggles_count = _safe_int(
                session.get(
                    "struggle_count",
                    0,
                )
            )

            history_table_data.append(
                [
                    str(session_number),
                    str(completed),
                    str(correct),
                    str(struggles_count),
                ]
            )

        if len(history_table_data) > 1:

            history_table = Table(
                history_table_data,
                colWidths=[
                    30 * mm,
                    45 * mm,
                    45 * mm,
                    50 * mm,
                ],
            )

            history_table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.lightgrey,
                        ),
                        (
                            "FONTNAME",
                            (0, 0),
                            (-1, 0),
                            "Helvetica-Bold",
                        ),
                        (
                            "FONTSIZE",
                            (0, 0),
                            (-1, -1),
                            9,
                        ),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.5,
                            colors.grey,
                        ),
                        (
                            "ALIGN",
                            (0, 0),
                            (-1, -1),
                            "CENTER",
                        ),
                        (
                            "PADDING",
                            (0, 0),
                            (-1, -1),
                            6,
                        ),
                    ]
                )
            )

            story.append(
                history_table
            )

    # =========================================================
    # REPORT INTERPRETATION
    # =========================================================

    story.append(
        Paragraph(
            "Progress Interpretation",
            heading_style,
        )
    )

    if sessions_analyzed <= 1:

        interpretation = (
            "This is the first recorded session. "
            "Future sessions will be compared with this "
            "session to track reading progress."
        )

    elif trend == "Improving":

        interpretation = (
            "The reading history shows improvement based "
            "on completed words and the number of words "
            "requiring support."
        )

    elif trend == "Needs Attention":

        interpretation = (
            "The recent reading history shows that some "
            "words may require additional reading support."
        )

    else:

        interpretation = (
            "The reading history is currently stable. "
            "Continue monitoring completed words and "
            "words requiring support across future sessions."
        )

    story.append(
        Paragraph(
            interpretation,
            normal_style,
        )
    )

    # =========================================================
    # PRIVACY
    # =========================================================

    story.append(
        Spacer(
            1,
            15,
        )
    )

    story.append(
        Paragraph(
            "Privacy note: Original session reports are stored "
            "in encrypted form. Historical progress is read "
            "from encrypted reports. This PDF is generated "
            "only when requested.",
            small_style,
        )
    )

    document.build(
        story
    )

    return output


def create_pdf_from_latest_report(
    reports_directory: str | Path = "reports",
) -> Path:
    """Create a new PDF from the newest encrypted session report."""

    reports_directory = Path(
        reports_directory
    )

    encrypted_directory = (
        reports_directory / "encrypted"
    )

    if not encrypted_directory.exists():
        raise FileNotFoundError(
            "No encrypted reports directory found."
        )

    reports = list(
        encrypted_directory.glob("*.enc")
    )

    if not reports:
        raise FileNotFoundError(
            "No encrypted reports found."
        )

    latest_report = max(
        reports,
        key=lambda path: path.stat().st_mtime,
    )

    print()
    print(
        f"Using latest session report: "
        f"{latest_report.name}"
    )

    return create_pdf_report(
        latest_report
    )


def main() -> None:

    print()
    print("=" * 60)
    print("              PDF REPORT TEST")
    print("=" * 60)
    print()

    try:

        pdf_path = create_pdf_from_latest_report()

        print()
        print(
            "PDF created successfully!"
        )

        print()
        print(
            f"PDF path: {pdf_path}"
        )

        print()
        print(
            "Current session report was used."
        )

        print(
            "Previous encrypted sessions were included "
            "in the progress section."
        )

    except FileNotFoundError as error:

        print(
            f"ERROR: {error}"
        )

    except Exception as error:

        print(
            f"ERROR creating PDF: {error}"
        )

    print()
    print("=" * 60)
    print("                 TEST COMPLETE")
    print("=" * 60)
    print()


if __name__ == "__main__":
    main()