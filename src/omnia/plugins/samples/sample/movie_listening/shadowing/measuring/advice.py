"""The one thing to do better at a line (:class:`Advice`, pure).

One sentence, out of what was measured: the part that is furthest behind, and in it the first word,
stop or sound that is. Written in English, as everything on the card is.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Optional

from omnia.core.language.spelling import WordMatch
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.line import (
    SpokenLine,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.pace import Pace
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.sounds import (
    Sounds,
)

COMPLETENESS, SOUNDS, PACE = "completeness", "sounds", "pace"


@dataclass(frozen=True)
class Advice:
    """What to do.

    Attributes:
        text: The sentence.
        part: The part it is about; ``""``: nothing is behind.
    """

    text: str
    part: str = ""

    #: From here a part has nothing to improve: a model mishears a sound now and then, and no two
    #: people take the same time over a line.
    FINE: ClassVar[float] = 0.93

    @classmethod
    def on(
        cls,
        line: SpokenLine,
        match: WordMatch,
        pace: Optional[Pace],
        sounds: Optional[Sounds],
    ) -> Advice:
        """The advice on a take."""
        parts = [(match.got / match.of if match.of else 0.0, COMPLETENESS)]
        if sounds is not None and sounds.share < cls.FINE:
            parts.append((sounds.share, SOUNDS))
        if pace is not None and pace.share < cls.FINE:
            parts.append((pace.share, PACE))
        share, part = min(parts, key=lambda one: one[0])
        if part == COMPLETENESS and share < 1:
            return cls(cls._missed(line, match), part)
        if part == SOUNDS and sounds is not None:
            slip = sounds.slips[0]
            word = line.bare(slip.word)
            if not slip.heard:
                return cls(f"“{word}”: /{slip.expected}/ was not heard.", part)
            return cls(
                f"“{word}”: /{slip.expected}/ sounded like /{slip.heard}/.", part
            )
        if part == PACE and pace is not None:
            return cls(cls._paced(line, pace), part)
        return cls("Nothing to fix. Say it once more without reading.")

    @staticmethod
    def _missed(line: SpokenLine, match: WordMatch) -> str:
        missed = [i for i, ok in enumerate(match.ok) if ok is False]
        if len(missed) > max(2, len(line.words) // 2):
            return "Most of the line was not heard. Play it again, slower, then say all of it."
        if len(missed) > 1 and missed[-1] - missed[0] == len(missed) - 1:
            words = " ".join(line.words[missed[0] : missed[-1] + 1]).rstrip(".,;:?!…")
            return f"“{words}” was not heard. Say every word, even when you speak fast."
        return f"“{line.bare(missed[0])}” was not heard. Say it clearly, even when you speak fast."

    @staticmethod
    def _paced(line: SpokenLine, pace: Pace) -> str:
        if pace.pauses:
            stop = max(pace.pauses, key=lambda pause: pause.seconds)
            words = line.words[max(0, stop.before - 2) : stop.before + 2]
            together = " ".join(words).rstrip(".,;:?!…")
            return (
                f"You stopped {stop.seconds:.1f} s before “{line.bare(stop.before)}”. "
                f"Say “{together}” in one go."
            )
        if pace.ratio > 1:
            return "Slower than the actor. Link the words into each other."
        return "Faster than the actor. Give the strong words their time."
