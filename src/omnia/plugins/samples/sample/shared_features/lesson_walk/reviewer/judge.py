"""What one idea's answer comes to, however it was given: :class:`IdeaJudge`.

An answer with a key is right or wrong; one said again word for word is right by its share of
the words; a free one is right in so many of the things it is checked for, which a teacher's note
ticks, or the learner does. Whichever it is, Answer Grading's bands for the card grade it (the
core seam :class:`~omnia.core.reviewer.ease_pipeline.AnswerMarks`), so nothing is set twice; what
Voice Answer heard of an answer with a key keeps the grade Voice Answer gave it.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline import EASE_MIN, AnswerMarks, MeasuredEase
from omnia.core.reviewer.side import SpokenStep
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    Idea,
    IdeaMark,
    LessonMark,
    LessonWalk,
    TeacherNote,
    WordsSaid,
)

#: The longest answer a page may hand in, and the longest an idea can have taken.
MAX_ANSWER = 4000
MAX_ELAPSED_MS = 3_600_000
#: From this grade on (Good), an answer that is right by its share counts as right.
_RIGHT_FROM = 3
#: The most an answer its card counted against comes to (Hard), whatever is ticked.
_SHORT_AT_MOST = 2
#: The share that counts as right where nothing grades it.
_RIGHT_SHARE = 0.9


class IdeaJudge:
    """Judges and grades the answers of a lesson's ideas."""

    @classmethod
    def of_card(cls, card: Any, walk: LessonWalk) -> LessonMark:
        """What ``walk`` grades ``card`` at, by that card's own bands."""
        return LessonMark(walk, lambda share: cls._share(card, share))

    def by_hand(
        self, card: Any, idea: Idea, index: int, data: Mapping[str, Any]
    ) -> IdeaMark:
        """What an answer the page hands in comes to (its ``answer`` message). The page says
        whether a typed one is right (it shows it); a pick is compared here."""
        text = str(data.get("text") or "")[:MAX_ANSWER].strip()
        if idea.checks and data.get("aloud") is True and not text:
            # Said, and nobody heard it: the learner says how it went.
            return IdeaMark(index, False, checked=True, own=True)
        if idea.free:
            return self._free(card, index, text, spoken=False, checks=idea.checks)
        if idea.by_words:
            mark = self._words(card, idea, index, text, spoken=False)
            return self.in_words(card, idea, mark, data) or mark
        marks = AnswerMarks.lookup()
        graded = None
        if idea.kind:
            took = min(whole(data.get("elapsed_ms")) or 0, MAX_ELAPSED_MS)
            return self._keyed(card, index, text, data.get("right") is True, took)
        if idea.options:
            option = whole(data.get("option"))
            if option is not None and option >= len(idea.options):
                option = None
            right = idea.is_answer(option)
            if marks is not None:
                took = min(whole(data.get("elapsed_ms")) or 0, MAX_ELAPSED_MS)
                graded = marks.choice(card, right, took)
            picked = idea.options[option] if option is not None else ""
            return IdeaMark(index, right, picked, option, graded)
        right = data.get("right") is True
        if marks is not None:
            graded = marks.typed(card, idea.answers, text, loose=idea.loose)
        if not right and not idea.loose:
            # A word is right or wrong, however many of its letters are there.
            graded = _at_most(graded, EASE_MIN)
        return IdeaMark(index, right, text, None, graded)

    def aloud(
        self, card: Any, idea: Idea, index: int, spoken: SpokenStep, took_ms: int
    ) -> IdeaMark:
        """What an answer heard comes to; ``took_ms``: from the idea being asked."""
        heard = spoken.heard[:MAX_ANSWER].strip()
        if idea.declined(heard):
            heard = ""  # no answer, at once: nobody reads it
        if idea.free:
            return self._free(card, index, heard, spoken=True, checks=idea.checks)
        if idea.by_words:
            return self._words(card, idea, index, heard, spoken=True)
        if idea.kind:
            text, right = idea.said(heard)
            return self._keyed(card, index, text, right, took_ms, spoken=True)
        right, graded = bool(spoken.right), spoken.graded
        if idea.options:
            right = idea.is_answer(spoken.picked)
            marks = AnswerMarks.lookup()
            graded = marks.choice(card, right, took_ms) if marks is not None else None
        return IdeaMark(index, right, heard, spoken.picked, graded, spoken=True)

    def ticked(
        self, card: Any, mark: IdeaMark, ticks: Sequence[bool], *, own: bool
    ) -> IdeaMark:
        """``mark`` with these ``ticks``, and the grade they give; ``own``: the learner's."""
        met = tuple(ticks)
        graded = self._share(card, sum(met) / len(met)) if met else None
        if mark.short:
            graded = _at_most(graded, _SHORT_AT_MOST)
        right = (
            int(graded) >= _RIGHT_FROM
            if graded is not None
            else all(met) and not mark.short
        )
        return replace(
            mark, right=right and bool(met), ticks=met, graded=graded, own=own
        )

    def noted(
        self, card: Any, idea: Idea, mark: IdeaMark, said: Mapping[str, Any]
    ) -> IdeaMark:
        """``mark`` once its teacher's note is there. Ticks the learner set meanwhile stay; no
        note, or one that ticks other checks, leaves them to the learner."""
        noted = replace(mark, pending=False, note=TeacherNote.of(said))
        ticks = ticks_of(said.get("ticks"), idea)
        if mark.own:
            return noted
        if ticks is None:
            return replace(noted, own=True)
        return self.ticked(card, noted, self._counted(noted, ticks), own=False)

    def counted(self, card: Any, mark: IdeaMark, data: Mapping[str, Any]) -> IdeaMark:
        """``mark`` with what its card counted in the answer by itself: ``short``, Hard at most
        whoever ticks it, and ``unmet``, the checks it does not do whatever a teacher says.
        """
        found = data.get("unmet")
        unmet = tuple(
            at
            for at in map(whole, found if isinstance(found, list) else ())
            if at is not None
        )
        mark = replace(mark, short=data.get("short") is True, unmet=unmet)
        if not mark.checked or not mark.ticks:
            return mark
        ticks = mark.ticks if mark.own else self._counted(mark, mark.ticks)
        return self.ticked(card, mark, ticks, own=mark.own)

    def in_words(
        self, card: Any, idea: Idea, mark: IdeaMark, data: Mapping[str, Any]
    ) -> Optional[IdeaMark]:
        """``mark`` by the words its card counted right in it (``got``, of those it asked): only
        the card knows which it showed, and which were written with a hint. None: it counted
        none."""
        got = whole(data.get("got"))
        if got is None or not idea.by_words:
            return None
        return self._by_share(card, mark, min(got, idea.words), idea.words)

    @staticmethod
    def _counted(mark: IdeaMark, ticks: Sequence[bool]) -> tuple[bool, ...]:
        """``ticks`` without those the card itself counted as not done."""
        return tuple(met and at not in mark.unmet for at, met in enumerate(ticks))

    @staticmethod
    def _keyed(
        card: Any,
        index: int,
        text: str,
        right: bool,
        took_ms: int,
        spoken: bool = False,
    ) -> IdeaMark:
        """A value, or an order: right or wrong as a pick is, however close it came."""
        marks = AnswerMarks.lookup()
        graded = marks.choice(card, right, took_ms) if marks is not None else None
        return IdeaMark(index, right, text, None, graded, spoken=spoken)

    # --- the three kinds with no key --------------------------------------------------------
    def _free(
        self, card: Any, index: int, text: str, *, spoken: bool, checks: Sequence[str]
    ) -> IdeaMark:
        mark = IdeaMark(index, False, text, spoken=spoken, checked=True, own=bool(text))
        if text:
            return mark
        return self.ticked(card, mark, [False] * len(checks), own=False)

    def _words(
        self, card: Any, idea: Idea, index: int, text: str, *, spoken: bool
    ) -> IdeaMark:
        said = WordsSaid.compare(idea.answer, text)
        mark = IdeaMark(index, False, text, spoken=spoken)
        return self._by_share(card, mark, said.got, max(1, said.of))

    @classmethod
    def _by_share(cls, card: Any, mark: IdeaMark, got: int, of: int) -> IdeaMark:
        """``mark`` graded by ``got`` of ``of`` words."""
        graded = cls._share(card, got / of)
        right = (
            int(graded) >= _RIGHT_FROM
            if graded is not None
            else got / of >= _RIGHT_SHARE
        )
        return replace(mark, right=right, graded=graded, words=(got, of))

    @staticmethod
    def _share(card: Any, share: float) -> Optional[MeasuredEase]:
        marks = AnswerMarks.lookup()
        return marks.share(card, share) if marks is not None else None


def _at_most(graded: Optional[MeasuredEase], ease: int) -> Optional[MeasuredEase]:
    """``graded``, no higher than ``ease``, its measured share kept."""
    if graded is None or int(graded) <= ease:
        return graded
    return MeasuredEase(ease, graded.score, graded.source, adjusted=graded.adjusted)


def ticks_of(value: Any, idea: Idea) -> Optional[tuple[bool, ...]]:
    """``value`` as one tick for each of ``idea``'s checks; None when it is not that."""
    if not isinstance(value, (list, tuple)) or len(value) != len(idea.checks):
        return None
    if not value or any(not isinstance(each, bool) for each in value):
        return None
    return tuple(value)


def whole(value: Any) -> Optional[int]:
    """``value`` as a whole number from 0, or None."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = int(value)
    except (ValueError, OverflowError):
        return None
    return number if number >= 0 else None
