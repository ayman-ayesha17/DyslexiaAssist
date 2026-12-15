"""Microphone audio capture and Whisper transcription."""

from __future__ import annotations

import logging
import queue
import threading
import time
from dataclasses import asdict, dataclass
from typing import Callable, Optional

import numpy as np
import pyaudio
import whisper

from config import (
    CHUNK_SECONDS,
    SAMPLE_RATE,
    WHISPER_MODEL_NAME,
)


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Audio Configuration
# ---------------------------------------------------------------------------

AUDIO_FORMAT = pyaudio.paInt16
CHANNELS = 1
BYTES_PER_SAMPLE = 2
FRAMES_PER_BUFFER = 1024

DEFAULT_SAMPLE_RATE = SAMPLE_RATE
DEFAULT_CHUNK_SECONDS = CHUNK_SECONDS

MIN_CHUNK_SECONDS = 0.5
MAX_CHUNK_SECONDS = 10.0


# ---------------------------------------------------------------------------
# Transcript event
# ---------------------------------------------------------------------------

@dataclass
class TranscriptEvent:
    """
    Represents one piece of transcribed speech.

    text:
        Clean Whisper transcript for this audio chunk.

    timestamp:
        Unix timestamp representing when recording of this chunk started.
    """

    text: str
    timestamp: float

    def to_dict(self) -> dict:
        """Convert the event into a dictionary."""
        return asdict(self)


TranscriptCallback = Callable[[str, float], None]


# ---------------------------------------------------------------------------
# Speech thread
# ---------------------------------------------------------------------------

