"""The idea on screen as the reviewing plugins see it: :class:`IdeaSteps`.

The core seam (:class:`~omnia.core.reviewer.side.CardSteps`): Auto Flip and Voice Answer time, hear
and move on from the idea's side as from a card's, and going on is this. An idea's question turns
to its answer with what was said, or, when its time is up, with whatever the page has in the box
(it is asked to submit it); its answer turns to the next idea.

Imports Anki only through ``anki_compat``.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components import services
from omnia.core.reviewer.side import ANSWER, QUESTION, CardSteps, SpokenStep
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    Idea,
    LessonWalk,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.answers import (
    IdeaAnswers,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.judge import (
    IdeaJudge,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.page import (
    LessonPage,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext

#: Who measures how an answer was said, by name (ADR-019): ``measure(card, index, take)`` gets the
#: recording of an idea's answer once it is marked, and tells the page what it finds by itself.
MEASURER = "spoken_take.measurer"


class IdeaSteps(CardSteps):
    """Asks and shows one idea at a time on the card on screen.

    Args:
        owner: The feature's id.
        ctx: The feature's context: where a card's answers and options are declared.
        asked: Whether a card is a lesson this feature asks.
        walk_of: The walk of a card's showing on screen.
        answers: Judges and keeps what was said.
        on_mark: Called once an idea was answered, whoever answered it.
        clock: Seconds, monotonic: how long a pick said aloud took.
    """

    def __init__(
        self,
        owner: str,
        ctx: PluginContext,
        *,
        asked: Callable[[Any], bool],
        walk_of: Callable[[Any], Optional[LessonWalk]],
        answers: IdeaAnswers,
        on_mark: Callable[[], None],
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.owner = owner
        self._ctx = ctx
        self._asked = asked
        self._walk_of = walk_of
        self._answers = answers
        self._on_mark = on_mark
        self._clock = clock
        self._side: Optional[str] = None
        self._index = 0
        self._asked_at = 0.0
        # The idea last answered aloud: a voice goes on from what it heard of that one alone.
        self._said: Optional[Idea] = None
        # Whether a microphone hears the idea asked now.
        self._hears = False
        # Nothing was asked, and what the card shows is over: only the time after it runs.
        self._lingers = False
        # The answer to the idea asked now is begun in its box: nobody listens for one.
        self._written = False

    # --- what the reviewing plugins read ---------------------------------------------------
    def asks(self, card: Any) -> bool:
        return self._asked(card) and anki_compat.reviewer_side() == QUESTION

    @property
    def side(self) -> Optional[str]:
        return self._side

    @property
    def context(self) -> str:
        idea = self._idea()
        return idea.context if idea is not None else ""

    @property
    def aloud(self) -> bool:
        # The very idea: another exercise may have one just like it.
        said = self._said is not None and self._said is self._idea()
        return self._side == QUESTION or said

    @property
    def timed_only(self) -> bool:
        return self._lingers or (self._written and self._side == QUESTION)

    def right_throughout(self, card: Any) -> Optional[bool]:
        if not self._asked(card) or anki_compat.reviewer_side() != ANSWER:
            return None
        walk = self._walk_of(card)
        if walk is None:
            return None
        if walk.self_graded:
            return False  # the learner's to grade, however well the ideas went
        if not walk.ideas:
            return None
        return walk.finished and all(m.right and m.spoken for m in walk.marks)

    def unmarked(self, card: Any) -> bool:
        if not self._asked(card) or anki_compat.reviewer_side() != ANSWER:
            return False  # its last idea may still turn the card over
        walk = self._walk_of(card)
        return walk is not None and IdeaJudge.of_card(card, walk).waits

    def progress(self, card: Any) -> str:
        walk = self._walk_of(card) if self._asked(card) else None
        if walk is None or not walk.ideas:
            return ""
        asked = anki_compat.reviewer_side() == QUESTION
        return walk.told(self._index if asked else None)

    # --- what they do ----------------------------------------------------------------------
    def go_on(self, spoken: Optional[SpokenStep] = None) -> None:
        index = self._index
        if self._lingers:
            self.rest()
            anki_compat.reviewer_eval(LessonPage.expire(None))
        elif self._side == ANSWER:
            self.rest()
            anki_compat.reviewer_eval(LessonPage.next(index))
        elif self._side == QUESTION and spoken is None:
            listened = self._hears  # resting closes the microphone
            self.rest()
            anki_compat.reviewer_eval(LessonPage.expire(index, listened=listened))
        elif self._side == QUESTION and spoken is not None:
            self._answered_aloud(index, spoken)

    def _answered_aloud(self, index: int, spoken: SpokenStep) -> None:
        card = anki_compat.current_card()
        walk, idea = self._walk_of(card), self._idea()
        if walk is None or idea is None:
            return
        took = round((self._clock() - self._asked_at) * 1000)
        given = self._answers.judge.aloud(card, idea, index, spoken, took)
        mark = self._answers.take(card, walk, given)
        if mark is None:
            return
        self._said = idea
        self.rest()
        anki_compat.reviewer_eval(LessonPage.mark(mark, walk.exercise))
        self._on_mark()
        measurer: Any = services.lookup(MEASURER) if spoken.take else None
        if measurer is not None:
            measurer.measure(card, index, spoken.take)

    def ask_now(self) -> None:
        walk = self._walk_of(anki_compat.current_card())
        if walk is None:
            return
        # The one on screen, when it waits: the learner may have gone to it out of turn.
        index = self._index if walk.waits(self._index) else walk.next_waiting()
        if index is not None:
            self.ask(index)

    def listening(self, *, again: bool = False) -> None:
        self._hears = True
        anki_compat.reviewer_eval(LessonPage.listening(self._index, again=again))

    def deaf(self) -> None:
        self._hears = False
        anki_compat.reviewer_eval(LessonPage.deaf(self._index))

    def speaking(self) -> None:
        anki_compat.reviewer_eval(LessonPage.speaking(self._index))

    def checking(self) -> None:
        anki_compat.reviewer_eval(LessonPage.checking(self._index))

    def counting(self, seconds: int) -> None:
        anki_compat.reviewer_eval(LessonPage.tick(seconds))

    # --- what the page reports --------------------------------------------------------------
    def ask(self, index: int, *, written: bool = False) -> None:
        """Idea ``index`` is asked: its audio has ended. ``written``: its box has words in it
        already (the card was drawn again, or gone back to), so it is timed and not listened to.
        """
        self._lingers = False
        self._written = written
        self._index = index
        self._asked_at = self._clock()
        self._declare()
        self._turn(QUESTION)

    def linger(self) -> None:
        """What the card shows has ended, and it asked nothing: its question's time runs."""
        self._lingers = True
        self._turn(QUESTION)

    def show(self, index: int) -> None:
        """Idea ``index``'s answer is on screen."""
        self._index = index
        self._turn(ANSWER)

    def rest(self, index: Optional[int] = None) -> None:
        """Nothing is timed or heard now: the idea turned, or something else is looked at.
        ``index``: the idea that comes on screen meanwhile, its audio still to play."""
        self._lingers = False
        if self._side is not None:
            self._turn(None)
        if index is not None:
            self._index = index

    def forget(self) -> None:
        """Another showing: no idea is on screen, and none was answered aloud."""
        self._said = None
        self._index = 0
        self.rest()

    def _turn(self, side: Optional[str]) -> None:
        self._side = side
        self._hears = False
        self.changed(anki_compat.current_card())

    def _declare(self) -> None:
        """Declare what answers the idea, where a card's question declares it."""
        card = anki_compat.current_card()
        idea = self._idea()
        if card is None or idea is None:
            return
        card_id = int(card.id)
        # An idea that is picked is hinted with every option, never with the right one.
        self._ctx.answers.accepted.declare(card_id, idea.options or idea.answers)
        expects = idea.expects
        if expects is not None:
            self._ctx.voice.expect(card_id, expects)
        else:
            self._ctx.voice.forget(card_id)

    def _idea(self) -> Optional[Idea]:
        walk = self._walk_of(anki_compat.current_card())
        if walk is None or not self._index < len(walk.ideas):
            return None
        return walk.ideas[self._index]
