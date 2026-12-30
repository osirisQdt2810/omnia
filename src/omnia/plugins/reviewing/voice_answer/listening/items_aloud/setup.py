"""What the back of one card says aloud about its items, read from its settings (:class:`AloudSetup`).

"Speak aloud with the items" (``done_aloud``, TODO 58) and its two children, per note type and
card like every ``done_*`` setting:

* **Ask for an item aloud** (``done_aloud_ask``): once on a back, before its first listen for an
  item, a fixed :data:`ASK_AFTER_MS` pause (so the prompt never follows the card's audio at
  once), the prompt (:class:`~.wording.ItemPrompt`) at :data:`PROMPT_SPEED`, then the pause set
  on the same row (``done_aloud_ask_pause_seconds``), then it listens; a listen after a clip
  waits :data:`AFTER_CLIP_MS` alone;
* **Say the result and the item** (``done_aloud_result``): a right item says "Correct", then
  after :data:`AROUND_ITEM_MS` that item's own sound (its media file, ``_omnia_tts_<item>.mp3``), then
  after the same pause the card moves on; a wrong take says "Incorrect". Its child **Read the
  item back** (``done_aloud_item``), off, leaves the item's sound out. Its child **Make
  missing sounds with TTS** (``done_aloud_make_sounds``) speaks an item that has no sound yet.
  Once "Tries at most" words named no item, it says "The answer is" (:data:`~.wording.ANSWER_IS`)
  and the first item's sound the same way (:meth:`AloudSetup.giving`), then the card moves on.

What happens in what order is a run of :class:`Step` the back's listener plays one after
another: each clip once the one before it has ended, each pause by the clock.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from omnia.core.intelligence.providers.presets import AIChoice
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.wording import (
    ANSWER_IS,
)

#: The pause before the prompt asking for an item, in ms: not a setting. With the media
#: watcher's own 350 ms it outlasts the pauses a template leaves between its clips (about a
#: second), so the prompt comes after the last of them.
ASK_AFTER_MS = 900
#: The pause before a listen that follows a clip, in ms: not a setting.
AFTER_CLIP_MS = 500
#: How fast the prompt is spoken (Edge TTS: +10 %): not a setting.
PROMPT_SPEED = 1.1
#: The pause before and after an item's own sound, in ms: not a setting.
AROUND_ITEM_MS = 200
#: What a :class:`Step` does: wait, say the prompt, or play an item's own sound.
PAUSE = "pause"
PROMPT = "prompt"
ITEM = "item"


@dataclass(frozen=True)
class Step:
    """One thing the back does in turn: a pause, the prompt, or an item's sound.

    Attributes:
        kind: :data:`PAUSE`, :data:`PROMPT` or :data:`ITEM`.
        ms: How long a pause lasts.
        text: The prompt's words, or the item.
        language: The item's language (``""``: that of the items asked for now).
    """

    kind: str
    ms: int = 0
    text: str = ""
    language: str = ""


@dataclass(frozen=True)
class AloudSetup:
    """What one card's back says aloud about its items.

    Attributes:
        on: "Speak aloud with the items".
        ask: "Ask for an item aloud".
        ask_pause_ms: The pause after the prompt, before listening.
        result: "Say the result and the item".
        read_back: "Read the item back".
        make_sounds: "Make missing sounds with TTS".
        sound: The note type's or card's own Sound model (blank: Voice Answer's).
    """

    on: bool = False
    ask: bool = False
    ask_pause_ms: int = 300
    result: bool = False
    make_sounds: bool = False
    sound: AIChoice = field(default_factory=AIChoice)
    read_back: bool = True

    @classmethod
    def of(cls, settings: Any) -> AloudSetup:
        """The setup ``settings`` ask for (Voice Answer's, as one card reads them)."""
        return cls(
            on=settings.done_aloud is True,
            ask=settings.done_aloud_ask is True,
            ask_pause_ms=max(
                0, round(float(settings.done_aloud_ask_pause_seconds) * 1000)
            ),
            result=settings.done_aloud_result is True,
            make_sounds=settings.done_aloud_make_sounds is True,
            sound=settings.sound_choice(),
            read_back=settings.done_aloud_item is True,
        )

    @property
    def asks(self) -> bool:
        """It asks for an item aloud before listening."""
        return self.on and self.ask

    @property
    def says_result(self) -> bool:
        """It says "Correct" or "Incorrect" after a take, and a right item's sound."""
        return self.on and self.result

    @property
    def makes_sounds(self) -> bool:
        """An item with no sound yet is spoken and kept (with :attr:`says_result`)."""
        return self.says_result and self.make_sounds

    @property
    def speaks(self) -> bool:
        """It says anything at all, so the back's own clips have to be followed."""
        return self.asks or self.says_result

    def before_listening(self, words: str, *, asked: bool = False) -> tuple[Step, ...]:
        """The pause, the prompt saying ``words`` and the pause after it; once ``asked`` on
        this back, the first pause alone, so a listen never hears the end of a clip (none: no
        prompt)."""
        if not self.asks or not words:
            return ()
        if asked:
            return (Step(PAUSE, AFTER_CLIP_MS),)
        return (
            Step(PAUSE, ASK_AFTER_MS),
            Step(PROMPT, text=words),
            Step(PAUSE, self.ask_pause_ms),
        )

    def giving(self, item: str, language: str = "") -> tuple[Step, ...]:
        """The tries ran out: the pause, "The answer is", the pause, ``item``'s own sound and
        the pause (none: not said)."""
        if not self.says_result or not item:
            return ()
        return (
            Step(PAUSE, AROUND_ITEM_MS),
            Step(PROMPT, text=ANSWER_IS),
            *self._item(item, language),
        )

    def after_item(self, item: str, language: str = "") -> tuple[Step, ...]:
        """After "Correct": the pause, ``item``'s own sound and the pause (none: not said)."""
        if not (self.says_result and self.read_back and item):
            return ()
        return self._item(item, language)

    @staticmethod
    def _item(item: str, language: str) -> tuple[Step, ...]:
        """``item``'s own sound between its two pauses."""
        return (
            Step(PAUSE, AROUND_ITEM_MS),
            Step(ITEM, text=item, language=language),
            Step(PAUSE, AROUND_ITEM_MS),
        )