class SpeechThread(threading.Thread):
    """
    Background thread responsible for:

    1. Opening the microphone.
    2. Recording fixed-length audio chunks.
    3. Sending chunks to Whisper.
    4. Creating TranscriptEvent objects.
    5. Storing transcript events in a thread-safe queue.
    6. Sending transcripts through the callback.
    """

    def __init__(
        self,
        on_transcript: TranscriptCallback,
        chunk_seconds: float = DEFAULT_CHUNK_SECONDS,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
    ) -> None:

        super().__init__(
            name="SpeechThread",
            daemon=True,
        )

        if not callable(on_transcript):
            raise TypeError(
                "on_transcript must be a callable."
            )

        if not (
            MIN_CHUNK_SECONDS
            <= chunk_seconds
            <= MAX_CHUNK_SECONDS
        ):
            raise ValueError(
                f"chunk_seconds must be between "
                f"{MIN_CHUNK_SECONDS} and "
                f"{MAX_CHUNK_SECONDS} seconds."
            )

        if sample_rate <= 0:
            raise ValueError(
                "sample_rate must be greater than zero."
            )

        self._on_transcript = on_transcript
        self._chunk_seconds = float(chunk_seconds)
        self._sample_rate = int(sample_rate)

        self._stop_event = threading.Event()

        self._pa: Optional[pyaudio.PyAudio] = None
        self._stream: Optional[pyaudio.Stream] = None

        self._transcript_queue: queue.Queue[TranscriptEvent] = (
            queue.Queue()
        )

        logger.info(
            "Loading Whisper model %r...",
            WHISPER_MODEL_NAME,
        )

        try:
            self._model = whisper.load_model(
                WHISPER_MODEL_NAME
            )

        except Exception:
            logger.exception(
                "Failed to load Whisper model."
            )
            raise

        logger.info(
            "Whisper model loaded successfully."
        )

    # -----------------------------------------------------------------------
    # Thread lifecycle
    # -----------------------------------------------------------------------

    def run(self) -> None:
        """Start microphone recording and transcription."""

        logger.info(
            "Speech thread starting."
        )

        try:
            self._pa = pyaudio.PyAudio()

        except Exception:
            logger.exception(
                "Failed to initialise PyAudio."
            )
            return

        try:

            if not self._has_usable_microphone():
                logger.error(
                    "No usable microphone detected."
                )
                return

            self._stream = self._open_input_stream()

            if self._stream is None:
                logger.error(
                    "Could not open microphone stream."
                )
                return

            logger.info(
                "Microphone open: recording %.2f second "
                "chunks at %d Hz",
                self._chunk_seconds,
                self._sample_rate,
            )

            self._record_and_transcribe_loop()

        except Exception:
            logger.exception(
                "Speech thread encountered an unexpected error."
            )

        finally:
            self._close_audio()

    def stop(self) -> None:
        """Stop recording and release resources."""

        logger.info(
            "Stopping speech thread."
        )

        self._stop_event.set()

        stream = self._stream

        if stream is not None:

            try:
                if stream.is_active():
                    stream.stop_stream()

            except Exception:
                logger.warning(
                    "Error while stopping microphone stream.",
                    exc_info=True,
                )

    # -----------------------------------------------------------------------
    # Microphone
    # -----------------------------------------------------------------------

    def _has_usable_microphone(self) -> bool:
        """Check whether a usable default microphone exists."""

        assert self._pa is not None

        try:
            device_info = (
                self._pa.get_default_input_device_info()
            )

        except OSError as exc:
            logger.error(
                "No microphone found: %s",
                exc,
            )
            return False

        except Exception:
            logger.exception(
                "Unable to query microphone."
            )
            return False

        max_input_channels = int(
            device_info.get(
                "maxInputChannels",
                0,
            )
        )

        if max_input_channels < 1:

            logger.error(
                "Default audio device has no input channels: %s",
                device_info.get(
                    "name",
                    "unknown",
                ),
            )

            return False

        logger.info(
            "Microphone detected: %s",
            device_info.get(
                "name",
                "unknown",
            ),
        )

        return True

    def _open_input_stream(
        self,
    ) -> Optional[pyaudio.Stream]:
        """Open the default microphone."""

        assert self._pa is not None

        try:

            return self._pa.open(
                format=AUDIO_FORMAT,
                channels=CHANNELS,
                rate=self._sample_rate,
                input=True,
                frames_per_buffer=FRAMES_PER_BUFFER,
            )

        except OSError as exc:

            logger.error(
                "Failed to open microphone stream: %s",
                exc,
            )

            return None

        except Exception:

            logger.exception(
                "Unexpected error opening microphone stream."
            )

            return None

    # -----------------------------------------------------------------------
    # Recording
    # -----------------------------------------------------------------------

    def _calculate_chunk_bytes(self) -> int:
        """
        Calculate the exact number of bytes required for one chunk.

        Audio format:
            int16 = 2 bytes/sample
            mono   = 1 channel
        """

        frame_count = int(
            self._chunk_seconds
            * self._sample_rate
        )

        return (
            frame_count
            * CHANNELS
            * BYTES_PER_SAMPLE
        )

    def _record_and_transcribe_loop(self) -> None:
        """Continuously record and transcribe microphone chunks."""

        assert self._stream is not None

        chunk_byte_count = (
            self._calculate_chunk_bytes()
        )

        logger.info(
            "Audio chunk size: %d bytes",
            chunk_byte_count,
        )

        while not self._stop_event.is_set():

            chunk_started_at = time.time()

            raw_audio = self._read_chunk(
                chunk_byte_count
            )

            if raw_audio is None:
                break

            self._transcribe_chunk(
                raw_audio,
                chunk_started_at,
            )

    def _read_chunk(
        self,
        chunk_byte_count: int,
    ) -> Optional[bytes]:
        """Read one complete microphone audio chunk."""

        assert self._stream is not None

        buffer = bytearray()

        try:

            while (
                len(buffer) < chunk_byte_count
                and not self._stop_event.is_set()
            ):

                remaining = (
                    chunk_byte_count
                    - len(buffer)
                )

                frame_count = min(
                    FRAMES_PER_BUFFER,
                    remaining
                    // (
                        CHANNELS
                        * BYTES_PER_SAMPLE
                    ),
                )

                if frame_count <= 0:
                    break

                data = self._stream.read(
                    frame_count,
                    exception_on_overflow=False,
                )

                buffer.extend(data)

        except OSError as exc:

            logger.error(
                "Microphone read failed: %s",
                exc,
            )

            return None

        except Exception:

            logger.exception(
                "Unexpected error while reading microphone."
            )

            return None

        if self._stop_event.is_set():
            return None

        if len(buffer) < chunk_byte_count:
            return None

        return bytes(buffer)

    # -----------------------------------------------------------------------
    # Whisper transcription
    # -----------------------------------------------------------------------

    def _transcribe_chunk(
        self,
        raw_audio: bytes,
        timestamp_seconds: float,
    ) -> None:
        """Transcribe one microphone chunk using Whisper."""

        audio = (
            np.frombuffer(
                raw_audio,
                dtype=np.int16,
            )
            .astype(np.float32)
            / 32768.0
        )

        transcription_started_at = time.perf_counter()

        try:

            result = self._model.transcribe(
                audio,
                fp16=False,
            )

        except Exception:

            logger.exception(
                "Whisper transcription failed."
            )

            return

        transcription_elapsed = (
            time.perf_counter()
            - transcription_started_at
        )

        text = str(
            result.get(
                "text",
                "",
            )
        ).strip()

        if not text:

            logger.debug(
                "Whisper returned an empty transcript."
            )

            logger.debug(
                "Whisper processing time: %.3f seconds",
                transcription_elapsed,
            )

            return

        event = TranscriptEvent(
            text=text,
            timestamp=timestamp_seconds,
        )

        self._transcript_queue.put(event)

        logger.info(
            "Transcript: %s",
            text,
        )

        logger.info(
            "Whisper processing time: %.3f seconds "
            "(chunk: %.2f seconds)",
            transcription_elapsed,
            self._chunk_seconds,
        )

        try:

            self._on_transcript(
                event.text,
                event.timestamp,
            )

        except Exception:

            logger.exception(
                "Transcript callback failed."
            )

    # -----------------------------------------------------------------------
    # Transcript queue
    # -----------------------------------------------------------------------

    def get_transcript(
        self,
        timeout: Optional[float] = None,
    ) -> Optional[TranscriptEvent]:
        """
        Retrieve the next transcript event.

        Returns None when no transcript is available
        before the timeout.
        """

        try:

            return self._transcript_queue.get(
                timeout=timeout
            )

        except queue.Empty:

            return None

    def get_all_transcripts(
        self,
    ) -> list[TranscriptEvent]:
        """Retrieve all currently queued transcript events."""

        events: list[TranscriptEvent] = []

        while True:

            try:

                events.append(
                    self._transcript_queue.get_nowait()
                )

            except queue.Empty:
                break

        return events

    # -----------------------------------------------------------------------
    # Cleanup
    # -----------------------------------------------------------------------

    def _close_audio(self) -> None:
        """Close microphone stream and terminate PyAudio."""

        stream = self._stream
        self._stream = None

        if stream is not None:

            try:

                if stream.is_active():
                    stream.stop_stream()

            except Exception:

                logger.warning(
                    "Error stopping microphone stream "
                    "during cleanup.",
                    exc_info=True,
                )

            try:

                stream.close()

            except Exception:

                logger.warning(
                    "Error closing microphone stream.",
                    exc_info=True,
                )

        pa = self._pa
        self._pa = None

        if pa is not None:

            try:

                pa.terminate()

            except Exception:

                logger.warning(
                    "Error terminating PyAudio.",
                    exc_info=True,
                )

        logger.info(
            "Speech thread audio resources released"
        )


