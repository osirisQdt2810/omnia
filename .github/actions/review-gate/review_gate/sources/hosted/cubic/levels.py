"""Cubic's P-levels and confidence as the gate's severities (:class:`CubicLevel`).

Cubic opens each finding with ``P0:`` to ``P3:`` (P0 the most severe) and carries a
confidence (1-10) in ``<!-- metadata:{"confidence":9} -->``. P0 is Critical, P1 Major, P2
Minor and P3 Trivial; a finding Cubic itself rates at most :attr:`CubicLevel.LOW` confident
counts as Minor (it never blocks), and the report says so.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping

from review_gate.findings.severity import Severity


class CubicLevel:
    """Reads a Cubic comment's level and confidence."""

    WORDS: Mapping[str, str] = {
        "p0": "Critical",
        "p1": "Major",
        "p2": "Minor",
        "p3": "Trivial",
    }
    #: The opening ``P2: text`` line of an inline comment or a ``<violation>`` entry.
    LINE = re.compile(r"^\s*(?P<level>P[0-3])\s*:\s*(?P<text>.+)$", re.MULTILINE)
    METADATA = re.compile(r"<!-- metadata:(?P<json>\{.*?\}) -->")
    #: A finding this confident or less never blocks.
    LOW = 4
    #: The confidences Cubic writes.
    RANGE = (1, 10)

    @classmethod
    def read(cls, body: str) -> tuple[str, str] | None:
        """``(level, text)`` of the first ``Px:`` line in ``body``; ``None`` when none."""
        found = cls.LINE.search(body)
        return (found["level"], found["text"].strip()) if found else None

    @classmethod
    def confidence(cls, body: str) -> int | None:
        """The confidence in ``body``'s metadata comment; ``None`` when it has none."""
        found = cls.METADATA.search(body)
        if not found:
            return None
        try:
            value = json.loads(found["json"]).get("confidence")
        except (ValueError, AttributeError):
            return None
        # Only a real 1-10 integer counts (``true`` is an int in Python): anything else is
        # no confidence at all, so it can never downgrade a blocker.
        if isinstance(value, bool) or not isinstance(value, int):
            return None
        return value if cls.RANGE[0] <= value <= cls.RANGE[1] else None

    @classmethod
    def severity(cls, level: str, confidence: int | None = None) -> str:
        """The gate's severity for ``level``, Minor when the confidence is low."""
        severity = Severity.from_label(level, cls.WORDS) or Severity.MINOR
        if severity.blocking and confidence is not None and confidence <= cls.LOW:
            return Severity.MINOR.value
        return severity.value

    @staticmethod
    def title(text: str) -> str:
        """The first sentence of a finding's text, capped (the report's link text)."""
        sentence = re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]
        return sentence[:120]
