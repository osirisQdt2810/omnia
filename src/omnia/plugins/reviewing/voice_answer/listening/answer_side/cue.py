"""What a listen on the back of a card waits to hear, and what one take comes to (pure).

The back's listener (:class:`~.listener.BackListener`) runs one kind of take after another, each
heard and read by its :class:`Cue`: the word "done" (:class:`~.setup.DoneSetup`), or the answer
said again after a wrong one (:class:`~.again.SayAgain`). What a take comes to is an
:class:`Outcome`: move on, a clip and a line saying what was heard, listening stopped, or "done" listened for from now on.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.plugins.reviewing.voice_answer.listening.answer_side.word import DONE
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    RecognitionHint,
)


@dataclass(frozen=True)
class Outcome:
    """What one take on the back comes to.

    Attributes:
        move_on: The card moves on (after :attr:`clip`, when there is one).
        clip: The verdict whose clip is said first (``""``: none).
        message: A tooltip saying what was heard (``""``: none).
        stop: Listening ends here and the card waits for a key or Auto Flip.
        then_done: The loop is over (matched, or out of tries) and nothing moves on by itself:
            from now on the back listens for "done" when "Say “done” to move on" is on, else it
            waits for a key or Auto Flip.
        then_word: The word listened for after :attr:`then_done`: "done", or "next" when the
            tries ran out without the answer.
    """

    move_on: bool = False
    clip: str = ""
    message: str = ""
    stop: bool = False
    then_done: bool = False
    then_word: str = DONE


class Cue(Protocol):
    """What a listen on the back waits to hear, and how each take is heard and read."""

    @property
    def endpointing(self) -> Endpointing:
        """Each take's timings and sensitivity."""

    @property
    def settle_ms(self) -> int:
        """How long after the back's audio it starts listening."""

    @property
    def idle_ms(self) -> int:
        """No speech for this long: listening pauses until a press."""

    @property
    def hint(self) -> RecognitionHint:
        """What the speech model is told before it hears a take."""

    @property
    def language(self) -> str:
        """The language a take is heard in."""

    def prompt(self, shortcut: str) -> tuple[str, str]:
        """The 🎤's words while it listens, and its title (``shortcut``: the record key)."""

    def outcome(self, text: str, shown: str) -> Outcome:
        """What a take that heard ``text`` (``shown``: cut for a tooltip) comes to."""
