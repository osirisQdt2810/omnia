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
"done" does, and "done" still does while "“done” moves on too" is on. The items go through the
card's own answer check, in their own language (:meth:`DoneSetup.items_language`: an English
word card answered in Vietnamese lists English synonyms): what was written picks the item it
fits best by the card's Answer match, the card's Acoustic check weighs the take against that
one item (:meth:`DoneSetup.hear`), and the Answer match's verdict decides
(:class:`~omnia.plugins.reviewing.voice_answer.listening.moving_on.item_match.ItemMatch`, TODO
88). A take is heard in that language, unless the
word "done" (English) is accepted beside items in another: then the provider detects it.
The line that tells the learner how to move on (the 🎤's title) is
:meth:`DoneSetup.move_on_line`.

Typed instead of said (TODO 78), an item has to be spelt right (:meth:`DoneSetup.typed`);
:meth:`DoneSetup.closest` picks what it is shown against, and :meth:`DoneSetup.typing_prompt` words the typing bar.

It also carries what the back says aloud about its items ("Speak aloud with the items",
:class:`~omnia.plugins.reviewing.voice_answer.listening.items_aloud.AloudSetup`): the words
asking for one (:attr:`DoneSetup.asking`, naming the fields the note's items come from), and
which item a take said (``Outcome.item``) or that it said another word (``Outcome.missed``).
After "Tries at most" such words on a back (:meth:`DoneSetup.after_misses`, 0: no limit), the
first item is the answer given and the card moves on (``Outcome.revealed``).

Two timings are not settings: a take lasts :data:`TAKE_MS` at most (a "done" is one word), and a
listen that hears nothing for :data:`REARM_MS` simply starts again (the listener keeps listening
until "done" or the idle limit).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import random
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
from omnia.core.intelligence.speech.listening.endpointing import (
    Endpointing,
    NoiseHandling,
)
from omnia.core.language.i18n import t
from omnia.core.language.notes import LanguageGuess
from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.word import (
    DONE,
    DONE_LANGUAGE,
    NEXT,
    DoneWord,
)
from omnia.plugins.reviewing.voice_answer.listening.items_aloud import (
    AloudSetup,
    ItemPrompt,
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
from omnia.plugins.reviewing.voice_answer.matching.checker import target_words
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    levenshtein_ratio,
    pieces,
    same_spelling,
)

logger = get_logger("voice_answer")

#: The longest one take runs, from the start of speech.
TAKE_MS = 3000
#: A listen that hears no speech for this long is started again, quietly.
REARM_MS = 10_000
#: A take's timings before any settings are read.
_TAKE = Endpointing(start_timeout_ms=REARM_MS, max_speech_ms=TAKE_MS)
#: The most characters of the items the 🎤's title names.
ITEMS_ROOM = 60
#: The languages :class:`~omnia.core.language.notes.LanguageGuess` tells apart.
_GUESSED = ("en", "vi")


@dataclass(frozen=True)
class DoneSetup:
    """What one card's back does about "done".

    Attributes:
        enabled: It listens for "done" ("Say a word to move on").
        hands_free: Auto: it starts by itself once the back's audio has ended (Manual: on the
            first press); either way it then listens until "done".
        settle_ms: How long after that audio it starts listening.
        endpointing: Each take's timings and sensitivity.
        idle_ms: No speech for this long: listening pauses until a press.
        biased: The speech model is told to expect "done" (the scope's Bias recognition prompts).
        own_hint: The card's Bias recognition's own way to hear the words and the items
            (:meth:`RecognitionHint.for_items`); None, or one that gives none: their list as
            the prompt.
        word: The word listened for: "done", or "next" once Say it again ran out of tries.
        word_too: The word moves on even when the card has items ("“done” moves on too").
        items: The answers of the note's items that move on (``()``: only the word).
        item_language: The items' own language (:meth:`items_language`).
        said_item: Which of :attr:`items` a transcript said (None: none); set with them.
        recheck: What a written take becomes once checked against the item it fits best
            (``(heard, audio, language)``: the card's Acoustic check); None: it stays.
        item_fields: The names of the fields :attr:`items` came from, in order.
        listed: Each field's own answers, to name only fields with something left to say.
        hide: "Hide": the blocks of :attr:`item_fields` the card template
            marks fold while the back waits for an item.
        hide_ms: How long they stay folded before they show by themselves.
        aloud: What the back says aloud about the items.
        over_audio: "Answer while the card's audio plays".
        next_ms: "Wait before the next card".
        tries: "Tries at most": words naming no item before the answer is given (0: no
            limit).
    """

    enabled: bool = False
    hands_free: bool = True
    settle_ms: int = 1000
    endpointing: Endpointing = _TAKE
    idle_ms: int = 300_000
    biased: bool = True
    own_hint: Optional[Callable[[HintCard], Optional[RecognitionHint]]] = field(
        default=None, compare=False, repr=False
    )
    word: str = DONE
    word_too: bool = True
    items: tuple[str, ...] = ()
    item_language: str = ""
    said_item: Optional[Callable[[str], Optional[str]]] = field(
        default=None, compare=False, repr=False
    )
    recheck: Optional[Callable[[Transcript, bytes, str], Transcript]] = field(
        default=None, compare=False, repr=False
    )
    item_fields: tuple[str, ...] = ()
    listed: Mapping[str, Sequence[str]] = field(
        default_factory=dict, compare=False, repr=False
    )
    hide: bool = False
    hide_ms: int = 0
    aloud: AloudSetup = field(default_factory=AloudSetup)
    tries: int = 3
    over_audio: bool = False
    next_ms: int = 0

    @classmethod
    def of(cls, settings: Any) -> DoneSetup:
        """The setup ``settings`` ask for (Voice Answer's, as one card reads them)."""
        return cls(
            enabled=bool(settings.done_enabled),
            hands_free=str(settings.done_mode) == AUTO,
            settle_ms=_ms(settings.done_listen_after_seconds),
            next_ms=_ms(settings.done_next_after_seconds),
            endpointing=Endpointing(
                start_timeout_ms=REARM_MS,
                end_silence_ms=_ms(settings.done_end_silence_seconds),
                max_speech_ms=TAKE_MS,
                sensitivity=str(settings.done_sensitivity),
                # The card's own way to tell a voice from noise, as its question's listen.
                noise=NoiseHandling.from_settings(settings),
            ),
            idle_ms=_ms(float(settings.done_idle_minutes) * 60),
            biased=HintStrength.of(settings.hint_strength) in PROMPTED,
            word_too=settings.done_word_too is not False,
            hide=settings.done_hide_items is True,
            hide_ms=_ms(settings.done_hide_seconds),
            aloud=AloudSetup.of(settings),
            tries=max(0, int(settings.done_tries)),
            over_audio=settings.done_over_audio is True,
        )

    def saying(self, word: str) -> DoneSetup:
        """This setup, listening for ``word`` instead (its items kept)."""
        return replace(self, word=word)

    def with_items(
        self,
        items: tuple[str, ...],
        language: str,
        said_item: Callable[[str], Optional[str]],
        fields: tuple[str, ...] = (),
        recheck: Optional[Callable[[Transcript, bytes, str], Transcript]] = None,
        listed: Optional[Mapping[str, Sequence[str]]] = None,
    ) -> DoneSetup:
        """This setup, moving on as well when a take says one of ``items`` (``said_item``
        says which), heard in ``language``, read from the fields named ``fields``, each
        spoken take checked against the item it fits best by ``recheck``; itself when there
        are none."""
        if not items:
            return self
        return replace(
            self,
            items=tuple(items),
            item_language=language,
            said_item=said_item,
            item_fields=tuple(fields),
            listed=listed or {},
            recheck=recheck,
        )

    def without(self, item: str) -> DoneSetup:
        """This setup without ``item``, said already in the round before (kept when it is the
        only one)."""
        kept = tuple(e for e in self.items if e.casefold() != item.casefold())
        return replace(self, items=kept) if kept else self

    @staticmethod
    def items_language(items: Sequence[str], card_language: str) -> str:
        """The language ``items`` are in: guessed from them (English or Vietnamese), the
        card's answer language when the guess agrees with it (``en-GB`` kept) or when the card
        is in a language the guess cannot tell."""
        base = _base(card_language)
        if card_language and base not in _GUESSED:
            return card_language
        guess = LanguageGuess.of(" ".join(items), fallback=base or DONE_LANGUAGE)
        return card_language if guess == base else guess

    @property
    def asking(self) -> str:
        """What is said aloud once on a back, before its first listen, with "Ask for an
        item aloud" on a card with items: "Say a synonym, or an antonym, or done, to move on"
        (``""``: nothing).
        """
        if not self.aloud.asks or not self.items:
            return ""
        word = self.word if self.accepts_word else ""
        return ItemPrompt(self.asked_fields, word).text

    @property
    def asked_fields(self) -> tuple[str, ...]:
        """The :attr:`item_fields` with an item still to say (:meth:`without` takes one out)."""
        left = {item.casefold() for item in self.items}
        return tuple(
            name
            for name in self.item_fields
            if name not in self.listed
            or any(item.casefold() in left for item in self.listed[name])
        )

    @property
    def accepts_word(self) -> bool:
        """Whether :attr:`word` moves on: always without items, with them while
        :attr:`word_too` is on, and always "next" (the tries ran out)."""
        return not self.items or self.word_too or self.word == NEXT

    @property
    def hint(self) -> RecognitionHint:
        """What the speech model is told: the word it accepts, then the items, while
        :attr:`biased`, else nothing (the word first: a long list is cut at its end), heard
        the card's level's own way when it has one (:attr:`own_hint`)."""
        expected = (self.word, *self.items) if self.accepts_word else self.items
        card = HintCard(expected="\n".join(expected), language=self.language)
        if not self.biased:
            return NoHint(card)
        own = self.own_hint(card) if self.own_hint is not None else None
        return own or AnswerHint(card)

    @property
    def language(self) -> str:
        """What a take is heard in: English with no items (only the word "done" is listened
        for); the items' own language when it is English too, or the word is not accepted;
        else ``""``, so the provider detects which of the two was said."""
        if not self.items:
            return DONE_LANGUAGE
        if not self.accepts_word or _base(self.item_language) == DONE_LANGUAGE:
            return self.item_language
        return ""

    def hear(self, stt: STTProvider, audio: bytes) -> Transcript:
        """A spoken take written down with :attr:`hint`, then, unless it says the word,
        checked against the item it fits best (:attr:`recheck`). Blocking: off the Qt
        thread."""
        heard = self.hint.transcribe(stt, audio, language=self.language).transcript
        if self.recheck is None or not self.items:
            return heard
        if self.accepts_word and DoneWord.heard_in(heard.text, self.word):
            return heard
        return self.recheck(heard, audio, self.item_language)

    def prompt(self, shortcut: str) -> tuple[str, str]:
        """The 🎤's words while it listens for "done" (or the items), and its title."""
        if self.items:
            label = t("Say an item…", "Hãy nói một mục…")
        else:
            label = t("Say “{word}”…", "Hãy nói “{word}”…", word=self.word)
        return label, t(
            "{line} {shortcut}: check now.",
            "{line} {shortcut}: kiểm tra ngay.",
            line=self.move_on_line(),
            shortcut=shortcut,
        )

    def typing_prompt(self) -> tuple[str, str]:
        """The typing bar's words (the 🎤's label while it waits too) and its title, when the
        items are typed (TODO 78)."""
        if self.items:
            label = t("Type an item…", "Hãy gõ một mục…")
        else:
            label = t("Type “{word}”…", "Hãy gõ “{word}”…", word=self.word)
        return label, t(
            "Enter, or the key set in Shortcuts, checks what you typed. Esc gives the keys "
            "back to Anki.",
            "Enter, hoặc phím đặt trong Shortcuts, kiểm tra những gì bạn gõ. Esc trả các "
            "phím lại cho Anki.",
        )

    def closest(self, text: str) -> str:
        """What a typed ``text`` is shown against: the item (or the word, while it is
        accepted) nearest to it by edit distance, case aside; the first on a tie (``""``:
        nothing to compare with)."""
        candidates = [*self.items, *([self.word] if self.accepts_word else [])]
        typed = text.strip().casefold()
        return max(
            candidates,
            key=lambda each: levenshtein_ratio(typed, each.casefold()),
            default="",
        )

    def marked(self, text: str) -> tuple[tuple[str, bool], ...]:
        """Each word of the typed list ``text``, and whether it is an item (empty: no list, or
        one item with a comma in it)."""
        said = pieces(text)
        if len(said) < 2 or self._spelt(text):
            return ()
        return tuple((each, bool(self._spelt(each))) for each in said)

    def _spelt(self, typed: str) -> str:
        """The item ``typed`` letter for letter (``""``: none)."""
        return next((item for item in self.items if same_spelling(typed, item)), "")

    def typed(self, text: str, shown: str) -> Outcome:
        """What ``text`` typed in the bar comes to. Nothing was misheard, so an item (or
        :attr:`word`) has to be spelt right, whatever Answer match and other forms allow a voice. A
        list moves on when at least half of it is right, one of those at random read back.
        """
        if self.accepts_word and same_spelling(text, self.word):
            return Outcome(move_on=True)
        said = pieces(text)
        whole = self._spelt(text)
        right = [whole] if whole else [i for i in map(self._spelt, said) if i]
        if whole or (right and 2 * len(right) >= len(said)):
            return Outcome(move_on=True, item=random.choice(right))
        return self._missed(text, shown)

    def _one_of(self, text: str, item: str) -> str:
        """The item read back for ``text``, which said ``item``: one at random of those a list
        says, never one taken out (``without``) while another is there."""
        assert self.said_item is not None  # it said ``item``
        said = pieces(text)
        listed = [self.said_item(each) for each in said] if len(said) > 1 else []
        named = [each for each in listed if each is not None and each in self.items]
        return random.choice(named) if named else item

    def move_on_line(self) -> str:
        """How the learner moves on: say :attr:`word`, one of the items, or either."""
        if not self.items:
            return t(
                "Say “{word}” to move on.",
                "Hãy nói “{word}” để qua thẻ.",
                word=self.word,
            )
        if self.accepts_word:
            return t(
                "Say one of: {items}, or “{word}”, to move on.",
                "Hãy nói một trong: {items}, hoặc “{word}”, để qua thẻ.",
                items=self._named(),
                word=self.word,
            )
        return t(
            "Say one of: {items}, to move on.",
            "Hãy nói một trong: {items}, để qua thẻ.",
            items=self._named(),
        )

    def _named(self) -> str:
        """The items as the title names them, cut at a word to :data:`ITEMS_ROOM`."""
        joined = ", ".join(self.items)
        cut = fit(joined, ITEMS_ROOM)
        return joined if cut == joined else f"{cut}…"

    @property
    def short(self) -> bool:
        """Whether what moves on is short: the word, and items that are each a short answer
        (:func:`~omnia.plugins.reviewing.voice_answer.matching.checker.target_words`).
        """
        return all(target_words(item, self.item_language) for item in self.items)

    def accepts(self, text: str) -> bool:
        """Whether ``text`` moves on (the word, while accepted, or an item)."""
        return self.moving_on(text) is not None

    def moving_on(self, text: str) -> Optional[Outcome]:
        """How ``text`` moves on: saying :attr:`word` (while accepted), or one of
        :attr:`items` (named in ``Outcome.item``); None when it does not."""
        if self.accepts_word and DoneWord.heard_in(text, self.word):
            return Outcome(move_on=True)
        if text and self.items and self.said_item is not None:
            item = self.said_item(text)
            if item is not None:
                item = self._one_of(text, item)
            # One taken out (``without``) is still what the take said, but moves nothing on.
            if item is not None and item in self.items:
                logger.debug("voice_answer: the item %r moves on", item)
                return Outcome(move_on=True, item=item)
        return None

    def outcome(self, text: str, shown: str) -> Outcome:
        """:attr:`word` (while accepted) or one of :attr:`items` moves on; another says what
        was heard, and it listens again."""
        return self.moving_on(text) or self._missed(text, shown)

    def _missed(self, text: str, shown: str) -> Outcome:
        """``text`` moves nothing on: what was heard, and it is asked again."""
        if not text:
            return Outcome()
        if self.items:
            return Outcome(
                message=t(
                    "Not one of them — heard: “{text}”",
                    "Không phải mục nào — đã nghe: “{text}”",
                    text=shown,
                ),
                missed=True,
            )
        return Outcome(
            message=t(
                "Say “{word}” to go on — heard: “{text}”",
                "Hãy nói “{word}” để qua thẻ — đã nghe: “{text}”",
                word=self.word,
                text=shown,
            )
        )

    def after_misses(self, outcome: Outcome, misses: int) -> Outcome:
        """``outcome``, the ``misses``-th take on this back naming no item: once they reach
        :attr:`tries` (never with 0), the first item is the answer given and the card moves
        on, as after an item; any other outcome as it is."""
        if not (outcome.missed and self.items and self.tries and misses >= self.tries):
            return outcome
        item = self.items[0]
        logger.info("voice_answer: the tries at the items ran out: the answer is given")
        heard = outcome.message
        return Outcome(
            move_on=True,
            item=item,
            revealed=True,
            message=(
                t(
                    "{heard}. The answer is “{item}”.",
                    "{heard}. Đáp án là “{item}”.",
                    heard=heard,
                    item=item,
                )
                if heard
                else ""
            ),
        )


def _base(language: str) -> str:
    """``language``'s base code, lower-case (``en-GB`` → ``en``)."""
    return re.split(r"[-_]", language)[0].casefold()


def _ms(seconds: float) -> int:
    return max(0, round(float(seconds) * 1000))
