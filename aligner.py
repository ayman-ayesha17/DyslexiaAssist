"""Expected reading text vs Whisper transcript alignment."""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass
class AlignmentResult:
    """Represents the comparison between expected and spoken words."""

    expected: str
    actual: str
    status: str

    def to_dict(self) -> dict:
        """Convert alignment result to a dictionary."""

        return {
            "expected": self.expected,
            "actual": self.actual,
            "status": self.status,
        }


def normalize_text(text: str) -> list[str]:
    """Normalize text into lowercase words."""

    return text.lower().strip().split()


def align_text(
    expected_text: str,
    actual_text: str,
) -> list[AlignmentResult]:
    """
    Compare expected reading text with the Whisper transcript.

    Returns:
        Alignment results labelled as:
        - correct
        - substitution
        - omission
        - insertion
    """

    expected_words = normalize_text(expected_text)
    actual_words = normalize_text(actual_text)

    matcher = SequenceMatcher(
        None,
        expected_words,
        actual_words,
    )

    results: list[AlignmentResult] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():

        if tag == "equal":

            for expected_word, actual_word in zip(
                expected_words[i1:i2],
                actual_words[j1:j2],
            ):
                results.append(
                    AlignmentResult(
                        expected=expected_word,
                        actual=actual_word,
                        status="correct",
                    )
                )

        elif tag == "replace":

            expected_chunk = expected_words[i1:i2]
            actual_chunk = actual_words[j1:j2]

            common_length = min(
                len(expected_chunk),
                len(actual_chunk),
            )

            for index in range(common_length):
                results.append(
                    AlignmentResult(
                        expected=expected_chunk[index],
                        actual=actual_chunk[index],
                        status="substitution",
                    )
                )

            for word in expected_chunk[common_length:]:
                results.append(
                    AlignmentResult(
                        expected=word,
                        actual="",
                        status="omission",
                    )
                )

            for word in actual_chunk[common_length:]:
                results.append(
                    AlignmentResult(
                        expected="",
                        actual=word,
                        status="insertion",
                    )
                )

        elif tag == "delete":

            for word in expected_words[i1:i2]:
                results.append(
                    AlignmentResult(
                        expected=word,
                        actual="",
                        status="omission",
                    )
                )

        elif tag == "insert":

            for word in actual_words[j1:j2]:
                results.append(
                    AlignmentResult(
                        expected="",
                        actual=word,
                        status="insertion",
                    )
                )

    return results