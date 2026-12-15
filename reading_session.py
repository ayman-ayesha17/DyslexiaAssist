"""Orchestrates one complete dyslexia reading session."""

from __future__ import annotations

import logging
import re
import threading
import time
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Optional

from aligner import AlignmentResult, align_text
from attention import AttentionThread
from logger import SessionLogger
from passages.loader import load_passage
from pronunciation import get_syllables
from report import generate_report
from speech import SpeechThread
from struggle import StruggleEvent


logger = logging.getLogger(__name__)


PREPARATION_SECONDS = 5
WORD_TIMEOUT_SECONDS = 13.0
WHISPER_CHUNK_SECONDS = 4.0
SAMPLE_RATE = 16000
FUZZY_MATCH_THRESHOLD = 0.82


class ReadingSession:
    """Coordinate speech, reading struggles and attention."""

    def __init__(
        self,
        passage_path: str | Path,
        session_id: Optional[str] = None,
        enable_attention: bool = True,
        enable_speech: bool = True,
        model_path: str = "face_landmarker.task",
    ) -> None:

        self.passage_path = Path(passage_path)

        self.passage = load_passage(
            self.passage_path
        )

        self.passage_words = self._prepare_words(
            self.passage
        )

        self.session_logger = SessionLogger(
            session_id=session_id
        )

        self.enable_attention = enable_attention
        self.enable_speech = enable_speech
        self.model_path = model_path

        self._speech_thread: Optional[SpeechThread] = None

        self._attention_thread: Optional[
            AttentionThread
        ] = None

        self._timeout_thread: Optional[
            threading.Thread
        ] = None

        self.started_at: Optional[float] = None
        self.stopped_at: Optional[float] = None

        self._running = False

        self.current_word_index = 0

        self.current_word_started_at: Optional[
            float
        ] = None

        self._completed_word_indices: set[int] = set()

        self._current_word_attempts: list[str] = []

        self.alignment_results: list[
            AlignmentResult
        ] = []

        self.struggle_events: list[
            StruggleEvent
        ] = []

        self._latest_transcript = ""

        self._latest_attempt = ""

        self._latest_reading_status = "waiting"

        self._latest_attention_status = "unknown"

        self._latest_yaw_degrees: Optional[float] = None

        self._timed_out_words: set[int] = set()

        self._shown_struggles: set[str] = set()

        # Latest struggle information exposed to frontend.
        self._latest_struggle_word = ""

        self._latest_struggle_syllables: list[str] = []

        self._timeout_stop_event = threading.Event()

        self._state_lock = threading.Lock()

    # =============================================================
    # WORD PREPARATION
    # =============================================================

    def _prepare_words(
        self,
        text: str,
    ) -> list[str]:

        return re.findall(
            r"[A-Za-z]+",
            text.lower(),
        )

    # =============================================================
    # NORMALIZATION
    # =============================================================

    def _normalize_word(
        self,
        word: str,
    ) -> str:

        return re.sub(
            r"[^a-z]",
            "",
            word.lower(),
        )

    # =============================================================
    # WORD SIMILARITY
    # =============================================================

    def _word_similarity(
        self,
        expected: str,
        actual: str,
    ) -> float:

        expected = self._normalize_word(
            expected
        )

        actual = self._normalize_word(
            actual
        )

        if not expected or not actual:
            return 0.0

        if expected == actual:
            return 1.0

        return SequenceMatcher(
            None,
            expected,
            actual,
        ).ratio()

    # =============================================================
    # CURRENT WORD
    # =============================================================

    def _get_current_expected_word(
        self,
    ) -> Optional[str]:

        with self._state_lock:

            if (
                self.current_word_index
                >= len(self.passage_words)
            ):
                return None

            return self.passage_words[
                self.current_word_index
            ]

    # =============================================================
    # PUBLIC STATE
    # =============================================================

    def get_state(self) -> dict[str, Any]:
        """Return the current reading state."""

        with self._state_lock:

            now = time.time()

            if (
                self.current_word_index
                < len(self.passage_words)
            ):
                current_word = self.passage_words[
                    self.current_word_index
                ]
            else:
                current_word = None

            # -----------------------------------------------------
            # Timer
            # -----------------------------------------------------

            if (
                self.current_word_started_at is not None
                and current_word is not None
                and self._running
            ):

                elapsed = max(
                    0.0,
                    now - self.current_word_started_at,
                )

            else:

                elapsed = 0.0

            remaining = max(
                0.0,
                WORD_TIMEOUT_SECONDS - elapsed,
            )

            # -----------------------------------------------------
            # Counts
            # -----------------------------------------------------

            completed_count = len(
                self._completed_word_indices
            )

            total_words = len(
                self.passage_words
            )

            session_complete = (
                total_words > 0
                and self.current_word_index >= total_words
            )

            progress = (
                completed_count / total_words
                if total_words > 0
                else 0.0
            )

            progress = min(
                1.0,
                max(
                    0.0,
                    progress,
                ),
            )

            # -----------------------------------------------------
            # Struggle words
            # -----------------------------------------------------

            struggle_words = []

            for event in self.struggle_events:

                expected = getattr(
                    event,
                    "expected",
                    "",
                )

                if expected:
                    struggle_words.append(
                        expected
                    )

            struggle_words = list(
                dict.fromkeys(
                    struggle_words
                )
            )

            current_word_is_struggle = (
                current_word is not None
                and current_word in struggle_words
            )

            # -----------------------------------------------------
            # Distraction count
            # -----------------------------------------------------

            distraction_events = (
                self.session_logger.get_events_by_type(
                    "distraction"
                )
            )

            distraction_count = len(
                distraction_events
            )

            # -----------------------------------------------------
            # State
            # -----------------------------------------------------

            return {
                "is_running": self._running,

                "session_id":
                    self.session_logger.session_id,

                "passage":
                    self.passage,

                "passage_words":
                    list(self.passage_words),

                "total_words":
                    total_words,

                "current_word_index":
                    self.current_word_index,

                "current_word":
                    current_word,

                "completed_word_indices":
                    sorted(
                        self._completed_word_indices
                    ),

                "completed_count":
                    completed_count,

                "progress":
                    progress,

                "session_complete":
                    session_complete,

                "current_word_elapsed_seconds":
                    elapsed,

                "current_word_remaining_seconds":
                    remaining,

                "word_timeout_seconds":
                    WORD_TIMEOUT_SECONDS,

                "current_word_timed_out":
                    (
                        self.current_word_index
                        in self._timed_out_words
                    ),

                "latest_transcript":
                    self._latest_transcript,

                "latest_attempt":
                    self._latest_attempt,

                "latest_reading_status":
                    self._latest_reading_status,

                "current_word_attempts":
                    list(
                        self._current_word_attempts
                    ),

                "alignment_results": [
                    result.to_dict()
                    for result in self.alignment_results
                ],

                "struggle_count":
                    len(self.struggle_events),

                "struggle_words":
                    struggle_words,

                "current_word_is_struggle":
                    current_word_is_struggle,

                # -------------------------------------------------
                # Latest syllable support
                # -------------------------------------------------

                "latest_struggle_word":
                    self._latest_struggle_word,

                "latest_struggle_syllables":
                    list(
                        self._latest_struggle_syllables
                    ),

                # -------------------------------------------------
                # Attention
                # -------------------------------------------------

                "attention_status":
                    self._latest_attention_status,

                "yaw_degrees":
                    self._latest_yaw_degrees,

                "distraction_count":
                    distraction_count,
            }

    # =============================================================
    # START
    # =============================================================

    def start(self) -> None:
        """Start the reading session."""

        if self._running:
            raise RuntimeError(
                "Reading session is already running."
            )

        print()
        print("=" * 60)
        print("              GET READY TO READ")
        print("=" * 60)
        print()

        print(
            "Take your time and get comfortable."
        )

        print(
            "The session will begin after the countdown."
        )

        print()

        for seconds in range(
            PREPARATION_SECONDS,
            0,
            -1,
        ):

            print(
                f"Starting in {seconds}..."
            )

            time.sleep(1)

        print()
        print("START READING NOW!")
        print()

        self.started_at = time.time()

        self._running = True

        with self._state_lock:

            self.current_word_index = 0

            self._completed_word_indices.clear()

            self._current_word_attempts.clear()

            self._timed_out_words.clear()

            self._shown_struggles.clear()

            self.alignment_results.clear()

            self.struggle_events.clear()

            self._latest_transcript = ""

            self._latest_attempt = ""

            self._latest_reading_status = "waiting"

            self._latest_attention_status = "unknown"

            self._latest_yaw_degrees = None

            self._latest_struggle_word = ""

            self._latest_struggle_syllables = []

            self.current_word_started_at = (
                self.started_at
            )

        self._timeout_stop_event.clear()

        self.session_logger.log_event(
            event_type="session_start",
            data={
                "passage_path":
                    str(self.passage_path),

                "passage":
                    self.passage,

                "word_timeout_seconds":
                    WORD_TIMEOUT_SECONDS,
            },
            timestamp=self.started_at,
        )

        # ---------------------------------------------------------
        # Timeout monitor
        # ---------------------------------------------------------

        self._timeout_thread = threading.Thread(
            target=self._timeout_monitor,
            name="ReadingTimeoutMonitor",
            daemon=True,
        )

        self._timeout_thread.start()

        # ---------------------------------------------------------
        # Speech
        # ---------------------------------------------------------

        if self.enable_speech:

            self._speech_thread = SpeechThread(
                on_transcript=self._handle_transcript,
                chunk_seconds=WHISPER_CHUNK_SECONDS,
                sample_rate=SAMPLE_RATE,
            )

            self._speech_thread.start()

        # ---------------------------------------------------------
        # Attention
        # ---------------------------------------------------------

        if self.enable_attention:

            self._attention_thread = AttentionThread(
                on_distraction=self._handle_distraction,
                on_attention=self._handle_attention,
                model_path=self.model_path,
            )

            self._attention_thread.start()

    # =============================================================
    # TIMEOUT MONITOR
    # =============================================================

    def _timeout_monitor(self) -> None:
        """Monitor the current word independently of Whisper."""

        while (
            self._running
            and not self._timeout_stop_event.is_set()
        ):

            time.sleep(0.2)

            if not self._running:
                break

            self._check_current_word_timeout()

    # =============================================================
    # TIMEOUT
    # =============================================================

    def _check_current_word_timeout(self) -> None:
        """Create a struggle only after the 13-second timeout."""

        with self._state_lock:

            if not self._running:
                return

            if (
                self.current_word_index
                >= len(self.passage_words)
            ):
                return

            if self.current_word_started_at is None:

                self.current_word_started_at = (
                    time.time()
                )

                return

            elapsed = (
                time.time()
                - self.current_word_started_at
            )

            if elapsed < WORD_TIMEOUT_SECONDS:
                return

            word_index = (
                self.current_word_index
            )

            expected_word = (
                self.passage_words[
                    word_index
                ]
            )

            if word_index in self._timed_out_words:
                return

            self._timed_out_words.add(
                word_index
            )

            attempts = list(
                self._current_word_attempts
            )

            self._current_word_attempts.clear()

            actual_attempt = (
                attempts[-1]
                if attempts
                else ""
            )

            self._latest_attempt = (
                actual_attempt
            )

            self._latest_reading_status = (
                "timeout"
            )

            self._completed_word_indices.add(
                word_index
            )

            self.current_word_index += 1

            if (
                self.current_word_index
                < len(self.passage_words)
            ):

                self.current_word_started_at = (
                    time.time()
                )

            else:

                self.current_word_started_at = None

        self._record_struggle(
            expected_word=expected_word,
            actual_word=actual_attempt,
            status="timeout",
            timestamp=time.time(),
        )

    # =============================================================
    # STOP
    # =============================================================

    def stop(self) -> None:
        """Stop the reading session."""

        if not self._running:
            return

        self._running = False

        self._timeout_stop_event.set()

        if self._speech_thread is not None:
            self._speech_thread.stop()

        if self._attention_thread is not None:
            self._attention_thread.stop()

        if self._timeout_thread is not None:

            self._timeout_thread.join(
                timeout=2.0
            )

        if self._speech_thread is not None:

            self._speech_thread.join(
                timeout=10.0
            )

        if self._attention_thread is not None:

            self._attention_thread.join(
                timeout=10.0
            )

        self.stopped_at = time.time()

        duration = (
            self.stopped_at - self.started_at
            if self.started_at is not None
            else 0.0
        )

        self.session_logger.log_event(
            event_type="session_end",
            data={
                "duration_seconds": duration,
            },
            timestamp=self.stopped_at,
        )

    # =============================================================
    # SPEECH CALLBACK
    # =============================================================

    def _handle_transcript(
        self,
        text: str,
        timestamp: float,
    ) -> None:
        """Process one Whisper transcript."""

        spoken_words = self._prepare_words(
            text
        )

        if not spoken_words:
            return

        self.session_logger.log_event(
            event_type="transcript",
            data={
                "text": text,
            },
            timestamp=timestamp,
        )

        with self._state_lock:

            self._latest_transcript = text

            if (
                self.current_word_index
                >= len(self.passage_words)
            ):

                self._latest_reading_status = (
                    "completed"
                )

                return

            current_index = (
                self.current_word_index
            )

            expected_word = (
                self.passage_words[
                    current_index
                ]
            )

        # ---------------------------------------------------------
        # Alignment
        # ---------------------------------------------------------

        actual_text = " ".join(
            spoken_words
        )

        alignment_results = align_text(
            expected_word,
            actual_text,
        )

        with self._state_lock:

            self.alignment_results = (
                alignment_results
            )

        self.session_logger.log_event(
            event_type="alignment",
            data={
                "current_word":
                    expected_word,

                "current_word_index":
                    current_index,

                "results": [
                    result.to_dict()
                    for result in alignment_results
                ],
            },
            timestamp=timestamp,
        )

        # ---------------------------------------------------------
        # Check word
        # ---------------------------------------------------------

        match_found, matched_word, similarity = (
            self._contains_correct_word(
                expected_word,
                spoken_words,
            )
        )

        # =========================================================
        # CORRECT
        # =========================================================

        if match_found:

            with self._state_lock:

                if (
                    self.current_word_index
                    != current_index
                ):
                    return

                self._completed_word_indices.add(
                    current_index
                )

                self.current_word_index += 1

                self._current_word_attempts.clear()

                self._latest_attempt = (
                    matched_word
                    if matched_word
                    else actual_text
                )

                self._latest_reading_status = (
                    "correct"
                )

                if (
                    self.current_word_index
                    < len(self.passage_words)
                ):

                    self.current_word_started_at = (
                        time.time()
                    )

                else:

                    self.current_word_started_at = None

            self.session_logger.log_event(
                event_type="word_correct",
                data={
                    "word":
                        expected_word,

                    "index":
                        current_index,

                    "spoken_word":
                        matched_word,

                    "similarity":
                        round(
                            similarity,
                            3,
                        ),
                },
                timestamp=timestamp,
            )

            print(
                f"✓ {expected_word}"
            )

            return

        # =========================================================
        # INCORRECT ATTEMPT
        # =========================================================

        with self._state_lock:

            if (
                self.current_word_index
                != current_index
            ):
                return

            self._current_word_attempts.append(
                actual_text
            )

            self._latest_attempt = (
                actual_text
            )

            self._latest_reading_status = (
                "not_yet_correct"
            )

        self.session_logger.log_event(
            event_type="reading_attempt",
            data={
                "expected":
                    expected_word,

                "actual":
                    actual_text,

                "status":
                    "not_yet_correct",
            },
            timestamp=timestamp,
        )

    # =============================================================
    # CURRENT WORD MATCHING
    # =============================================================

    def _contains_correct_word(
        self,
        expected_word: str,
        spoken_words: list[str],
    ) -> tuple[bool, str, float]:

        expected = self._normalize_word(
            expected_word
        )

        if not expected:
            return (
                False,
                "",
                0.0,
            )

        best_word = ""

        best_similarity = 0.0

        for spoken_word in spoken_words:

            normalized_spoken = (
                self._normalize_word(
                    spoken_word
                )
            )

            if not normalized_spoken:
                continue

            if normalized_spoken == expected:

                return (
                    True,
                    spoken_word,
                    1.0,
                )

            similarity = self._word_similarity(
                expected,
                normalized_spoken,
            )

            if similarity > best_similarity:

                best_similarity = similarity

                best_word = spoken_word

        if (
            best_similarity
            >= FUZZY_MATCH_THRESHOLD
        ):

            return (
                True,
                best_word,
                best_similarity,
            )

        return (
            False,
            best_word,
            best_similarity,
        )

    # =============================================================
    # STRUGGLE
    # =============================================================

    def _record_struggle(
        self,
        expected_word: str,
        actual_word: str,
        status: str,
        timestamp: float,
    ) -> None:
        """Record a genuine struggle."""

        if not expected_word:
            return

        syllables = get_syllables(
            expected_word
        )

        # ---------------------------------------------------------
        # Make syllables immediately available to the frontend.
        # ---------------------------------------------------------

        with self._state_lock:

            self._latest_struggle_word = (
                expected_word
            )

            self._latest_struggle_syllables = (
                list(syllables)
            )

        event = StruggleEvent(
            event_type=status,
            expected=expected_word,
            actual=actual_word,
            severity="medium",
        )

        with self._state_lock:

            self.struggle_events.append(
                event
            )

        self.session_logger.log_event(
            event_type="struggle",
            data={
                **event.to_dict(),

                "syllables":
                    syllables,

                "timeout_seconds":
                    WORD_TIMEOUT_SECONDS,
            },
            timestamp=timestamp,
        )

        with self._state_lock:

            if expected_word in self._shown_struggles:
                return

            self._shown_struggles.add(
                expected_word
            )

        print()
        print("=" * 55)
        print("                 READING SUPPORT")
        print("=" * 55)
        print()

        print(
            f"Word: {expected_word}"
        )

        print(
            "Syllables: "
            + " | ".join(syllables)
        )

        print()

        print(
            "Take your time and try the word again."
        )

        print()

    # =============================================================
    # ATTENTION
    # =============================================================

    def _handle_attention(
        self,
        status: str,
        yaw_degrees: float,
    ) -> None:

        with self._state_lock:

            self._latest_attention_status = status

            self._latest_yaw_degrees = yaw_degrees

        self.session_logger.log_event(
            event_type="attention",
            data={
                "status":
                    status,

                "yaw_degrees":
                    yaw_degrees,
            },
            timestamp=time.time(),
        )

    # =============================================================
    # DISTRACTION
    # =============================================================

    def _handle_distraction(
        self,
        timestamp_seconds: float,
    ) -> None:

        with self._state_lock:

            self._latest_attention_status = (
                "distracted"
            )

        self.session_logger.log_event(
            event_type="distraction",
            data={
                "timestamp_seconds":
                    timestamp_seconds,
            },
            timestamp=time.time(),
        )

    # =============================================================
    # INFORMATION
    # =============================================================

    def get_events(
        self,
    ) -> list[dict[str, Any]]:

        return self.session_logger.get_events()

    def get_transcripts(
        self,
    ) -> list[dict[str, Any]]:

        return self.session_logger.get_events_by_type(
            "transcript"
        )

    def get_struggles(
        self,
    ) -> list[dict[str, Any]]:

        return self.session_logger.get_events_by_type(
            "struggle"
        )

    def get_attention_events(
        self,
    ) -> list[dict[str, Any]]:

        return self.session_logger.get_events_by_type(
            "attention"
        )

    def get_distraction_events(
        self,
    ) -> list[dict[str, Any]]:

        return self.session_logger.get_events_by_type(
            "distraction"
        )

    # =============================================================
    # SAVE
    # =============================================================

    def save_session(
        self,
        directory: str | Path = "sessions",
    ) -> Path:

        return self.session_logger.save(
            directory=directory
        )

    def generate_report(
        self,
        output_path: str | Path | None = None,
    ) -> Path:

        if output_path is None:

            output_path = (
                Path("reports")
                / f"{self.session_logger.session_id}.json"
            )

        return generate_report(
            self.get_events(),
            output_path,
        )

    # =============================================================
    # PROPERTIES
    # =============================================================

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def session_id(self) -> str:
        return self.session_logger.session_id

    @property
    def speech_thread(
        self,
    ) -> Optional[SpeechThread]:

        return self._speech_thread

    @property
    def attention_thread(
        self,
    ) -> Optional[AttentionThread]:

        return self._attention_thread