# ---------------------------------------------------------------------------
# Standalone manual test
# ---------------------------------------------------------------------------

def _print_transcript(
    text: str,
    timestamp: float,
) -> None:
    """Print transcripts received from SpeechThread."""

    print(
        f"[{timestamp:.3f}] {text}"
    )


def main() -> None:
    """Run microphone transcription manually."""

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
    print("          MICROPHONE / WHISPER TEST")
    print("=" * 60)
    print()

    print(
        "Speak normally into your microphone."
    )

    print(
        "Press Enter to stop."
    )

    print()

    print(
        f"Chunk size: {DEFAULT_CHUNK_SECONDS:.1f} seconds"
    )

    print()

    speech_thread = SpeechThread(
        on_transcript=_print_transcript,
        chunk_seconds=DEFAULT_CHUNK_SECONDS,
        sample_rate=DEFAULT_SAMPLE_RATE,
    )

    speech_thread.start()

    try:

        input()

    except KeyboardInterrupt:

        pass

    finally:

        speech_thread.stop()

        speech_thread.join(
            timeout=10.0
        )

        if speech_thread.is_alive():

            logger.warning(
                "Speech thread did not exit within timeout."
            )

    print()
    print(
        "Microphone test finished."
    )


if __name__ == "__main__":
    main()