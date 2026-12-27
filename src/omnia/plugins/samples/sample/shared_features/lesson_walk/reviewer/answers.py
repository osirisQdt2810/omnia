"""The answers of a walk as they are given, and what is said of the free ones: :class:`IdeaAnswers`.

Every answer is judged once and kept with its walk. A free one is then ticked: by a teacher's
note, or by the learner. Whoever writes such notes publishes a service, found by name (ADR-019: no
feature imports another), with ``writes(card) -> bool`` and ``ask(card, request, done)``. The
request says the question, the learner's words and the checks (``facts``: facts to
state, ``full``: an answer that states them all); ``done`` gets ``{ticks, good, fix,
better, error}`` (``more``: other things to fix) on the main thread, once. With nobody there, or nobody for this card, the learner
ticks their own answer: the card works the same. A note never holds the lesson up: it may come
once the learner is at another idea, or the card is turned over, until the card is graded.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    IdeaMark,
    LessonWalk,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.judge import (
    IdeaJudge,
    ticks_of,
)

logger = get_logger("sample_library")


class IdeaAnswers:
    """Keeps a walk's answers, and has a free one ticked.

    Args:
        judge: Judges and grades them.
        noted: ``(walk, exercise, mark)``: told when a teacher's note arrived.
    """

    #: What the writer of teacher's notes publishes itself under.
    WRITER = "teacher_note.writer"

    def __init__(
        self,
        judge: IdeaJudge,
        noted: Callable[[LessonWalk, str, IdeaMark], None],
    ) -> None:
        self.judge = judge
        self._noted = noted

    def take(self, card: Any, walk: LessonWalk, mark: IdeaMark) -> Optional[IdeaMark]:
        """Keep ``mark`` in ``walk``, asking for a teacher's note on a free answer; what the
        idea came to, or None: it was answered before."""
        asks = mark.checked and mark.own and bool(mark.heard)
        waiting = replace(mark, own=False, pending=True) if asks else mark
        if not walk.record(waiting):
            return None
        if asks and not self._ask(card, walk, waiting):
            walk.amend(mark)
        return walk.mark_of(mark.index)

    def teaches(self, card: Any) -> bool:
        """Whether a teacher's note is written on the answers of ``card``."""
        writer: Any = services.lookup(self.WRITER)
        try:
            return writer is not None and bool(writer.writes(card))
        # Broad at this boundary, as in _ask().
        except Exception:
            logger.exception("lesson_walk: who writes the notes could not say")
            return False

    def correct(
        self, card: Any, walk: LessonWalk, index: int, ticks: Any
    ) -> Optional[IdeaMark]:
        """The learner sets idea ``index``'s ticks; None: it has none to set."""
        mark = walk.mark_of(index)
        if mark is None or not mark.checked:
            return None
        met: Optional[Sequence[bool]] = ticks_of(ticks, walk.ideas[index])
        if met is None:
            return None
        corrected = self.judge.ticked(card, mark, met, own=True)
        walk.amend(corrected)
        return corrected

    def count(
        self, card: Any, walk: LessonWalk, index: int, data: Mapping[str, Any]
    ) -> Optional[IdeaMark]:
        """What the page counted in answer ``index``, which was said aloud; None: it has no
        such answer."""
        mark = walk.mark_of(index)
        if mark is None:
            return None
        counted = (
            self.judge.counted(card, mark, data)
            if mark.checked
            else self.judge.in_words(card, walk.ideas[index], mark, data)
        )
        if counted is None:
            return None
        walk.amend(counted)
        return counted

    def _ask(self, card: Any, walk: LessonWalk, mark: IdeaMark) -> bool:
        """Ask for the note on ``mark``; whether one is coming."""
        writer: Any = services.lookup(self.WRITER)
        if writer is None:
            return False
        idea, exercise = walk.ideas[mark.index], walk.exercise

        def done(said: Mapping[str, Any]) -> None:
            if walk.exercise != exercise or not walk.ideas:
                return  # that exercise is not on screen: its answer stays as it is
            now = walk.mark_of(mark.index)
            if now is None or not now.pending:
                return
            noted = self.judge.noted(card, idea, now, said)
            walk.amend(noted)
            self._noted(walk, exercise, noted)

        try:
            if not writer.writes(card):
                return False
            writer.ask(
                card,
                {
                    "question": idea.question,
                    "context": idea.context,
                    "role": idea.role,
                    "checks": list(idea.checks),
                    "facts": idea.facts,
                    "full": idea.full,
                    "text": mark.heard,
                    "spoken": mark.spoken,
                },
                done,
            )
        # Broad at this boundary: another feature's failure must not cost the answer, which
        # the learner then ticks.
        except Exception as exc:
            logger.exception("lesson_walk: no teacher's note could be asked for")
            done({"error": message_of(exc)})
        return True
