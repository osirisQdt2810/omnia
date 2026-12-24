"""What the back of a card does once its answer shows, read from its settings (pure).

Three per-card switches decide it (After answering; TODO 48), with today's spoken verdict
(:class:`~omnia.plugins.reviewing.voice_answer.feedback.verdict.VerdictJudge`, unchanged) as the
judge of the first answer:

* **When the answer is right: move on** (``move_on_when_right``): a *correct* first answer
  moves to the next card as soon as the verdict and the card's own audio have played
  (:data:`MOVE_ON`);
* **When the answer is wrong: say it again** (``say_again_when_wrong``, at most
  ``say_again_tries`` tries, 0 = no limit): an *incorrect* answer is listened for
  again, the answer said once more, until it is right or the tries run out
  (:data:`SAY_AGAIN`). Said right, the card moves on, or with ``say_again_practise`` ("Stay on
  the card after saying it right") stays for the next line; out of tries, the next line.
  Nothing heard is no wrong answer: nothing was said to say *again*;
* otherwise, "Say a word to move on" (``done_enabled``) listens for "done", or any item of the
  note's fields chosen to move on (:class:`~.setup.DoneSetup`, :data:`DONE`), with round 2 one
  more item after it (``cards.second_round``), and with that off
  too the card waits for a key or Auto Flip (:data:`WAIT`).

Saying it again, and listening for "done", may each run while the back's own audio plays
(``say_again_overlap``, on by default; ``done_overlap``, off; TODO 77): :attr:`BackPlan.overlap`
says whether the listen in progress may, once this computer's sound is known to go to
headphones the microphone cannot hear.

A verdict whose own switch is on does not accept "done" while that switch acts; one whose switch
is off accepts it only when "Say a word to move on" is on. "done" is the fallback once nothing
moves on by itself: a say-it-again loop said right listens for it once it is over, and one that
ran out of tries for "next" (:class:`~.again.SayAgain`). A card not answered by voice has no verdict: "done" only. A card Voice Answer does not run on (switched off) has
no plan at all: the listener reads :class:`BackPlan` ``()`` for it.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.reviewing.voice_answer.cards.second_round.setup import SecondRound
from omnia.plugins.reviewing.voice_answer.feedback.verdict.judge import (
    CORRECT,
    INCORRECT,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import DoneSetup

#: What the back does: move on by itself, listen for the answer again, listen for "done", or
#: wait for a key (or Auto Flip).
MOVE_ON = "move_on"
SAY_AGAIN = "say_again"
DONE = "done"
WAIT = "wait"
#: The default of "at most [3] tries".
TRIES = 3


@dataclass(frozen=True)
class BackPlan:
    """What one card's back does about moving on.

    Attributes:
        when_right: "When the answer is right: move on" (the first answer, by voice).
        say_again: "When the answer is wrong: say it again" (on a card answered by voice).
        tries: "At most [N] tries" of saying it again; 0 is no limit.
        stay: "Stay on the card after saying it right": a right try goes on to "Say a word to
            move on" (or the card waits); off, it moves the card on.
        done: How the back listens for "done", when it may.
        second: Round 2, one more round of items after the first (None: off).
        again_overlap: Saying it again listens while the back's audio plays.
        done_overlap: Listening for "done" (or an item) runs while the back's audio plays.
    """

    when_right: bool = False
    say_again: bool = False
    tries: int = TRIES
    stay: bool = False
    done: DoneSetup = field(default_factory=DoneSetup)
    second: Optional[SecondRound] = None
    again_overlap: bool = False
    done_overlap: bool = False

    @classmethod
    def of(cls, settings: Any) -> BackPlan:
        """The plan ``settings`` ask for (Voice Answer's, as one card reads them)."""
        done = DoneSetup.of(settings)
        return cls(
            when_right=settings.move_on_when_right is True,
            say_again=settings.say_again_when_wrong is True,
            tries=max(0, int(settings.say_again_tries)),
            stay=settings.say_again_practise is True,
            done=done,
            second=SecondRound.of(settings, done),
            again_overlap=settings.say_again_overlap is True,
            done_overlap=settings.done_overlap is True,
        )

    def action(self, verdict: Optional[str]) -> str:
        """What the back does after the first answer's ``verdict`` (None: no spoken answer)."""
        if verdict == CORRECT and self.when_right:
            return MOVE_ON
        if verdict == INCORRECT and self.say_again:
            return SAY_AGAIN
        return DONE if self.done.enabled else WAIT

    def overlap(self, action: str) -> bool:
        """Whether a listen for ``action`` (:data:`SAY_AGAIN` or :data:`DONE`) may run while the
        back's own audio plays, as its tick box asks."""
        if action == SAY_AGAIN:
            return self.again_overlap
        return action == DONE and self.done_overlap

    @property
    def wants_overlap(self) -> bool:
        """Whether any listen on the back may run over its audio (worth reading the devices)."""
        return (self.say_again and self.again_overlap) or (
            self.done.enabled and self.done_overlap
        )

    @property
    def watches_back(self) -> bool:
        """Whether the back may act by itself, so its own audio has to be followed (its own
        clips too: what it says aloud about the items waits for each to end)."""
        return (
            self.when_right
            or self.say_again
            or (self.done.enabled and (self.done.hands_free or self.done.aloud.speaks))
        )
