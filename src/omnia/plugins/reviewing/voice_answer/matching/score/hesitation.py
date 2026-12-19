"""How much a spoken answer hesitated (pure).

Three kinds of hesitation are counted in one answer:

* **fillers**: "um", "uh", "er", "hmm" … (:data:`~..tokens.cleaner.FILLERS`);
* **long pauses** between words: over ``long_pause_s`` (:data:`LONG_PAUSE_S`, 1.2 s) between
  one word's end and the next one's start when the engine gives word timings, else each ``…``
  (or ``...``) the speech model wrote between two words (Whisper writes one for a long pause);
* **stretched sounds**: a word with one letter held three times or more ("sooo", "ummm").

One hesitation per key phrase is free. Each one beyond costs ``cost`` (5%), at most ``cap``
(15%): ``min(cap, max(0, hesitations − key phrases) × cost)``; "um… evoke" (a filler and a
pause, one phrase) pays 5%. Every knob may differ per note type and card.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from itertools import pairwise

from omnia.core.intelligence.providers.stt.provider import TimedWord
from omnia.plugins.reviewing.voice_answer.matching.tokens import DisfluencyCleaner
from omnia.plugins.reviewing.voice_answer.matching.tokens.cleaner import FILLERS

#: A pause between two words longer than this (seconds) is a hesitation.
LONG_PAUSE_S = 1.2
COST = 0.05
CAP = 0.15

#: An ellipsis with a word after it (one at the end is where the answer stopped).
_PAUSE = re.compile(r"(?:\.{3}|…)(?=\s*[^\W_])")
_STRETCHED = re.compile(r"([^\W\d_])\1\1")


class HesitationFactor:
    """The hesitation penalty.

    Args:
        cost: What each hesitation beyond the allowance costs, 0..1.
        cap: The most hesitation can cost, 0..1.
        long_pause_s: A pause between two timed words longer than this is a hesitation.
    """

    def __init__(
        self, cost: float = COST, cap: float = CAP, long_pause_s: float = LONG_PAUSE_S
    ) -> None:
        self._cost = max(0.0, cost)
        self._cap = max(0.0, min(1.0, cap))
        self._long_pause_s = max(0.0, long_pause_s)

    def count(
        self, transcript: str, words: Sequence[TimedWord] = (), language: str = ""
    ) -> int:
        """The hesitations in ``transcript`` (pauses from ``words``' timings when given)."""
        said = DisfluencyCleaner(language).words(transcript)
        fillers = sum(1 for word in said if word in FILLERS)
        stretched = sum(
            1 for word in said if word not in FILLERS and _STRETCHED.search(word)
        )
        return fillers + stretched + self._pauses(transcript, words)

    def _pauses(self, transcript: str, words: Sequence[TimedWord]) -> int:
        timed = [w for w in words if w.start is not None and w.end is not None]
        if len(timed) >= 2 and len(timed) == len(words):
            return sum(
                1
                for before, after in pairwise(timed)
                if (after.start or 0.0) - (before.end or 0.0) > self._long_pause_s
            )
        return len(_PAUSE.findall(transcript))

    def penalty(self, hesitations: int, phrases: int) -> float:
        """What ``hesitations`` cost on an answer with ``phrases`` key phrases (0..cap)."""
        extra = max(0, hesitations - max(phrases, 1))
        return min(self._cap, extra * self._cost)
