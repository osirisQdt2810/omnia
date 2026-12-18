"""A reported part answer, scored: :class:`PartScorer`.

* a pick: right (1) or wrong (0), checked against the choice the reviewer drew, never the page;
* typed: :class:`~..scoring.TypedRatio` of the part;
* said: Voice Answer's spoken score of the part, by its key phrases (lent through its spoken
  practice, found by name); a part it cannot grade (no key phrase, too long to match
  whole) by :class:`~..scoring.WordRecall`; nothing said is skipped;
* skipped: 0; answered to oneself: not scored.

Pure: no ``aqt``/``anki`` imports; the spoken score is handed in.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.samples.sample.interview_speaking.step_through.answer import Part
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    AskedPart,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.flow.report import (
    PartReport,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.scoring import (
    CHOICE,
    SAID,
    SELF,
    TYPED,
    PartScore,
    TypedRatio,
    WordRecall,
)

logger = get_logger("sample_library")

#: Voice Answer's spoken practice, or None while it is off.
SpokenScore = Callable[[], Any]


class PartScorer:
    """Scores one part's reported answer.

    Args:
        spoken: Finds Voice Answer's spoken practice now (None while it is off).
    """

    def __init__(self, spoken: SpokenScore = lambda: None) -> None:
        self._spoken = spoken

    def score(self, part: Part, asked: AskedPart, report: PartReport) -> PartScore:
        """What ``report`` scores as an answer to ``part``, asked as ``asked``."""
        index = part.index
        if report.kind == SELF:
            return PartScore(index, SELF)
        if report.kind == CHOICE:
            return self._picked(index, asked, report.option)
        if not report.text:
            return PartScore.skipped(index)
        if report.kind == TYPED:
            return PartScore(
                index, TYPED, TypedRatio.ratio(part.text, report.text), report.text
            )
        if report.kind == SAID:
            return self._said(part, report)
        return PartScore.skipped(index)

    @staticmethod
    def _picked(index: int, asked: AskedPart, option: int) -> PartScore:
        choice = asked.choice
        if choice is None or not 0 <= option < len(choice.options):
            return PartScore.skipped(index)
        right = option == choice.correct
        return PartScore(index, CHOICE, 1.0 if right else 0.0, choice.options[option])

    def _said(self, part: Part, report: PartReport) -> PartScore:
        scored = self._voice_score(part, report)
        if scored is None:
            ratio = WordRecall.ratio(part.text, report.text)
            return PartScore(part.index, SAID, ratio, report.text)
        phrases = tuple(
            (str(p.get("phrase", "")), bool(p.get("covered")))
            for p in scored.get("phrases", ())
            if isinstance(p, dict)
        )
        return PartScore(
            part.index,
            SAID,
            float(scored.get("score", 0.0)),
            report.text,
            phrases,
            str(scored.get("breakdown", "")),
        )

    def _voice_score(self, part: Part, report: PartReport) -> Optional[dict[str, Any]]:
        """Voice Answer's spoken score of the part, or None (off, nothing to grade by, or it
        failed: another feature's failure costs the voice score, never the part)."""
        practice = self._spoken()
        score = getattr(practice, "score", None)
        if not callable(score):
            return None
        try:
            result = score(report.text, part.text, part.key_phrases, report.latency_s)
        # Broad on purpose: Voice Answer's failure must not cost the part its score.
        except Exception:
            logger.exception("step_through: Voice Answer could not score a part")
            return None
        return result if isinstance(result, dict) else None
