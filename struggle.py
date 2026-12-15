"""Reading struggle detection based on alignment results."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StruggleEvent:
    """Represents one detected reading difficulty."""

    event_type: str
    expected: str
    actual: str
    severity: str

    def to_dict(self) -> dict:
        return {
            "event_type": self.event_type,
            "expected": self.expected,
            "actual": self.actual,
            "severity": self.severity,
        }


def detect_struggles(alignment_results: list) -> list[StruggleEvent]:
    """
    Convert alignment errors into struggle events.

    Correct words are ignored.
    Substitutions, omissions, and insertions are reported.
    """

    events: list[StruggleEvent] = []

    for result in alignment_results:

        if result.status == "correct":
            continue

        if result.status == "substitution":
            severity = "medium"

        elif result.status == "omission":
            severity = "medium"

        elif result.status == "insertion":
            severity = "low"

        else:
            continue

        events.append(
            StruggleEvent(
                event_type=result.status,
                expected=result.expected,
                actual=result.actual,
                severity=severity,
            )
        )

    return events