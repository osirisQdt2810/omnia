"""What a listen on the back of a card waits to hear, and what one take comes to (pure).

The back's listener (:class:`~..moving_on.BackListener`) runs one kind of take after another, each
heard and read by its :class:`Cue`: the word "done" or the items of the fields chosen to move on
(:class:`~.setup.DoneSetup`), or the answer said again after a wrong one
(:class:`~.again.SayAgain`). What a take comes to is an :class:`Outcome`: move on, a clip and a
line saying what was heard, listening stopped, or what moves on listened for from now on.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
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
            from now on the back listens for what moves on when "Say a word to move on" is on
            (the items of "Fields whose items move on", and :attr:`then_word` while it is
            accepted), else it waits for a key or Auto Flip.
        then_word: The word that moves on after :attr:`then_done`: "done" (accepted beside
            items only while "“done” moves on too" is on), or "next", always accepted, when
            the tries ran out without the answer.
        item: The item the take said, which moves on (``""``: none, or the word): "Say the
            result and the item" says "Correct" and plays its own sound first.
        missed: The take said something else where items move on: "Say the result and the
            item" says "Incorrect" before listening again.
        revealed: The tries at the items ran out ("Tries at most"): :attr:`item` is the
            answer given, never said by the learner; "Say the result and the item" says "The
            answer is" and its sound before the card moves on.
    """

    move_on: bool = False
    clip: str = ""
    message: str = ""
    stop: bool = False
    then_done: bool = False
    then_word: str = DONE
    item: str = ""
    missed: bool = False
    revealed: bool = False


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

    @property
    def asking(self) -> str:
        """What is said aloud to ask for it, once on a back, before its first listen
        (``""``: nothing)."""

    @property
    def short(self) -> bool:
        """Whether what it waits to hear is short (a word or a short answer): only then may a
        take end at a short pause, once what it heard so far is accepted."""

    def hear(self, stt: STTProvider, audio: bytes) -> Transcript:
        """A spoken take written down by ``stt`` as this cue hears it (blocking: off the Qt
        thread)."""

    def accepts(self, text: str) -> bool:
        """Whether a take that heard ``text`` moves on or is right, so it may end at once.
        Reads the take only: nothing is counted (an early take is judged again in full).
        """

    def prompt(self, shortcut: str) -> tuple[str, str]:
        """The 🎤's words while it listens, and its title (``shortcut``: the record key)."""

    def outcome(self, text: str, shown: str) -> Outcome:
        """What a take that heard ``text`` (``shown``: cut for a tooltip) comes to."""
