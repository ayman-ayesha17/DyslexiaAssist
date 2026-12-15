
from __future__ import annotations

import logging
import os
import smtplib
import threading
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from reading_session import ReadingSession
from pdf_report import create_pdf_from_latest_report


load_dotenv()

logger = logging.getLogger(__name__)


# ============================================================
# CONFIGURATION
# ============================================================

PASSAGE_PATH = Path("passages") / "sample.txt"
MODEL_PATH = "face_landmarker.task"

REPORT_DIR = Path(
    r"C:\Users\Hi\OneDrive\Desktop\dyslexia_2\dyslexia_assistant_friend\dyslexia_assistant_friend\reports\pdf"
)


# ============================================================
# FASTAPI
# ============================================================

app = FastAPI(
    title="Dyslexia-Aware Reading Assistant API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# SESSION STORAGE
# ============================================================

session: ReadingSession | None = None
session_lock = threading.Lock()
latest_pdf_path: Path | None = None


class EmailReportRequest(BaseModel):
    recipient_email: str = Field(min_length=5, max_length=254)


# ============================================================
# REPORT DOWNLOAD
# ============================================================

@app.get("/api/report/download")
def download_report():
    if latest_pdf_path is None:
        raise HTTPException(
            status_code=404,
            detail="No PDF report has been generated yet. Stop a reading session first.",
        )

    if not latest_pdf_path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"PDF report not found: {latest_pdf_path}",
        )

    return FileResponse(
        path=str(latest_pdf_path),
        media_type="application/pdf",
        filename="reading_session_report.pdf",
        headers={
            "Content-Disposition": 'attachment; filename="reading_session_report.pdf"'
        },
    )


# ============================================================
# EMAIL PDF REPORT
# ============================================================

@app.post("/api/report/email")
def email_report(request: EmailReportRequest) -> dict[str, Any]:
    """Email the latest generated PDF report."""

    global latest_pdf_path

    recipient = request.recipient_email.strip()

    if (
        "@" not in recipient
        or recipient.startswith("@")
        or recipient.endswith("@")
        or "." not in recipient.rsplit("@", 1)[-1]
    ):
        raise HTTPException(
            status_code=422,
            detail="Please enter a valid recipient email address.",
        )

    if latest_pdf_path is None or not latest_pdf_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="No PDF report is available. Stop the reading session first.",
        )

    sender = os.getenv("REPORT_SENDER_EMAIL")
    app_password = os.getenv("REPORT_SENDER_PASSWORD")
    smtp_server = os.getenv("REPORT_SMTP_SERVER", "smtp.gmail.com")

    try:
        smtp_port = int(os.getenv("REPORT_SMTP_PORT", "587"))
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="REPORT_SMTP_PORT must be a valid port number in .env.",
        )

    if not sender or not app_password:
        raise HTTPException(
            status_code=500,
            detail=(
                "Email settings are missing. Configure "
                "REPORT_SENDER_EMAIL and REPORT_SENDER_PASSWORD in .env."
            ),
        )

    message = EmailMessage()
    message["Subject"] = (
        "Dyslexia-Aware Reading Assistant - Session Report"
    )
    message["From"] = sender
    message["To"] = recipient

    message.set_content(
        "Hello,\n\n"
        "Please find attached the PDF reading session report.\n\n"
        "This report is intended to help track reading practice and progress.\n\n"
        "Regards,\n"
        "Dyslexia-Aware Reading Assistant"
    )

    try:
        pdf_bytes = latest_pdf_path.read_bytes()

        message.add_attachment(
            pdf_bytes,
            maintype="application",
            subtype="pdf",
            filename="reading_session_report.pdf",
        )

        with smtplib.SMTP(
            smtp_server,
            smtp_port,
            timeout=20,
        ) as smtp:
            smtp.starttls()
            smtp.login(sender, app_password)
            smtp.send_message(message)

        logger.info("PDF report emailed to %s", recipient)

        return {
            "success": True,
            "message": f"Report emailed successfully to {recipient}.",
        }

    except Exception:
        logger.exception("Failed to email the PDF report.")

        raise HTTPException(
            status_code=500,
            detail=(
                "Could not send the report. Check your Gmail App Password, "
                "SMTP settings, and internet connection."
            ),
        )


# ============================================================
# START SESSION
# ============================================================

