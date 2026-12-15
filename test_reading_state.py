from pathlib import Path
import time

from reading_session import ReadingSession


def print_state(session, title):
    state = session.get_state()

    print()
    print("=" * 60)
    print(title)
    print("=" * 60)

    print()
    print("Current word index:")
    print(state["current_word_index"])

    print()
    print("Current word:")
    print(state["current_word"])

    print()
    print("Completed word indexes:")
    print(state["completed_word_indices"])

    print()
    print("Progress:")
    print(state["progress"])

    print()
    print("Latest reading status:")
    print(state["latest_reading_status"])

    print()
    print("Latest transcript:")
    print(state["latest_transcript"])

    print()
    print("Latest attempt:")
    print(state["latest_attempt"])

    print()
    print("Time remaining:")
    print(
        round(
            state["current_word_remaining_seconds"],
            2,
        )
    )

    print()
    print("Struggle count:")
    print(state["struggle_count"])

    print()


def main() -> None:

    passage_path = (
        Path("passages")
        / "sample.txt"
    )

    session = ReadingSession(
        passage_path=passage_path,
        enable_attention=False,
        enable_speech=False,
    )

    # ---------------------------------------------------------
    # TEST 1: Initial state
    # ---------------------------------------------------------

    print_state(
        session,
        "TEST 1 - INITIAL STATE",
    )

    # ---------------------------------------------------------
    # Start the session
    #
    # Speech and attention are disabled, so this test
    # only checks ReadingSession state.
    # ---------------------------------------------------------

    print()
    print("Starting session...")
    print()

    session.start()

    try:

        # -----------------------------------------------------
        # TEST 2: First word after session starts
        # -----------------------------------------------------

        print_state(
            session,
            "TEST 2 - SESSION STARTED",
        )

        # -----------------------------------------------------
        # TEST 3: Simulate incorrect pronunciation
        # -----------------------------------------------------

        current_word = session.get_state()[
            "current_word"
        ]

        print(
            f"Simulating incorrect attempt for: "
            f"{current_word}"
        )

        session._handle_transcript(
            "wrongword",
            time.time(),
        )

        print_state(
            session,
            "TEST 3 - AFTER WRONG ATTEMPT",
        )

        # -----------------------------------------------------
        # TEST 4: Simulate correct pronunciation
        # -----------------------------------------------------

        current_word = session.get_state()[
            "current_word"
        ]

        print(
            f"Simulating correct pronunciation of: "
            f"{current_word}"
        )

        session._handle_transcript(
            current_word,
            time.time(),
        )

        print_state(
            session,
            "TEST 4 - AFTER CORRECT WORD",
        )

        # -----------------------------------------------------
        # TEST 5: Check next word
        # -----------------------------------------------------

        state = session.get_state()

        print(
            "Next word should now be:"
        )

        print(
            state["current_word"]
        )

        # -----------------------------------------------------
        # TEST 6: Force timeout for current word
        #
        # We do NOT actually wait 13 seconds.
        # We move the timer backwards so the backend
        # believes 13 seconds have passed.
        # -----------------------------------------------------

        with session._state_lock:

            if session.current_word_started_at is not None:

                session.current_word_started_at = (
                    time.time()
                    - 14.0
                )

        print()
        print(
            "Simulating 13-second timeout..."
        )

        session._check_current_word_timeout()

        print_state(
            session,
            "TEST 5 - AFTER TIMEOUT",
        )

        # -----------------------------------------------------
        # TEST 7: Final verification
        # -----------------------------------------------------

        final_state = session.get_state()

        print("=" * 60)
        print("FINAL VERIFICATION")
        print("=" * 60)
        print()

        print(
            "Current word index:",
            final_state[
                "current_word_index"
            ],
        )

        print(
            "Completed words:",
            final_state[
                "completed_word_indices"
            ],
        )

        print(
            "Struggle count:",
            final_state[
                "struggle_count"
            ],
        )

        print(
            "Latest status:",
            final_state[
                "latest_reading_status"
            ],
        )

        print()

        if (
            final_state[
                "struggle_count"
            ]
            >= 1
        ):

            print(
                "SUCCESS: Timeout created a struggle."
            )

        else:

            print(
                "WARNING: Timeout did not create a struggle."
            )

        print()

    finally:

        session.stop()

    print("=" * 60)
    print("             BACKEND TEST COMPLETE")
    print("=" * 60)
    print()


if __name__ == "__main__":
    main()