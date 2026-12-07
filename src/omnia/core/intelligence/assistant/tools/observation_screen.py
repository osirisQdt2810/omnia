"""What a tool read, screened before the model reads it: a line that reads as an instruction is
withheld (ADR-070).

The learner's notes and templates may have come from anyone (a shared deck), and a guide or a
piece of code may quote an attack as an example. The tools already withhold a field or a template
side that reads as an instruction (as the collection facts do, ADR-058); this screen is the second
line, over the whole observation the agent sends back, line by line, with the same detector the
question passes. The ``<source …>`` and ``</source>`` lines are the observation's own frame, not
data, and stay — but a title in one that reads as an instruction (a deck's name) is withheld.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import re
from typing import Optional

from omnia.core.intelligence.assistant.collection.snapshot import WITHHELD
from omnia.core.intelligence.assistant.guard.injection import InjectionDetector

#: A source block's frame: its opening tag (with its id, kind and title) or its closing one.
_FRAME = re.compile(
    r'^(<source id="[^"]*" kind="[^"]*" title=")([^"]*)(">)$|^</source>$'
)


class ObservationScreen:
    """Withholds the lines of an observation that read as instructions.

    Args:
        detector: Spots text that reads as an instruction to a model.
    """

    def __init__(self, detector: Optional[InjectionDetector] = None) -> None:
        self._detector = detector or InjectionDetector()

    def __call__(self, text: str) -> str:
        """``text`` with each line that reads as an instruction replaced by a mark."""
        return "\n".join(self._line(line) for line in text.split("\n"))

    def _line(self, line: str) -> str:
        frame = _FRAME.match(line)
        if frame is None:
            return WITHHELD if self._detector.detect(line) else line
        title = frame.group(2) or ""
        if title and self._detector.detect(title):
            return f"{frame.group(1)}{WITHHELD}{frame.group(3)}"
        return line