@app.post("/api/start")
def start_session() -> dict[str, Any]:
    """Create and start a new reading session."""

    global session

    with session_lock:
        if session is not None and session.is_running:
            raise HTTPException(
                status_code=409,
                detail="A reading session is already running.",
            )

        if not PASSAGE_PATH.is_file():
            raise HTTPException(
                status_code=404,
                detail=f"Passage not found: {PASSAGE_PATH}",
            )

        try:
            session = ReadingSession(
                passage_path=PASSAGE_PATH,
                enable_speech=True,
                enable_attention=True,
                model_path=MODEL_PATH,
            )

            session.start()

            logger.info(
                "Reading session started: %s",
                session.session_id,
            )

            return {
                "success": True,
                "message": "Reading session started.",
                "session_id": session.session_id,
                "state": session.get_state(),
            }

        except Exception as exc:
            logger.exception("Failed to start reading session.")
            session = None

            raise HTTPException(
                status_code=500,
                detail=str(exc),
            )


# ============================================================
# CURRENT STATE
# ============================================================

@app.get("/api/state")
def get_state() -> dict[str, Any]:
    """Return the current reading session state."""

    if session is None:
        return {
            "is_running": False,
            "session_id": None,
            "current_word": None,
            "current_word_index": 0,
            "completed_count": 0,
            "progress": 0.0,
            "session_complete": False,
            "latest_transcript": "",
            "latest_attempt": "",
            "latest_reading_status": "waiting",
            "current_word_attempts": [],
            "alignment_results": [],
            "struggle_count": 0,
            "distraction_count": 0,
            "struggle_words": [],
            "current_word_is_struggle": False,
            "latest_struggle_word": "",
            "latest_struggle_syllables": [],
            "attention_status": "unknown",
            "yaw_degrees": None,
            "current_word_elapsed_seconds": 0.0,
            "current_word_remaining_seconds": 0.0,
            "word_timeout_seconds": 13.0,
        }

    state = session.get_state()

    state["distraction_count"] = len(
        session.get_distraction_events()
    )

    return state


# ============================================================
# STOP SESSION AND GENERATE PDF
# ============================================================

@app.post("/api/stop")
def stop_session() -> dict[str, Any]:
    """Stop the current session and save its results."""

    global session
    global latest_pdf_path

    with session_lock:
        if session is None:
            raise HTTPException(
                status_code=404,
                detail="No reading session exists.",
            )

        current_session = session

        try:
            if current_session.is_running:
                current_session.stop()

            session_file = current_session.save_session()
            report_file = current_session.generate_report()
            pdf_file = create_pdf_from_latest_report()

            latest_pdf_path = Path(pdf_file)

            if not latest_pdf_path.is_file():
                raise FileNotFoundError(
                    f"PDF report was not created: {latest_pdf_path}"
                )

            final_state = current_session.get_state()

            logger.info(
                "Reading session stopped: %s",
                current_session.session_id,
            )
            logger.info(
                "PDF report created: %s",
                latest_pdf_path,
            )

            return {
                "success": True,
                "message": "Reading session completed.",
                "session_id": current_session.session_id,
                "state": final_state,
                "session_file": str(session_file),
                "report_file": str(report_file),
                "pdf_file": str(latest_pdf_path),
                "download_url": "/api/report/download",
            }

        except Exception as exc:
            logger.exception("Failed to stop reading session.")

            raise HTTPException(
                status_code=500,
                detail=str(exc),
            )


# ============================================================
# PASSAGE
# ============================================================

@app.get("/api/passage")
def get_passage() -> dict[str, Any]:
    """Return the passage used by the reading session."""

    if session is not None:
        return {
            "passage": session.passage,
            "passage_words": list(session.passage_words),
            "total_words": len(session.passage_words),
        }

    if not PASSAGE_PATH.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"Passage not found: {PASSAGE_PATH}",
        )

    passage = PASSAGE_PATH.read_text(
        encoding="utf-8"
    ).strip()

    words = ReadingSession._prepare_words(
        None,
        passage,
    )

    return {
        "passage": passage,
        "passage_words": words,
        "total_words": len(words),
    }


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root() -> dict[str, str]:
    """API information."""

    return {
        "message": "Dyslexia-Aware Reading Assistant API",
        "status": "running",
    }
