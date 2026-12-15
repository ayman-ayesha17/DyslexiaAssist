"""Integrated console runner for concurrent speech and attention monitoring."""

from __future__ import annotations

import logging
import time

from attention import AttentionThread
from speech import SpeechThread


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

MODEL_PATH = "face_landmarker.task"


# ---------------------------------------------------------------------------
# Speech callback
# ---------------------------------------------------------------------------

def on_transcript(
    text: str,
    timestamp_seconds: float,
) -> None:
    """Handle a transcript produced by the microphone."""

    print(
        f"\n🎙️ [{timestamp_seconds:6.1f}s] {text}"
    )


# ---------------------------------------------------------------------------
# Attention callbacks
# ---------------------------------------------------------------------------

def on_distraction(
    timestamp_seconds: float,
) -> None:
    """Handle a sustained attention/distraction event."""

    print(
        f"\n📷 [{timestamp_seconds:6.1f}s] "
        "Distraction detected: user looked away."
    )


def on_attention(
    status: str,
    yaw_degrees: float,
) -> None:
    """Handle an attention status update."""

    logger.debug(
        "Attention status: %s (yaw=%.1f degrees)",
        status,
        yaw_degrees,
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    """Start speech and attention monitoring concurrently."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    print()
    print("=" * 60)
    print("        DYSLEXIA ASSISTANT - INTEGRATED TEST")
    print("=" * 60)
    print()

    print(
        "Preparing speech and attention threads..."
    )

    # -----------------------------------------------------------------------
    # Create BOTH threads first.
    #
    # Nothing is started yet.
    # -----------------------------------------------------------------------

    attention_thread = AttentionThread(
        on_distraction=on_distraction,
        on_attention=on_attention,
        model_path=MODEL_PATH,
    )

    speech_thread = SpeechThread(
        on_transcript=on_transcript,
        chunk_seconds=3.0,
        sample_rate=16000,
    )

    print(
        "Speech thread created."
    )

    print(
        "Attention thread created."
    )

    print()
    print(
        "Starting both background threads..."
    )
    print()

    try:

        # -------------------------------------------------------------------
        # START BOTH THREADS
        #
        # IMPORTANT:
        #
        # We do NOT wait for the camera to initialize.
        #
        # We do NOT wait for Whisper to initialize.
        #
        # Both are allowed to initialize independently in the background.
        # -------------------------------------------------------------------

        start_time = time.monotonic()

        print(
            "🎙️ Starting microphone thread..."
        )

        speech_thread.start()

        print(
            "📷 Starting camera thread..."
        )

        attention_thread.start()

        print()

        print(
            "============================================================"
        )

        print(
            "              SYSTEM RUNNING"
        )

        print(
            "------------------------------------------------------------"
        )

        print(
            "🎙️ Microphone: running in background"
        )

        print(
            "📷 Camera: running in background"
        )

        print(
            "🧠 Whisper: processing speech chunks"
        )

        print(
            "👁️ MediaPipe: monitoring attention"
        )

        print(
            "------------------------------------------------------------"
        )

        print(
            "Press Ctrl+C to stop."
        )

        print(
            "============================================================"
        )

        print()

        # -------------------------------------------------------------------
        # Main thread does NOT perform microphone or camera processing.
        #
        # It simply keeps the application alive.
        #
        # SpeechThread and AttentionThread continue working independently.
        # -------------------------------------------------------------------

        while True:

            time.sleep(0.5)

            # ---------------------------------------------------------------
            # Optional safety check.
            #
            # If one thread unexpectedly stops while the other is still
            # running, we report it.
            # ---------------------------------------------------------------

            if not speech_thread.is_alive():

                logger.warning(
                    "Speech thread is no longer running."
                )

            if not attention_thread.is_alive():

                logger.warning(
                    "Attention thread is no longer running."
                )

    except KeyboardInterrupt:

        print()
        print(
            "Ctrl+C received."
        )

        print(
            "Stopping system..."
        )

    finally:

        # -------------------------------------------------------------------
        # STOP BOTH THREADS
        # -------------------------------------------------------------------

        print()
        print(
            "Requesting microphone shutdown..."
        )

        speech_thread.stop()

        print(
            "Requesting camera shutdown..."
        )

        attention_thread.stop()

        # -------------------------------------------------------------------
        # WAIT FOR BOTH THREADS
        # -------------------------------------------------------------------

        print(
            "Waiting for microphone thread..."
        )

        speech_thread.join(
            timeout=10.0
        )

        print(
            "Waiting for camera thread..."
        )

        attention_thread.join(
            timeout=10.0
        )

        # -------------------------------------------------------------------
        # CHECK THREAD STATUS
        # -------------------------------------------------------------------

        if speech_thread.is_alive():

            logger.warning(
                "Speech thread did not exit within timeout."
            )

        else:

            logger.info(
                "Speech thread stopped successfully."
            )

        if attention_thread.is_alive():

            logger.warning(
                "Attention thread did not exit within timeout."
            )

        else:

            logger.info(
                "Attention thread stopped successfully."
            )

        # -------------------------------------------------------------------
        # Final message
        # -------------------------------------------------------------------

        elapsed_time = (
            time.monotonic() - start_time
            if "start_time" in locals()
            else 0.0
        )

        print()
        print(
            "=" * 60
        )

        print(
            "              SYSTEM STOPPED"
        )

        print(
            "=" * 60
        )

        print(
            f"Total runtime: {elapsed_time:.1f} seconds"
        )

        print(
            "🎙️ Microphone thread stopped."
        )

        print(
            "📷 Camera thread stopped."
        )

        print(
            "Integrated test finished."
        )

        print()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()