"""Where each answer is heard in a real recording: :class:`Cues`, read from the Cues field.

One cue per question, ``<n>@mm:ss`` or ``<n>@mm:ss.s``, split by ``||``: ``3@01:42 || 4@01:55.5``.
The field is blank for a part read by TTS, whose Script lines place the answers instead.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from .errors import MarkupError

_CUE = re.compile(r"(\d+)@(\d{1,2}):([0-5]\d(?:\.\d+)?)")


@dataclass(frozen=True)
class Cues:
    """``times``: question number -> seconds from the start of the recording."""

    times: Mapping[int, float]

    @classmethod
    def parse(cls, text: str) -> Cues:
        """Read a Cues field; a blank one has no cues.

        Raises:
            MarkupError: at the first cue (``||`` part) that does not parse or that repeats a
                question.
        """
        times: dict[int, float] = {}
        if not text.strip():
            return cls(times)
        for place, part in enumerate(text.split("||"), start=1):
            cue = _CUE.fullmatch(part.strip())
            if cue is None:
                raise MarkupError(
                    place, "a cue reads <n>@mm:ss or <n>@mm:ss.s, as 3@01:42"
                )
            number = int(cue[1])
            if number in times:
                raise MarkupError(place, f"question {number} has two cues")
            times[number] = int(cue[2]) * 60 + float(cue[3])
        return cls(times)
