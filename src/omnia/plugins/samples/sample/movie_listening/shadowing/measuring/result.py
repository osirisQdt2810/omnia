"""What one take of a line came to, for its page (:class:`TakeResult`, pure).

Overall is the average of the parts that were measured, and never more than Completeness: a line
half said is not said well, however good that half was. A part that could not be measured is not
there, and counts neither way.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import Any, Optional

from omnia.core.intelligence.providers.stt.provider import TimedWord
from omnia.core.intelligence.speech.pronunciation.phonemes import SoundCheck
from omnia.core.language.spelling import WordMatch
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.advice import (
    Advice,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.line import (
    SpokenLine,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.pace import (
    Pace,
    Said,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.sounds import (
    Sounds,
)


@dataclass(frozen=True)
class TakeResult:
    """A take.

    Attributes:
        line: What was to be said.
        heard: The words the speech model heard, with their times where it gives them.
        check: The sounds a sounds model heard; None: none was asked, or not yet.
        pace_counts: How much Pace counts in the overall number, beside 1 for each other part.
    """

    line: SpokenLine
    heard: tuple[TimedWord, ...]
    check: Optional[SoundCheck] = None
    pace_counts: float = 1.0

    @cached_property
    def match(self) -> WordMatch:
        """Which words of the line were heard."""
        return WordMatch.compare(self.line.words, [word.text for word in self.heard])

    @cached_property
    def said(self) -> Sequence[Said]:
        """When each word of the line was said, where the model tells."""
        times: list[Said] = []
        for places in self.match.given:
            first = self.heard[places[0]].start if places else None
            last = self.heard[places[1]].end if places else None
            times.append(
                (first, last) if first is not None and last is not None else None
            )
        return times

    @cached_property
    def pace(self) -> Optional[Pace]:
        """How fast, or None when it cannot be told."""
        return Pace.of(self.line, self.said)

    @cached_property
    def sounds(self) -> Optional[Sounds]:
        """How it sounded, or None when no model heard sounds."""
        if self.check is None:
            return None
        return Sounds.of_check(self.line, self.match, self.check)

    @property
    def completeness(self) -> float:
        """The share of the line's words that were heard."""
        return self.match.got / self.match.of if self.match.of else 0.0

    @property
    def overall(self) -> float:
        """0 to 1."""
        parts = [(self.completeness, 1.0)]
        if self.sounds is not None:
            parts.append((self.sounds.share, 1.0))
        if self.pace is not None:
            parts.append((self.pace.share, self.pace_counts))
        mean = sum(share * by for share, by in parts) / sum(by for _share, by in parts)
        return min(self.completeness, mean)

    def payload(self) -> dict[str, Any]:
        """For the page (keys are append-only)."""
        advice = Advice.on(self.line, self.match, self.pace, self.sounds)
        sounds, pace = self.sounds, self.pace
        return {
            "heard": " ".join(word.text.strip() for word in self.heard),
            "ok": list(self.match.ok),
            "overall": round(self.overall, 3),
            "completeness": {
                "share": round(self.completeness, 3),
                "got": self.match.got,
                "of": self.match.of,
            },
            "sounds": sounds
            and {
                "share": round(sounds.share, 3),
                "got": sounds.got,
                "of": sounds.of,
                "slips": [[s.word, s.expected, s.heard] for s in sounds.slips],
            },
            "pace": pace
            and {
                "share": round(pace.share, 3),
                "mine": round(pace.mine, 1),
                "theirs": round(pace.theirs, 1),
                "pauses": [[p.before, p.seconds] for p in pace.pauses],
            },
            "said": [when and [round(at, 2) for at in when] for when in self.said],
            "advice": advice.text,
            "part": advice.part,
        }
