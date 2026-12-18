"""A spoken answer as clean tokens: hesitations, repair cues and stutters taken out (pure).

A beginner rarely says an answer in one go. The speech model writes down everything it heard,
so before a target is looked for, :class:`DisfluencyCleaner` reduces the transcript to the words
that could be an answer:

1. **normalised**: Unicode NFC, case-folded, punctuation dropped; in English, contractions are
   spelled out (``don't`` -> ``do not``, so the model's "do not" matches a card's "don't") and
   number words become digits (``twenty one`` -> ``21``, so "21" and "twenty-one" agree);
2. **fillers dropped**: ``uh``, ``um``, ``er``, ``erm``, ``hmm`` … carry nothing;
3. **repair cues dropped and counted**: ``sorry``, ``I mean``, ``no wait``, ``let me try
   again`` … announce a correction; each one found is a repair the strategies weigh;
4. **immediate repeats collapsed**: ``the the cat`` -> ``the cat`` (a stutter, not a try).
   Only within the same sentence: ``Hackstar. Hackstar. Hackstar.`` keeps all three — each
   full stop marks a separate attempt, not one word said twice in the same breath — so a
   matching strategy still counts every wrong try. Nor a word said twice as one: written with
   a hyphen (``pom-pom``), said twice in a row by the target itself, or making one of the
   target's words when written together (``pom pom`` for "pompom") is the answer, not a
   stutter.

A cue or a filler that is itself part of the target (a card whose answer is "I'm sorry") is
kept: the target's own words are ``protect``-ed.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
import unicodedata
from abc import ABC, abstractmethod
from collections.abc import Collection
from dataclasses import dataclass
from itertools import pairwise

from omnia.plugins.reviewing.voice_answer.matching.coverage import primary_language

_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?")
#: A word written twice with a hyphen between ("pom-pom"): one word, never a stutter.
_HYPHEN_REPEAT = re.compile(r"(?<![^\W_])([^\W_]+)-\1(?![^\W_])")
#: A sentence boundary: the repeat collapse never reaches across one (step 4 of the docstring).
_SENTENCE_END = re.compile(r"[.!?]+")

#: Hesitations, in English and Vietnamese.
FILLERS = frozenset(
    {"uh", "uhm", "um", "umm", "er", "erm", "ah", "hmm", "hm", "mm", "ờ", "ừm"}
)
#: Phrases that announce a correction, longest first so "let me try again" wins over "try
#: again".
REPAIR_CUES: tuple[tuple[str, ...], ...] = (
    ("let", "me", "try", "again"),
    ("let", "me", "try"),
    ("scratch", "that"),
    ("try", "again"),
    ("no", "wait"),
    ("i", "mean"),
    ("i", "meant"),
    ("sorry",),
    ("wait",),
)
#: English contractions spelled out. ``'s`` is only a verb after these words; elsewhere it is a
#: possessive, and only its apostrophe goes ("john's" -> "johns").
_IS_AFTER = frozenset(
    {"it", "that", "what", "he", "she", "there", "here", "who", "where", "how"}
)
_WHOLE = {"can't": "can not", "won't": "will not", "shan't": "shall not"}
_SUFFIXES = (
    ("n't", " not"),
    ("'re", " are"),
    ("'ve", " have"),
    ("'ll", " will"),
    ("'m", " am"),
    ("'d", " would"),
)
_UNITS = {
    word: str(value)
    for value, word in enumerate(
        [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
        ]
    )
}
_TENS = {
    word: str(10 * value)
    for value, word in enumerate(
        ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"],
        start=2,
    )
}


@dataclass(frozen=True)
class CleanedTranscript:
    """A transcript reduced to answer words.

    Attributes:
        tokens: The words left, in the order said.
        repairs: How many repair cues ("sorry", "I mean" …) were taken out.
    """

    tokens: tuple[str, ...] = ()
    repairs: int = 0


class TokenCleaner(ABC):
    """Turns a text into the tokens a matching strategy compares (one shared interface)."""

    @abstractmethod
    def clean(self, text: str, *, protect: Collection[str] = ()) -> CleanedTranscript:
        """``text`` as tokens; words in ``protect`` (the target's own, in its order when it
        is a list or a tuple) are never dropped, nor a repeat of one the target repeats.
        """


class DisfluencyCleaner(TokenCleaner):
    """The cleaner described in the module docstring.

    Args:
        language: The answer's language code; ``""`` or ``en`` turns the English rules
            (contractions, number words) on. Fillers and cues are dropped in every language.
    """

    def __init__(self, language: str = "") -> None:
        self._english = primary_language(language) in ("", "en")

    def clean(self, text: str, *, protect: Collection[str] = ()) -> CleanedTranscript:
        """See the module docstring for the four steps."""
        kept = frozenset(protect)
        # Repeats that are one word said twice ("pom-pom"): hyphenated in the text, or the
        # target's own (an ordered ``protect`` says which).
        listed = list(protect) if isinstance(protect, (list, tuple)) else []
        doubled = {word for word, after in pairwise(listed) if word == after}
        doubled |= set(_HYPHEN_REPEAT.findall((text or "").casefold()))
        tagged = [
            (word, sentence)
            for sentence, chunk in enumerate(_SENTENCE_END.split(text or ""))
            for word in self.words(chunk)
        ]
        tagged = [pair for pair in tagged if pair[0] not in FILLERS or pair[0] in kept]
        tagged, repairs = self._drop_cues(tagged, kept)
        collapsed = [
            word
            for at, (word, _) in enumerate(tagged)
            if at == 0
            or tagged[at] != tagged[at - 1]
            or word in doubled
            or word + word in kept
        ]
        return CleanedTranscript(tuple(collapsed), repairs)

    def words(self, text: str) -> list[str]:
        """``text`` normalised into words (step 1 only)."""
        folded = unicodedata.normalize("NFC", text or "").casefold()
        raw = _WORD.findall(folded.replace("’", "'"))
        if not self._english:
            return [part for word in raw for part in word.split("'") if part]
        spelled = [part for word in raw for part in self._spell_out(word).split()]
        return self._numbers(spelled)

    @staticmethod
    def _spell_out(word: str) -> str:
        if word in _WHOLE:
            return _WHOLE[word]
        for suffix, replacement in _SUFFIXES:
            if word.endswith(suffix):
                return word[: -len(suffix)] + replacement
        if word.endswith("'s") and word[:-2] in _IS_AFTER:
            return word[:-2] + " is"
        if word == "let's":
            return "let us"
        return word.replace("'", "")

    @staticmethod
    def _numbers(words: list[str]) -> list[str]:
        """Number words as digits; a tens word followed by a unit is one number."""
        out: list[str] = []
        for word in words:
            unit = _UNITS.get(word)
            if unit is not None and len(unit) == 1 and out and out[-1] in _TENS_DIGITS:
                out[-1] = str(int(out[-1]) + int(unit))
                continue
            out.append(unit or _TENS.get(word) or word)
        return out

    @staticmethod
    def _drop_cues(
        tagged: list[tuple[str, int]], kept: frozenset[str]
    ) -> tuple[list[tuple[str, int]], int]:
        words = [word for word, _ in tagged]
        out: list[tuple[str, int]] = []
        repairs = 0
        at = 0
        while at < len(tagged):
            cue = next(
                (
                    c
                    for c in REPAIR_CUES
                    if tuple(words[at : at + len(c)]) == c
                    and not all(word in kept for word in c)
                ),
                None,
            )
            if cue is None:
                out.append(tagged[at])
                at += 1
            else:
                repairs += 1
                at += len(cue)
        return out, repairs


#: The digits a tens word becomes ("20" … "90"), which a following unit may join.
_TENS_DIGITS = frozenset(_TENS.values())
