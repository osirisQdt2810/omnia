"""One showing of a stepped answer, part by part: :class:`StepState`.

The card's question walks its parts in order. Each part is asked (an ``AskedPart``: its form,
its choice or cue), answered on the page and reported, then revealed with its score; the next
part is asked under it. When every part is in, the walk is FINISHED: its final score is ready to
grade, and the next Enter turns the card over. The walk is CLOSED early when the learner turns
the card over first or shows every part at once: a part not reached is then skipped (0), when
the walk measures anything at all.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Optional

from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
    AnswerParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    AskedPart,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.scoring import (
    SELF,
    CardScore,
    PartScore,
)


class StepState:
    """The parts of one showing, how each is asked, and what each scored.

    Args:
        card_id: The card shown.
        reps: Its review count when shown (with the id, the showing).
        parts: The answer's parts.
        asked: How each part is asked, in order.
        measures: Something measures the answers (a form other than saying, or a voice that
            hears); False: every part is the learner's own, nothing is scored.
    """

    def __init__(
        self,
        card_id: int,
        reps: int,
        parts: AnswerParts,
        asked: Sequence[AskedPart],
        *,
        measures: bool = True,
    ) -> None:
        self.card_id = int(card_id)
        self.reps = int(reps)
        self.parts = parts
        self.asked = tuple(asked)
        self.measures = measures
        self._scores: dict[int, PartScore] = {}
        self._closed = False

    @property
    def showing(self) -> tuple[int, int]:
        """``(card id, review count)``: which showing this is."""
        return (self.card_id, self.reps)

    @property
    def finished(self) -> bool:
        """Every part is in (answered, or skipped when the walk was closed)."""
        return self._closed or len(self._scores) >= len(self.parts)

    @property
    def open(self) -> bool:
        """Parts are still to be answered: Enter asks the next one, never turns the card."""
        return not self.finished

    def record(self, score: PartScore) -> bool:
        """Keep ``score`` for its part; False (nothing kept) when the walk is finished, the part
        is not one of the answer's, or it is already in."""
        if self.finished or not 0 <= score.index < len(self.parts):
            return False
        if score.index in self._scores:
            return False
        self._scores[score.index] = score
        return True

    def close(self) -> None:
        """End the walk now: each part not reached is skipped (left out when nothing measures)."""
        for index in range(len(self.parts)):
            if index not in self._scores:
                self._scores[index] = (
                    PartScore.skipped(index)
                    if self.measures
                    else PartScore(index, SELF)
                )
        self._closed = True

    def scores(self) -> list[PartScore]:
        """The parts in so far, in order."""
        return [self._scores[k] for k in sorted(self._scores)]

    def last_scores(self) -> list[Optional[float]]:
        """Every part's score, in order (None: not scored or not reached)."""
        return [
            self._scores[k].score if k in self._scores else None
            for k in range(len(self.parts))
        ]

    def card_score(self) -> CardScore:
        """The card's score from the parts in so far."""
        return CardScore.of(self.scores(), self.parts.weights)

    def parts_payload(self) -> list[dict[str, Any]]:
        """Each part as the page asks it: its text and words, its form, a choice or a cue."""
        drawn = []
        for part, asked in zip(self.parts.parts, self.asked, strict=True):
            item: dict[str, Any] = {
                "text": part.text,
                "words": part.words,
                "form": asked.form,
                "key_phrases": list(part.key_phrases),
            }
            if asked.choice is not None:
                item["options"] = list(asked.choice.options)
            if asked.cue:
                item["cue"] = asked.cue
            drawn.append(item)
        return drawn
