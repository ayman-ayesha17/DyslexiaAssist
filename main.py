"""Main entry point for the Dyslexia-Aware Reading Assistant."""

from __future__ import annotations

import logging
from pathlib import Path

from reading_session import ReadingSession
from pdf_report import create_pdf_from_latest_report


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

PASSAGE_PATH = Path("passages") / "sample.txt"
MODEL_PATH = "face_landmarker.task"


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------

def main() -> None:
    """Run one complete dyslexia reading session."""

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s "
            "[%(levelname)s] "
            "%(name)s: %(message)s"
        ),
    )

    print()
    print("=" * 60)
    print("        DYSLEXIA-AWARE READING ASSISTANT")
    print("=" * 60)
    print()

    # -----------------------------------------------------------------------
    # Check passage
    # -----------------------------------------------------------------------

    if not PASSAGE_PATH.is_file():
        print(
            f"ERROR: Passage not found: {PASSAGE_PATH}"
        )
        return

    print(
        f"Passage: {PASSAGE_PATH}"
    )

    print()
    print("Expected passage:")
    print("-" * 60)

    print(
        PASSAGE_PATH.read_text(
            encoding="utf-8"
        ).strip()
    )

    print("-" * 60)
    print()

    # -----------------------------------------------------------------------
    # Create reading session
    # -----------------------------------------------------------------------

    print("Preparing reading session...")

    try:

        session = ReadingSession(
            passage_path=PASSAGE_PATH,
            enable_speech=True,
            enable_attention=True,
            model_path=MODEL_PATH,
        )

    except Exception as exc:

        logger.exception(
            "Failed to create reading session."
        )

        print()
        print(
            f"ERROR: Could not initialise the reading session: {exc}"
        )

        return

    print(
        f"Session ID: {session.session_id}"
    )

    print()

    # -----------------------------------------------------------------------
    # Start session
    # -----------------------------------------------------------------------

    try:

        session.start()

    except Exception as exc:

        logger.exception(
            "Failed to start reading session."
        )

        print()
        print(
            f"ERROR: Could not start the reading session: {exc}"
        )

        return

    print("=" * 60)
    print("                  SESSION RUNNING")
    print("=" * 60)
    print()

    print("🎙️  Microphone: ACTIVE")
    print("📷  Camera: ACTIVE")
    print("🧠  Whisper: TRANSCRIBING")
    print("👁️  Attention monitoring: ACTIVE")

    print()
    print("Read the passage aloud.")
    print("Look at the screen while reading.")
    print()
    print("Press ENTER to finish the session.")
    print("=" * 60)
    print()

    # -----------------------------------------------------------------------
    # Keep main thread waiting
    # -----------------------------------------------------------------------

    try:

        input()

    except KeyboardInterrupt:

        print()
        print("Keyboard interrupt received.")

    finally:

        print()
        print("Stopping reading session...")

        session.stop()

    # -----------------------------------------------------------------------
    # Save session
    # -----------------------------------------------------------------------

    print()
    print("Saving session data...")

    session_file = None

    try:

        session_file = session.save_session()

    except Exception as exc:

        logger.exception(
            "Failed to save session."
        )

        print(
            f"WARNING: Could not save session: {exc}"
        )

    # -----------------------------------------------------------------------
    # Generate encrypted report
    # -----------------------------------------------------------------------

    print()
    print("Generating report...")

    report_file = None

    try:

        report_file = session.generate_report()

    except Exception as exc:

        logger.exception(
            "Failed to generate report."
        )

        print(
            f"WARNING: Could not generate report: {exc}"
        )

    # -----------------------------------------------------------------------
    # Generate human-readable PDF
    # -----------------------------------------------------------------------

    print()
    print("Generating PDF report...")

    pdf_file = None

    try:

        pdf_file = create_pdf_from_latest_report()

        print(
            f"PDF report created: {pdf_file}"
        )

    except Exception as exc:

        logger.exception(
            "Failed to generate PDF report."
        )

        print(
            f"WARNING: Could not generate PDF report: {exc}"
        )

    # -----------------------------------------------------------------------
    # Final summary
    # -----------------------------------------------------------------------

    print()
    print("=" * 60)
    print("                 SESSION COMPLETE")
    print("=" * 60)
    print()

    print(
        f"Session ID:       {session.session_id}"
    )

    print(
        f"Events recorded:  {len(session.get_events())}"
    )

    print(
        f"Transcripts:      {len(session.get_transcripts())}"
    )

    print(
        f"Struggles:        {len(session.get_struggles())}"
    )

    print(
        f"Attention events: {len(session.get_attention_events())}"
    )

    print(
        f"Distractions:     {len(session.get_distraction_events())}"
    )

    print()

    if session_file is not None:

        print(
            f"Session saved:    {session_file}"
        )

    if report_file is not None:

        print(
            f"Report saved:     {report_file}"
        )

    if pdf_file is not None:

        print(
            f"PDF report saved: {pdf_file}"
        )

    print()
    print("=" * 60)
    print("              APPLICATION FINISHED")
    print("=" * 60)
    print()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()