"""How one card listens for "done" on its back, read from the settings it reads (pure).

:class:`DoneSetup` turns the ``done_*`` settings (card > note type > global) into what the
listener acts on: whether it listens at all ("Say a word to move on", on a card answered by
voice), by itself or from a press, how long after the back's audio, each take's timings, when
it gives up for lack of speech, and the prompt the speech model is sent (the word "done", while
the scope's Bias recognition sends a prompt at all: Light, Lead-in, Sound-alikes or Full). It is
the "done" :class:`~.cue.Cue` of the back's listener: what a take is heard in, and what it
comes to (the word "done" moves on).

When the card lists fields whose items move on ("Fields whose items move on"), the listener
hands it the note's items (:meth:`DoneSetup.with_items`): saying any of them moves on, as
"done" does, and "done" still does while "“done” moves on too" is on. The items are heard in
the card's answer language and matched as a short answer is (:meth:`~omnia.plugins.reviewing.
voice_answer.matching.checker.AnswerChecker.said_any`).

Two timings are not settings: a take lasts :data:`TAKE_MS` at most (a "done" is one word), and a
listen that hears nothing for :data:`REARM_MS` simply starts again (the listener keeps listening
until "done" or the idle limit).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.language.i18n import t
from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.word import (
    DONE,
    DONE_LANGUAGE,
    NEXT,
    DoneWord,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    PROMPTED,
    AnswerHint,
    HintCard,
    HintStrength,
    NoHint,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import fit
from omnia.plugins.reviewing.voice_answer.matching.answer_source import AUTO

logger = get_logger("voice_answer")

#: The longest one take runs, from the start of speech.
TAKE_MS = 3000
#: A listen that hears no speech for this long is started again, quietly.
REARM_MS = 10_000
#: A take's timings before any settings are read.
_TAKE = Endpointing(start_timeout_ms=REARM_MS, max_speech_ms=TAKE_MS)
#: The most characters of the items the 🎤's title names.
ITEMS_ROOM = 60


@dataclass(frozen=True)
class DoneSetup:
    """What one card's back does about "done".

    Attributes:
        enabled: It listens for "done" ("Say a word to move on", and "Answer by voice").
        hands_free: Auto: it starts by itself once the back's audio has ended (Manual: on the
            first press); either way it then listens until "done".
        settle_ms: How long after that audio it starts listening.
        endpointing: Each take's timings and sensitivity.
        idle_ms: No speech for this long: listening pauses until a press.
        biased: The speech model is told to expect "done" (the scope's Bias recognition prompts).
        word: The word listened for: "done", or "next" once Say it again ran out of tries.
        word_too: The word moves on even when the card has items ("“done” moves on too").
        items: The answers of the note's items that move on (``()``: only the word).
        item_language: The language the items are heard in (the card's answer language).
        said_item: Which of :attr:`items` a transcript said (None: none); set with them.
    """

    enabled: bool = False
    hands_free: bool = True
    settle_ms: int = 1000
    endpointing: Endpointing = _TAKE
    idle_ms: int = 300_000
    biased: bool = True
    word: str = DONE
    word_too: bool = True
    items: tuple[str, ...] = ()
    item_language: str = ""
    said_item: Optional[Callable[[str], Optional[str]]] = field(
        default=None, compare=False, repr=False
    )

    @classmethod
    def of(cls, settings: Any) -> DoneSetup:
        """The setup ``settings`` ask for (Voice Answer's, as one card reads them)."""
        return cls(
            enabled=bool(settings.done_enabled)
            and settings.answer_by_voice is not False,
            hands_free=str(settings.done_mode) == AUTO,
            settle_ms=_ms(settings.done_listen_after_seconds),
            endpointing=Endpointing(
                start_timeout_ms=REARM_MS,
                end_silence_ms=_ms(settings.done_end_silence_seconds),
                max_speech_ms=TAKE_MS,
                sensitivity=str(settings.done_sensitivity),
            ),
            idle_ms=_ms(float(settings.done_idle_minutes) * 60),
            biased=HintStrength.of(settings.hint_strength) in PROMPTED,
            word_too=settings.done_word_too is not False,
        )

    def saying(self, word: str) -> DoneSetup:
        """This setup, listening for ``word`` instead (its items kept)."""
        return replace(self, word=word)

    def with_items(
        self,
        items: tuple[str, ...],
        language: str,
        said_item: Callable[[str], Optional[str]],
    ) -> DoneSetup:
        """This setup, moving on as well when a take says one of ``items`` (``said_item``
        says which), heard in ``language``; itself when there are none."""
        if not items:
            return self
        return replace(
            self, items=tuple(items), item_language=language, said_item=said_item
        )

    @property
    def accepts_word(self) -> bool:
        """Whether :attr:`word` moves on: always without items, with them while
        :attr:`word_too` is on, and always "next" (the tries ran out)."""
        return not self.items or self.word_too or self.word == NEXT

    @property
    def hint(self) -> RecognitionHint:
        """What the speech model is told: the items and the word it accepts while
        :attr:`biased`, else nothing."""
        expected = (*self.items, self.word) if self.accepts_word else self.items
        card = HintCard(expected="\n".join(expected), language=self.language)
        return AnswerHint(card) if self.biased else NoHint(card)

    @property
    def language(self) -> str:
        """The card's answer language when it has items; else English, whatever the card's
        answers are in (only the word "done" is listened for)."""
        return self.item_language if self.items else DONE_LANGUAGE

    def prompt(self, shortcut: str) -> tuple[str, str]:
        """The 🎤's words while it listens for "done" (or the items), and its title."""
        if not self.items:
            return t("Say “{word}”…", "Hãy nói “{word}”…", word=self.word), t(
                "Say “{word}” to move on. {shortcut}: check now.",
                "Hãy nói “{word}” để qua thẻ. {shortcut}: kiểm tra ngay.",
                word=self.word,
                shortcut=shortcut,
            )
        label = t("Say an item…", "Hãy nói một mục…")
        if self.accepts_word:
            return label, t(
                "Say one of: {items}, or “{word}”, to move on. {shortcut}: check now.",
                "Hãy nói một trong: {items}, hoặc “{word}”, để qua thẻ. {shortcut}: "
                "kiểm tra ngay.",
                items=self._named(),
                word=self.word,
                shortcut=shortcut,
            )
        return label, t(
            "Say one of: {items}, to move on. {shortcut}: check now.",
            "Hãy nói một trong: {items}, để qua thẻ. {shortcut}: kiểm tra ngay.",
            items=self._named(),
            shortcut=shortcut,
        )

    def _named(self) -> str:
        """The items as the title names them, cut at a word to :data:`ITEMS_ROOM`."""
        joined = ", ".join(self.items)
        cut = fit(joined, ITEMS_ROOM)
        return joined if cut == joined else f"{cut}…"

    def outcome(self, text: str, shown: str) -> Outcome:
        """:attr:`word` (while accepted) or one of :attr:`items` moves on; another says what
        was heard, and it listens again."""
        if self.accepts_word and DoneWord.heard_in(text, self.word):
            return Outcome(move_on=True)
        if text and self.items and self.said_item is not None:
            item = self.said_item(text)
            if item is not None:
                logger.info("voice_answer: the item %r moves on", item)
                return Outcome(move_on=True)
        if not text:
            return Outcome()
        if self.items:
            return Outcome(
                message=t(
                    "Not one of them — heard: “{text}”",
                    "Không phải mục nào — đã nghe: “{text}”",
                    text=shown,
                )
            )
        return Outcome(
            message=t(
                "Say “{word}” to go on — heard: “{text}”",
                "Hãy nói “{word}” để qua thẻ — đã nghe: “{text}”",
                word=self.word,
                text=shown,
            )
        )


def _ms(seconds: float) -> int:
    return max(0, round(float(seconds) * 1000))
