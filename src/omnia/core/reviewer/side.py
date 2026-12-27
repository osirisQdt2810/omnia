"""The two sides of a card in the reviewer, and the steps a feature may cut them into.

``mw.reviewer.state`` reads ``"question"`` or ``"answer"`` while a card is shown, and the web
injector calls its per-side providers by the same words. Every feature that keys anything by
side uses these constants, so there is one vocabulary from the hook to the page.

**What turns a card** when its time is up, or once its answer was spoken, is the reviewer: the
question turns to the answer, the answer to the next card. A feature that asks its card in steps
has a question and an answer per STEP instead, all on the card's question side. It publishes
:class:`CardSteps` while it runs (a service, so nobody imports anybody: ADR-019), and whoever
turns cards by itself asks :meth:`CardSteps.of` first:

* ``None``: an ordinary card; it turns the card as ever;
* else the step's own side (:attr:`CardSteps.side`) is the side to time or to listen on, and
  :meth:`CardSteps.go_on` is what turning means. The follower hears of each change of side
  through :meth:`CardSteps.follow`.

Nothing else differs, so a step is timed, heard, said again and moved on from by the settings
the card reads, as a card is.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.components.services import provide, provided, revoke

if TYPE_CHECKING:
    from omnia.core.reviewer.ease_pipeline import MeasuredEase

logger = get_logger("reviewer")

QUESTION = "question"
ANSWER = "answer"
#: Both sides, question first.
SIDES: tuple[str, ...] = (QUESTION, ANSWER)

#: ``(card)``: the step on screen changed (its side, or there is none now).
OnStep = Callable[[Any], None]


def normalize_side(value: Any) -> str:
    """``value`` when it names a side, else :data:`QUESTION`.

    For a side that arrives from outside (a page message): the question side is the safe
    reading, since it is the side that hides the answer.
    """
    return value if value in SIDES else QUESTION


@dataclass(frozen=True)
class SpokenStep:
    """A step's question answered aloud, as whoever heard it hands it on.

    Attributes:
        heard: What was heard (``""``: nothing in time).
        picked: The 0-based option said, for a step that is picked from options; else None.
        right: Whether it was the answer; None when only the asker can tell (a pick).
        graded: What it grades the step at, by the card's own bands; None: nothing.
        take: The recording it was heard in (WAV), for an asker that measures how it was said;
            it is the learner's voice: held no longer than that takes, and never stored.
    """

    heard: str
    picked: Optional[int] = None
    right: Optional[bool] = None
    graded: Optional[MeasuredEase] = None
    take: bytes = field(default=b"", repr=False)


class CardSteps(ABC):
    """A card asked in steps, each with a question and an answer of its own.

    Published by the feature that asks (:meth:`publish`). What answers a step is declared where
    a card's own answers are: the answers its box accepts
    (:class:`~omnia.core.reviewer.answer_events.AcceptedAnswers`), its options with the voice
    input seam (:class:`~omnia.core.reviewer.voice_input.VoiceInput`).

    Attributes:
        owner: Who asks (its feature id).
    """

    _STEPS: ClassVar[str] = "card_steps."
    _FOLLOWERS: ClassVar[str] = "card_steps_follower."

    owner: str = ""

    # --- what the asker says --------------------------------------------------------------
    @abstractmethod
    def asks(self, card: Any) -> bool:
        """Whether ``card``, on its question side now, is asked in steps by this."""

    @property
    @abstractmethod
    def side(self) -> Optional[str]:
        """The step's side now; None when there is nothing to time or hear (its audio still
        plays, the learner looks at something else)."""

    @abstractmethod
    def go_on(self, spoken: Optional[SpokenStep] = None) -> None:
        """Turn the step: its question to its answer, its answer to the next step.

        Args:
            spoken: The answer that was spoken; None when the time is up, or the back moves on.
        """

    @property
    def context(self) -> str:
        """Text the step's answer belongs to, for a speech model's hint (``""``: none)."""
        return ""

    @property
    def aloud(self) -> bool:
        """Whether the step whose answer shows was answered aloud: a voice then goes on from what
        it heard, and otherwise from nothing."""
        return True

    @property
    def timed_only(self) -> bool:
        """Whether the step on screen asks for no answer (something was read or watched to its
        end): its question is timed, and nobody listens for one."""
        return False

    def ask_now(self) -> None:  # noqa: B027 - optional, a no-op
        """The learner wants to answer aloud before the step is asked (its audio still plays):
        ask it now. Nothing by default."""

    def listening(self, *, again: bool = False) -> None:  # noqa: B027 - optional
        """The microphone is open and hears; ``again``: for a wrong answer said once more."""

    def speaking(self) -> None:  # noqa: B027 - optional, a no-op
        """The learner has begun to answer: speech was heard, not only an open microphone."""

    def checking(self) -> None:  # noqa: B027 - optional, a no-op
        """The answer is over and is being written down; the step turns once it is."""

    def deaf(self) -> None:  # noqa: B027 - optional, a no-op
        """The microphone hears no more, and nothing was answered."""

    def counting(self, seconds: int) -> None:  # noqa: B027 - optional, a no-op
        """``seconds`` are left before the step is turned by time (0: no timer runs)."""

    def right_throughout(self, card: Any) -> Optional[bool]:
        """On the back of a ``card`` this asked: whether every step was answered right, aloud.
        None for any other card."""
        return None

    def unmarked(self, card: Any) -> bool:
        """On the back of a ``card`` this asked: whether an answer still has no mark that may
        decide its grade, so that nothing should answer the card for the learner."""
        return False

    def progress(self, card: Any) -> str:
        """Where the learner is in ``card``, on either side, for whoever helps with it (the
        Assistant): each step, what they answered and whether it was right, in English.
        ``""`` for a card this does not ask."""
        return ""

    # --- finding it -----------------------------------------------------------------------
    def publish(self) -> None:
        """Ask in steps from now on (replacing an earlier asker of the same owner)."""
        provide(self._STEPS + self.owner, self)

    def withdraw(self) -> None:
        """Stop; harmless when another has taken its place."""
        if provided(self._STEPS).get(self._STEPS + self.owner) is self:
            revoke(self._STEPS + self.owner)

    @classmethod
    def _published(cls) -> list[CardSteps]:
        return [s for s in provided(cls._STEPS).values() if isinstance(s, CardSteps)]

    @classmethod
    def of(cls, card: Any) -> Optional[CardSteps]:
        """Who asks ``card`` in steps now, or None: it is an ordinary card."""
        if card is None:
            return None
        for steps in cls._published():
            try:
                if steps.asks(card):
                    return steps
            # Another feature's bug must cost its steps, never the card.
            except Exception:
                logger.exception("card steps: %s could not say", steps.owner)
        return None

    @classmethod
    def progress_of(cls, card: Any) -> str:
        """:meth:`progress`, of whoever asks ``card`` in steps; ``""``: nobody does."""
        for steps in cls._published():
            try:
                told = steps.progress(card)
            # Another feature's bug must cost what it would have said, never the question.
            except Exception:
                logger.exception("card steps: %s could not tell", steps.owner)
                continue
            if told:
                return told
        return ""

    @classmethod
    def all_right(cls, card: Any) -> Optional[bool]:
        """:meth:`right_throughout`, of whoever asked ``card`` in steps; None: nobody did."""
        for steps in cls._published():
            right = steps.right_throughout(card)
            if right is not None:
                return right
        return None

    @classmethod
    def any_unmarked(cls, card: Any) -> bool:
        """:meth:`unmarked`, of whoever asked ``card`` in steps; False: nobody did."""
        for steps in cls._published():
            try:
                if steps.unmarked(card):
                    return True
            # Another feature's bug must not keep the card from moving on.
            except Exception:
                logger.exception("card steps: %s could not say", steps.owner)
        return False

    # --- following it ---------------------------------------------------------------------
    @classmethod
    def follow(cls, owner: str, on_step: OnStep, *, speaks: bool = False) -> None:
        """Call ``on_step(card)`` whenever the step on screen changes (replaces ``owner``'s).

        ``speaks``: it may say something as a step shows, so it is told before the others: who
        waits for what plays then finds it playing.
        """
        cls.unfollow(owner)
        provide(cls._FOLLOWERS + ("0." if speaks else "1.") + owner, on_step)

    @classmethod
    def unfollow(cls, owner: str) -> None:
        """Stop telling ``owner``; harmless when it never followed."""
        for order in ("0.", "1."):
            revoke(cls._FOLLOWERS + order + owner)

    @classmethod
    def changed(cls, card: Any) -> None:
        """Tell every follower the step on ``card`` changed, each isolated."""
        for name, tell in sorted(provided(cls._FOLLOWERS).items()):
            if not callable(tell):
                continue
            try:
                tell(card)
            except Exception:
                logger.exception("card steps: %s failed on a step", name)
