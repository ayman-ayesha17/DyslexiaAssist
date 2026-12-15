"""Automated tests for the speech module."""

from __future__ import annotations

import queue

import pytest

from speech import (
    DEFAULT_CHUNK_SECONDS,
    DEFAULT_SAMPLE_RATE,
    SpeechThread,
    TranscriptEvent,
)


# ---------------------------------------------------------------------------
# TranscriptEvent tests
# ---------------------------------------------------------------------------

def test_transcript_event_to_dict() -> None:
    """TranscriptEvent should convert to the expected dictionary."""

    event = TranscriptEvent(
        text="Hello world",
        timestamp=10.5,
    )

    assert event.to_dict() == {
        "text": "Hello world",
        "timestamp": 10.5,
    }


def test_transcript_event_values() -> None:
    """TranscriptEvent should preserve text and timestamp."""

    event = TranscriptEvent(
        text="The little boy walked",
        timestamp=25.0,
    )

    assert event.text == "The little boy walked"
    assert event.timestamp == 25.0


# ---------------------------------------------------------------------------
# Configuration tests
# ---------------------------------------------------------------------------

def test_default_sample_rate() -> None:
    """Speech module should use 16 kHz audio."""

    assert DEFAULT_SAMPLE_RATE == 16000


def test_default_chunk_seconds() -> None:
    """Final speech configuration should use 2.5-second chunks."""

    assert DEFAULT_CHUNK_SECONDS == 2.5


def test_chunk_size_calculation() -> None:
    """A 2.5-second, 16 kHz, mono int16 chunk is 80000 bytes."""

    thread = SpeechThread.__new__(SpeechThread)

    thread._chunk_seconds = 2.5
    thread._sample_rate = 16000

    assert thread._calculate_chunk_bytes() == 80000


# ---------------------------------------------------------------------------
# Queue tests
# ---------------------------------------------------------------------------

def test_transcript_queue() -> None:
    """Transcript events should be retrievable from the queue."""

    thread = SpeechThread.__new__(SpeechThread)

    thread._transcript_queue = queue.Queue()

    event = TranscriptEvent(
        text="The little boy walked",
        timestamp=25.0,
    )

    thread._transcript_queue.put(event)

    result = thread.get_transcript(timeout=1.0)

    assert result is not None
    assert result.text == "The little boy walked"
    assert result.timestamp == 25.0


def test_empty_transcript_queue() -> None:
    """get_transcript should return None when the queue is empty."""

    thread = SpeechThread.__new__(SpeechThread)

    thread._transcript_queue = queue.Queue()

    result = thread.get_transcript(timeout=0.1)

    assert result is None


def test_get_all_transcripts() -> None:
    """get_all_transcripts should return all queued events."""

    thread = SpeechThread.__new__(SpeechThread)

    thread._transcript_queue = queue.Queue()

    first = TranscriptEvent(
        text="Hello",
        timestamp=1.0,
    )

    second = TranscriptEvent(
        text="How are you?",
        timestamp=2.0,
    )

    thread._transcript_queue.put(first)
    thread._transcript_queue.put(second)

    events = thread.get_all_transcripts()

    assert len(events) == 2
    assert events[0].text == "Hello"
    assert events[1].text == "How are you?"

    # Queue should now be empty.
    assert thread.get_transcript(timeout=0.1) is None


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------

def test_invalid_chunk_size_too_small() -> None:
    """Chunks below the supported minimum should be rejected."""

    with pytest.raises(ValueError):

        SpeechThread(
            on_transcript=lambda text, timestamp: None,
            chunk_seconds=0.1,
            sample_rate=16000,
        )


def test_invalid_chunk_size_too_large() -> None:
    """Chunks above the supported maximum should be rejected."""

    with pytest.raises(ValueError):

        SpeechThread(
            on_transcript=lambda text, timestamp: None,
            chunk_seconds=20.0,
            sample_rate=16000,
        )


def test_invalid_sample_rate() -> None:
    """A non-positive sample rate should be rejected."""

    with pytest.raises(ValueError):

        SpeechThread(
            on_transcript=lambda text, timestamp: None,
            chunk_seconds=2.5,
            sample_rate=0,
        )