# =============================================================
# STANDALONE TEST
# =============================================================

def main() -> None:

    logging.basicConfig(
        level=logging.CRITICAL
    )

    passage_path = (
        Path("passages")
        / "sample.txt"
    )

    passage = load_passage(
        passage_path
    )

    print()
    print("=" * 60)
    print(
        "        DYSLEXIA-AWARE READING ASSISTANT"
    )
    print("=" * 60)
    print()

    print("Read the passage below:")
    print()

    print("-" * 60)
    print(passage)
    print("-" * 60)

    print()

    print(
        "You will get 5 seconds to prepare."
    )

    print(
        "You have 13 seconds for each word."
    )

    print(
        "Pauses and incorrect attempts are okay "
        "within those 13 seconds."
    )

    print(
        "A syllable breakdown appears only "
        "after the 13 seconds are exceeded."
    )

    print()

    session = ReadingSession(
        passage_path=passage_path,
        enable_attention=True,
        enable_speech=True,
    )

    session.start()

    try:

        input(
            "Press ENTER when you finish reading..."
        )

    except KeyboardInterrupt:

        pass

    finally:

        session.stop()

    session_file = session.save_session()

    report_file = session.generate_report()

    print()

    print("=" * 60)
    print(
        "              SESSION COMPLETE"
    )
    print("=" * 60)

    print()

    events = session.get_events()

    correct_events = [
        event
        for event in events
        if event.get("event_type")
        == "word_correct"
    ]

    struggle_events = [
        event
        for event in events
        if event.get("event_type")
        == "struggle"
    ]

    correct_count = len(
        correct_events
    )

    struggle_count = len(
        struggle_events
    )

    completed_count = (
        correct_count
        + struggle_count
    )

    accuracy = (
        correct_count
        / completed_count
        * 100
        if completed_count > 0
        else 0.0
    )

    print(
        f"Correct words: {correct_count}"
    )

    print(
        f"Struggles: {struggle_count}"
    )

    print(
        f"Completed words: {completed_count}"
    )

    print(
        f"Accuracy: {accuracy:.2f}%"
    )

    print()

    if struggle_events:

        print(
            "Words that need practice:"
        )

        shown = set()

        for event in struggle_events:

            data = event.get(
                "data",
                {},
            )

            if not isinstance(
                data,
                dict,
            ):
                data = {}

            word = data.get(
                "expected",
                event.get(
                    "expected",
                    "",
                ),
            )

            word = str(word).strip()

            if (
                not word
                or word in shown
            ):
                continue

            shown.add(word)

            syllables = data.get(
                "syllables",
                [],
            )

            if not isinstance(
                syllables,
                list,
            ):
                syllables = []

            print(
                f"- {word}: "
                + " | ".join(
                    str(item)
                    for item in syllables
                )
            )

    else:

        print(
            "No reading difficulties detected."
        )

    print()

    print(
        f"Session saved: {session_file}"
    )

    print(
        f"Report saved: {report_file}"
    )

    print()


if __name__ == "__main__":
    main()