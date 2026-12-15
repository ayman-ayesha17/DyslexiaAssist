"""Session event logging for the dyslexia reading assistant."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)


class SessionLogger:
    """Stores reading-session events in memory and optionally on disk."""

    def __init__(self, session_id: str | None = None) -> None:
        self.session_id = session_id or datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        self.events: list[dict[str, Any]] = []

    def log_event(
        self,
        event_type: str,
        data: dict[str, Any] | None = None,
        timestamp: float | None = None,
    ) -> dict[str, Any]:
        """Record one event."""

        event = {
            "event_type": event_type,
            "timestamp": (
                timestamp
                if timestamp is not None
                else datetime.now().timestamp()
            ),
            "data": data or {},
        }

        self.events.append(event)

        logger.info(
            "Session event: %s",
            event_type,
        )

        return event

    def get_events(self) -> list[dict[str, Any]]:
        """Return all recorded events."""

        return list(self.events)

    def get_events_by_type(
        self,
        event_type: str,
    ) -> list[dict[str, Any]]:
        """Return events matching a specific event type."""

        return [
            event
            for event in self.events
            if event["event_type"] == event_type
        ]

    def save(self, directory: str | Path = "sessions") -> Path:
        """Save the current session as a JSON file."""

        directory_path = Path(directory)
        directory_path.mkdir(
            parents=True,
            exist_ok=True,
        )

        file_path = directory_path / f"{self.session_id}.json"

        with file_path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                self.events,
                file,
                indent=2,
                ensure_ascii=False,
            )

        logger.info(
            "Session saved: %s",
            file_path,
        )

        return file_path

    def clear(self) -> None:
        """Remove all events from the current session."""

        self.events.clear()