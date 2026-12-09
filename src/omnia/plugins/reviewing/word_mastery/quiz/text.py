"""The answer a learner must recall (:class:`AnswerText`), and the plain-text helpers the quiz shares."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

#: How many wrong options a multiple choice shows.
DISTRACTOR_COUNT = 3


#: An answer of at least this many words is a sentence: its distractors are compared by word
#: count rather than by first letter, and its options are stacked one per line.
SENTENCE_WORDS = 4


# In a SPOKEN answer, ";" and " / " separate spellings only when every part is this short: in
# a sentence ("I listened first; then I proposed a fix") they are punctuation, not alternatives.
# A typed answer keeps splitting at them whatever the length ("come to terms with it; accept").
_VARIANT_MAX_WORDS = 4


# A sentence's distractors match its word count within this share.
SENTENCE_WORDS_SLACK = 0.3


# Separators between the accepted spellings of one answer: "colour; color", "big / large".
# Never a comma: "Yes, please" and "1,000" are ONE answer, and accepting "yes" or "1" for them
# would grade a wrong answer Good.
_VARIANT_SPLIT = re.compile(r";|\s/\s")


# The separators a written list of options may use: "a || b || c", or one per line.
PIPE_SPLIT = re.compile(r"\s*\|\|\s*")


# Typographic apostrophes are read as the plain one everywhere.
APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'"})


# A word, apostrophes inside it included: "don't", "l'homme", "rock'n'roll".
TOKEN = re.compile(r"\w+(?:'\w+)*", re.UNICODE)


SPACES = re.compile(r"\s+")


# Anything but a letter, a digit or a space (``\w`` minus the underscore): punctuation.
_NOT_A_LETTER = re.compile(r"[^\w\s]|_", re.UNICODE)


# What may stand between two words of a multi-word answer found inside a hint: spaces or a
# hyphen ("give-up" is still "give up"), nothing else (a comma ends the phrase).
JOINER = re.compile(r"[\s\-]*")


_MASK = "_"


def seeded_order(items: Iterable[str], seed: str) -> list[str]:
    """``items`` in a pseudo-random order that depends only on ``seed`` and the items.

    ``hashlib``, not ``hash()``: Python salts ``hash`` per process, and the order must be the
    same after a restart (the card is redrawn when the learner comes back to it).
    """
    return sorted(
        items, key=lambda item: hashlib.sha1(f"{seed}\x1f{item}".encode()).hexdigest()
    )


def normalize(text: str) -> str:
    """``text`` as compared: case-folded, accents kept, punctuation dropped, spaces collapsed.

    Accents are KEPT (``café`` is not ``cafe``): in Vietnamese or French an accent is a
    different word. Punctuation is dropped so "give up!" and "give up" are the same answer, and
    an apostrophe is removed rather than spaced, so "don't" stays one word ("dont").
    """
    folded = unicodedata.normalize("NFC", text).translate(APOSTROPHES).casefold()
    letters = _NOT_A_LETTER.sub(" ", folded.replace("'", ""))
    return SPACES.sub(" ", letters).strip()


def word_count(text: str) -> int:
    """How many words ``text`` has, as compared (punctuation is not a word)."""
    return len(normalize(text).split())


def is_sentence(text: str) -> bool:
    """``text`` is sentence-long (:data:`SENTENCE_WORDS` words or more)."""
    return word_count(text) >= SENTENCE_WORDS


def _variants(text: str, *, split_long: bool) -> list[str]:
    """``text``'s spellings: its parts at ``;`` / `` / ``, else ``[text]``.

    Without ``split_long``, the parts count only when every one is at most
    :data:`_VARIANT_MAX_WORDS` words.
    """
    parts = _VARIANT_SPLIT.split(text)
    if len(parts) > 1 and (
        split_long or all(word_count(p) <= _VARIANT_MAX_WORDS for p in parts)
    ):
        return parts
    return [text]


def letters_hint(text: str, *, hide_single: bool = False) -> str:
    """Every word of ``text`` reduced to its first letter, the rest of its letters underscored.

    Apostrophes and hyphens stay where they are: ``don't`` → ``d__'_``. With ``hide_single``
    a one-character word is masked whole (``5`` → ``_``): its first letter IS the word.
    """

    def hint(match: re.Match[str]) -> str:
        word = match.group(0)
        if hide_single and len(word) == 1:
            return _MASK
        return word[0] + "".join(c if c == "'" else _MASK for c in word[1:])

    return TOKEN.sub(hint, text.translate(APOSTROPHES))


@dataclass(frozen=True)
class AnswerText:
    """The answer a learner must recall, as plain text.

    Attributes:
        text: The answer field's plain text (``"give up"``, ``"colour; color"``).
        split_long: ``;`` and a spaced slash separate spellings however long the parts are
            (a typed answer). False for a spoken answer, whose sentences use them as
            punctuation: there the parts are spellings only when each is at most
            :data:`_VARIANT_MAX_WORDS` words.
    """

    text: str
    split_long: bool = True

    @property
    def shown(self) -> str:
        """The answer as displayed: the text with its spacing tidied."""
        return SPACES.sub(" ", self.text).strip()

    @property
    def is_empty(self) -> bool:
        """Nothing to recall: the field is empty (or held only markup)."""
        return not normalize(self.text)

    def accepted(self) -> frozenset[str]:
        """Every normalised string that counts as this answer.

        The whole answer, and each part of it separated by ``;`` or a spaced slash: a field
        holding "colour; color" accepts either spelling, and the whole string too. A comma
        does NOT separate spellings (see :data:`_VARIANT_SPLIT`); in a spoken answer neither
        does a ``;`` inside a sentence (see :attr:`split_long`).
        """
        parts = [self.text, *_variants(self.text, split_long=self.split_long)]
        return frozenset(p for p in (normalize(part) for part in parts) if p)

    def matches(self, typed: str) -> bool:
        """``typed`` is this answer, ignoring case, spacing and punctuation."""
        attempt = normalize(typed)
        return bool(attempt) and attempt in self.accepted()

    @property
    def first_spelling(self) -> str:
        """The first accepted spelling, as shown: the one a hint is drawn from.

        A hint for "colour; color" spelling out both would give the answer away.
        """
        return _variants(self.shown, split_long=self.split_long)[0].strip()

    def letter_cue(self) -> str:
        """The automatic hint: each word's first letter, the rest as underscores.

        ``give up`` → ``g___ u_``. Only the first accepted spelling is hinted.
        """
        return SPACES.sub(" ", letters_hint(self.first_spelling)).strip()
