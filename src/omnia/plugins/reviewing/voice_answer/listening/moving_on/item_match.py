"""Which item of "Fields whose items move on" a take said, by the card's own Answer match
(:class:`ItemMatch`, TODO 88, pure).

An item goes through the same steps as the card's own answer, one item at a time:

1. the take is written down with the items and "done" as the speech model's bias (the "done"
   cue's hint, as before);
2. **the candidate**: what was written is matched against every item with the card's Answer
   match (its strategy and Word match; key-phrase coverage, each item one phrase, on a card
   whose answer has key phrases), and the item it fits best is the one judged. No phoneme model
   is involved: "Bang" picks "ban" among "ban, prohibit, forbid";
3. **the single-answer check on that one item**: with Bias recognition at Acoustic check, the
   take's audio is weighed against that item exactly as the front's answer is
   (:meth:`~..recognition.acoustic.AcousticCheck.recheck`, the card's Scoring model and its
   "Accept when the answer is at least" ratio; no Scoring model, or a failing one, keeps what
   was written), then the Answer match's verdict on what it made of it decides. Right: the card
   moves on; wrong: it was no item. Said "ban" and written "Bang", the sounds /b æ n/ fit "ban"
   and it moves on; said "bang", /ŋ/ keeps "Bang", which is no item.

Typed items have no audio: steps 2 and 3 run without the acoustic check. "done" is the "done"
cue's own word (:class:`~..answer_side.word.DoneWord`), checked before any item.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition import AcousticCheck
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    DisfluencyCleaner,
    FuzzyPhoneticScorer,
)

logger = get_logger("voice_answer")


@dataclass(frozen=True)
class ItemFit:
    """How well a transcript fits one item.

    Attributes:
        item: The item as the note lists it.
        right: The Answer match accepts it (the strategy, or the key phrase covered).
        measured: The Answer match's own score, 0..1 (the strategy's, or the phrase's share).
        alike: How alike the words are by the Word match scorer, 0..1: what ranks items the
            Answer match scored alike (an exact strategy scores every miss 0).
    """

    item: str
    right: bool
    measured: float
    alike: float

    @property
    def rank(self) -> tuple[bool, float, float]:
        """Its place among the items: right first, then the higher scores."""
        return self.right, self.measured, self.alike


class ItemMatch:
    """The card's own Answer match over the items that move on (see the module docstring).

    Args:
        items: The items, in the note's order.
        checker: The answer check, with the settings the card reads.
        language: The items' own language.
        stem: Whether another form of a word counts (the card's "Reduce words to their stem").
        key_phrases: The card's answer is judged by its key phrases: each item is judged as
            one key phrase.
        word_match: The card's Word match, which the alike score is built for.
        acoustic: The card's Acoustic check on one item (None: Bias recognition is not at
            Acoustic check).
    """

    def __init__(
        self,
        items: Sequence[str],
        checker: AnswerChecker,
        language: str = "",
        *,
        stem: bool = True,
        key_phrases: bool = False,
        word_match: float = 0.9,
        acoustic: Callable[[str], Optional[AcousticCheck]] = lambda _item: None,
    ) -> None:
        self._items = tuple(items)
        self._checker = checker
        self._language = language
        self._stem = stem
        self._key_phrases = key_phrases
        self._cleaner = DisfluencyCleaner(language)
        self._scorer = FuzzyPhoneticScorer(language, forms=stem, accept=word_match)
        self._acoustic = acoustic

    def candidate(self, text: str) -> Optional[ItemFit]:
        """The item ``text`` fits best (None: no items, nothing said, or nothing alike)."""
        if not text.strip() or not self._items:
            return None
        best = max(
            (self._fit(text, item) for item in self._items), key=lambda f: f.rank
        )
        return best if best.right or best.measured or best.alike else None

    def said(self, text: str) -> Optional[str]:
        """The item ``text`` says: its candidate, when the Answer match accepts it (None:
        none)."""
        best = self.candidate(text)
        return best.item if best is not None and best.right else None

    def recheck(self, heard: Transcript, audio: bytes, language: str) -> Transcript:
        """``heard`` after the card's Acoustic check on its candidate item, weighed on
        ``audio`` in ``language`` (blocking: off the Qt thread); ``heard`` itself when it
        already says an item, fits none, or the card does not check acoustically."""
        best = self.candidate(heard.text)
        if best is None or best.right:
            return heard
        check = self._acoustic(best.item)
        if check is None:
            return heard
        hearing = check.recheck(heard, audio, language=language)
        if hearing.note is not None:
            logger.info("voice_answer: the item %r: %s", best.item, hearing.note)
        return hearing.transcript

    def _fit(self, text: str, item: str) -> ItemFit:
        alike = self._scorer.score(self._words(item), self._words(text))
        if self._key_phrases:
            answer = ModelAnswer(item, (item,), stem=self._stem)
            report = self._checker.first(text, answer, self._language)
            phrase = (
                report.phrases[0] if report is not None and report.phrases else None
            )
            if phrase is None:
                return ItemFit(item, False, 0.0, alike)
            return ItemFit(item, phrase.covered, phrase.score, alike)
        result = self._checker.attempt(
            text, ModelAnswer(item, stem=self._stem), self._language
        )
        if result is None:
            return ItemFit(item, False, 0.0, alike)
        return ItemFit(item, result.accepted, result.score, alike)

    def _words(self, text: str) -> str:
        return " ".join(self._cleaner.words(text))
