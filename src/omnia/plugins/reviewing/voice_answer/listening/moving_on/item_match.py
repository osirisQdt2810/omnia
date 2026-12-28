"""Which item of "Fields whose items move on" a take said, judged as the card's own answer is
(:class:`ItemMatch`, TODO 88, pure).

An item goes through the same steps as the card's own answer, one item at a time:

1. the take is written down with the items and "done" as the speech model's bias (the "done"
   cue's hint, as before);
2. **the candidate**: what was written is judged against every item by the answer check's one
   judgement (:meth:`~...matching.checker.AnswerChecker.judge`: the answer said word for word,
   the card's Answer match, an item too long for it taken whole), and the item it fits best is
   the one judged. No phoneme model is involved: "Bang" picks "ban" among "ban, prohibit,
   forbid". Another form of an item is near it whatever "Reduce words to their stem" says:
   "disturbed" picks "disturb", and the setting decides only whether it is Correct;
3. **the single-answer check on that one item**: with Bias recognition at Acoustic check, the
   take's audio is weighed against that item exactly as the front's answer is
   (:meth:`~..recognition.acoustic.AcousticCheck.recheck`, the card's Scoring model and its
   "Accept when the answer is at least" ratio; no Scoring model, or a failing one, keeps what
   was written), then the same judgement of what it made of it decides. Correct: the card moves
   on; anything else: it was no item. Said "ban" and written "Bang", the sounds /b æ n/ fit "ban"
   and it moves on; said "bang", /ŋ/ keeps "Bang", which is no item.

**A list** ("attire, clothing, costume", typed or said) is judged word by word when it fits no
item as a whole: it moves on with its first right one, as long as at least half of its words are
items, so a string of guesses does not. The answer check alone takes a few extra words only,
which is right for the card's one answer and refused five synonyms typed at once.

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
from omnia.plugins.reviewing.voice_answer.matching.judging import CORRECT
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE, SoundRule
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    DisfluencyCleaner,
    FuzzyPhoneticScorer,
    pieces,
)

logger = get_logger("voice_answer")


@dataclass(frozen=True)
class ItemFit:
    """How well a transcript fits one item.

    Attributes:
        item: The item as the note lists it.
        right: The judgement is Correct.
        measured: The judgement's correctness, 0..1.
        alike: How alike the words are by the Word match scorer, 0..1: what ranks items the
            judgement scored alike (an exact strategy scores every miss 0).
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
    """The card's own answer check over the items that move on (see the module docstring).

    Args:
        items: The items, in the note's order.
        checker: The answer check, with the settings the card reads.
        language: The items' own language.
        stem: Whether another form of a word counts (the round's "Other forms of a word
            count", never the card's "Reduce words to their stem").
        word_match: The card's Word match, which the alike score is built for.
        sound_rule: How the card compares two words' sounds.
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
        word_match: float = 0.9,
        sound_rule: SoundRule = DEFAULT_RULE,
        acoustic: Callable[[str], Optional[AcousticCheck]] = lambda _item: None,
    ) -> None:
        self._items = tuple(items)
        self._checker = checker
        self._language = language
        self._stem = stem
        self._cleaner = DisfluencyCleaner(language)
        self._scorer = FuzzyPhoneticScorer(
            language, forms=True, accept=word_match, sound=sound_rule
        )
        self._acoustic = acoustic

    def candidate(self, text: str) -> Optional[ItemFit]:
        """The item ``text`` fits best (None: no items, nothing said, or nothing alike); of a
        list, its first right one when half of it or more is right."""
        if not text.strip() or not self._items:
            return None
        best = self._best(text)
        if not best.right:
            best = self._of_list(text) or best
        return best if best.right or best.measured or best.alike else None

    def said(self, text: str) -> Optional[str]:
        """The item ``text`` says: its candidate, when its judgement is Correct (None:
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

    def _of_list(self, text: str) -> Optional[ItemFit]:
        """The first right item of the list ``text`` (None: no list, or more than half of it
        is no item)."""
        said = pieces(text)
        if len(said) < 2:
            return None
        right = [fit for fit in map(self._best, said) if fit.right]
        return right[0] if right and 2 * len(right) >= len(said) else None

    def _best(self, text: str) -> ItemFit:
        """The best fit of ``text`` taken whole."""
        return max(
            (self._fit(text, item) for item in self._items), key=lambda f: f.rank
        )

    def _fit(self, text: str, item: str) -> ItemFit:
        alike = self._scorer.score_run(
            self._cleaner.words(item), self._cleaner.words(text)
        )
        answer = ModelAnswer(item, stem=self._stem)
        judgement = self._checker.judge(text, answer, self._language)
        return ItemFit(
            item, judgement.verdict == CORRECT, judgement.correctness or 0.0, alike
        )
