"""Frontend connected to the camera and microphone backends."""

from __future__ import annotations

import queue
import sys
import tkinter as tk
from tkinter import ttk
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from attention import AttentionThread
from speech import SpeechThread

PASSAGE = (
    "The little boy walked slowly through the forest. "
    "He could hear birds singing in the trees. "
    "The sunlight came through the leaves as he followed the path."
)

MODEL_PATH = str(
    Path(__file__).resolve().parent.parent / "face_landmarker.task"
)

class DyslexiaAssistantApp:
    """Tkinter frontend for the reading and attention session."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root

        self.root.title("Dyslexia Assistant")
        self.root.geometry("900x650")
        self.root.resizable(False, False)

        # ---------------------------------------------------------
        # Thread communication
        # ---------------------------------------------------------
        # Background camera/microphone threads put events here.
        # Tkinter reads the queue from its own UI thread.
        self.event_queue: queue.Queue[tuple[str, object]] = queue.Queue()

        self.attention_thread: AttentionThread | None = None
        self.speech_thread: SpeechThread | None = None

        self.session_running = False
        self.distraction_count = 0

        # ---------------------------------------------------------
        # UI state
        # ---------------------------------------------------------

        self.attention_status = tk.StringVar(
            value="Not started"
        )

        self.distraction_text = tk.StringVar(
            value="0"
        )

        self.session_status = tk.StringVar(
            value="Ready"
        )

        self._build_ui()

        # Check for camera/microphone events regularly.
        self.root.after(100, self._process_events)

        # Make sure closing the window stops the threads.
        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_application,
        )

    def _build_ui(self) -> None:
        """Build the frontend."""

        main = ttk.Frame(self.root, padding=20)
        main.pack(fill="both", expand=True)

        # ---------------------------------------------------------
        # Title
        # ---------------------------------------------------------

        ttk.Label(
            main,
            text="Dyslexia Assistant",
            font=("Segoe UI", 22, "bold"),
        ).pack()

        ttk.Label(
            main,
            text="Reading and attention monitoring session",
            font=("Segoe UI", 10),
        ).pack(pady=(2, 10))

        # ---------------------------------------------------------
        # Session status
        # ---------------------------------------------------------

        ttk.Label(
            main,
            textvariable=self.session_status,
            font=("Segoe UI", 10, "bold"),
        ).pack(pady=(0, 8))

        # ---------------------------------------------------------
        # Passage
        # ---------------------------------------------------------

        ttk.Label(
            main,
            text="📖 Read this passage",
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")

        passage_box = tk.Text(
            main,
            height=4,
            wrap="word",
            font=("Segoe UI", 13),
            padx=10,
            pady=8,
        )

        passage_box.pack(
            fill="x",
            pady=(5, 12),
        )

        passage_box.insert(
            "1.0",
            PASSAGE,
        )

        passage_box.config(
            state="disabled"
        )

        # ---------------------------------------------------------
        # Child transcript
        # ---------------------------------------------------------

        ttk.Label(
            main,
            text="🎙️ Child's reading",
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")

        self.transcript_box = tk.Text(
            main,
            height=4,
            wrap="word",
            font=("Segoe UI", 13),
            padx=10,
            pady=8,
        )

        self.transcript_box.pack(
            fill="x",
            pady=(5, 12),
        )

        self._set_transcript(
            "Waiting for the child to start reading..."
        )

        # ---------------------------------------------------------
        # Attention status
        # ---------------------------------------------------------

        status_frame = ttk.Frame(main)
        status_frame.pack(
            fill="x",
            pady=(2, 12),
        )

        ttk.Label(
            status_frame,
            text="📷 Attention:",
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")

        ttk.Label(
            status_frame,
            textvariable=self.attention_status,
            font=("Segoe UI", 11),
        ).pack(
            side="left",
            padx=(6, 30),
        )

        ttk.Label(
            status_frame,
            text="Distractions:",
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")

        ttk.Label(
            status_frame,
            textvariable=self.distraction_text,
            font=("Segoe UI", 11),
        ).pack(
            side="left",
            padx=6,
        )

        # ---------------------------------------------------------
        # Buttons
        # ---------------------------------------------------------

        button_frame = ttk.Frame(main)
        button_frame.pack(fill="x")

        self.start_button = ttk.Button(
            button_frame,
            text="Start Session",
            command=self.start_session,
        )

        self.start_button.pack(side="left")

        self.end_button = ttk.Button(
            button_frame,
            text="End Session",
            command=self.end_session,
            state="disabled",
        )

        self.end_button.pack(side="right")

    # =============================================================
    # Session control
    # =============================================================

    def start_session(self) -> None:
        """Start camera and microphone monitoring."""

        if self.session_running:
            return

        self.session_running = True
        self.distraction_count = 0

        self.distraction_text.set("0")
        self.attention_status.set(
            "Starting camera..."
        )

        self.session_status.set(
            "Starting session..."
        )

        self._set_transcript(
            "Starting microphone..."
        )

        self.start_button.config(
            state="disabled"
        )

        self.end_button.config(
            state="normal"
        )

        # ---------------------------------------------------------
        # Create attention thread
        # ---------------------------------------------------------

        self.attention_thread = AttentionThread(
            on_distraction=self._on_distraction,
            on_attention=self._on_attention,
            model_path=MODEL_PATH,
        )

        # ---------------------------------------------------------
        # Create speech thread
        # ---------------------------------------------------------

        self.speech_thread = SpeechThread(
            on_transcript=self._on_transcript,
            chunk_seconds=2.0,
        )

        # ---------------------------------------------------------
        # Start BOTH threads
        # ---------------------------------------------------------

        self.attention_thread.start()
        self.speech_thread.start()

        self.session_status.set(
            "Session running"
        )

    # =============================================================
    # Backend callbacks
    # =============================================================

    def _on_transcript(
        self,
        text: str,
        timestamp_seconds: float,
    ) -> None:
        """Receive a transcript from SpeechThread."""

        self.event_queue.put(
            (
                "transcript",
                (text, timestamp_seconds),
            )
        )

    def _on_distraction(
        self,
        timestamp_seconds: float,
    ) -> None:
        """Receive a distraction event from AttentionThread."""

        self.event_queue.put(
            (
                "distraction",
                timestamp_seconds,
            )
        )

    def _on_attention(
        self,
        status: str,
        yaw_degrees: float,
    ) -> None:
        """Receive live attention information from the camera."""

        self.event_queue.put(
            (
                "attention",
                (status, yaw_degrees),
            )
        )
    # =============================================================
    # UI event processing
    # =============================================================

    def _process_events(self) -> None:
        """Process events from the camera and microphone threads."""

        try:
            while True:
                event_type, data = self.event_queue.get_nowait()

                if event_type == "transcript":
                    text, timestamp = data
                    self._display_transcript(
                        str(text),
                        float(timestamp),
                    )

                elif event_type == "distraction":
                    self._display_distraction(
                        float(data)
                    )

                elif event_type == "attention":
                    status, yaw_degrees = data

                    self.attention_status.set(
                        f"{status} ({yaw_degrees:.1f}°)"
                    )

        except queue.Empty:
            pass

        # Keep checking while the application is open.
        self.root.after(
            100,
            self._process_events,
        )

    def _display_transcript(
        self,
        text: str,
        timestamp_seconds: float,
    ) -> None:
        """Display newly transcribed speech."""

        self.transcript_box.config(
            state="normal"
        )

        current_text = self.transcript_box.get(
            "1.0",
            "end-1c",
        )

        if (
            not current_text.strip()
            or current_text.startswith(
                "Starting microphone"
            )
            or current_text.startswith(
                "Waiting for the child"
            )
        ):
            new_text = text
        else:
            new_text = (
                current_text.rstrip()
                + " "
                + text
            )

        self.transcript_box.delete(
            "1.0",
            "end",
        )

        self.transcript_box.insert(
            "1.0",
            new_text,
        )

        self.transcript_box.config(
            state="disabled"
        )

        self.session_status.set(
            f"Listening • latest speech at "
            f"{timestamp_seconds:.1f}s"
        )

    def _display_distraction(
        self,
        timestamp_seconds: float,
    ) -> None:
        """Update the attention status after a distraction event."""

        self.distraction_count += 1

        self.distraction_text.set(
            str(self.distraction_count)
        )

        self.attention_status.set(
            "Looking away"
        )

        self.session_status.set(
            f"Distraction detected at "
            f"{timestamp_seconds:.1f}s"
        )

    # =============================================================
    # Stopping
    # =============================================================

    def end_session(self) -> None:
        """Stop both monitoring threads."""

        if not self.session_running:
            return

        self.session_status.set(
            "Stopping session..."
        )

        self._stop_threads()

        self.session_running = False

        self.attention_status.set(
            "Session ended"
        )

        self.session_status.set(
            "Session ended"
        )

        self.start_button.config(
            state="normal"
        )

        self.end_button.config(
            state="disabled"
        )

    def _stop_threads(self) -> None:
        """Stop camera and microphone threads safely."""

        if self.attention_thread is not None:
            self.attention_thread.stop()

        if self.speech_thread is not None:
            self.speech_thread.stop()

        if (
            self.attention_thread is not None
            and self.attention_thread.is_alive()
        ):
            self.attention_thread.join(
                timeout=5.0
            )

        if (
            self.speech_thread is not None
            and self.speech_thread.is_alive()
        ):
            self.speech_thread.join(
                timeout=5.0
            )

        self.attention_thread = None
        self.speech_thread = None

    def close_application(self) -> None:
        """Stop monitoring before closing the application."""

        self._stop_threads()
        self.root.destroy()

    # =============================================================
    # Helpers
    # =============================================================

    def _set_transcript(
        self,
        text: str,
    ) -> None:
        """Replace transcript box contents."""

        self.transcript_box.config(
            state="normal"
        )

        self.transcript_box.delete(
            "1.0",
            "end",
        )

        self.transcript_box.insert(
            "1.0",
            text,
        )

        self.transcript_box.config(
            state="disabled"
        )

def main() -> None:
    """Launch the frontend."""

    root = tk.Tk()

    DyslexiaAssistantApp(root)

    root.mainloop()

if __name__ == "__main__":
    main()
