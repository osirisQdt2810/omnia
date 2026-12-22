"""The answer a learner must recall (:class:`AnswerText`), and the plain-text helpers the quiz shares."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from dataclasses import dataclass

from omnia.core.language.notes.items.splitting import AutoSplitter
from omnia.core.language.notes.text import APOSTROPHES, normalize, strip_markup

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


#: How the items of an answer field that lists several (``a || b``, an HTML list) are shown on
#: one line: in its hint, as a choice's option, as the answer a wrong pick is shown.
ITEM_GAP = " · "


# What makes a field value more than plain text: markup, an entity, a media/AV tag, a cloze, or
# an invisible formatting character. A value with none of these is its own plain text.
_MARKUP = re.compile(r"[<&\[{\u00ad\u200b-\u200d\u2060\ufeff]")


# A word, apostrophes inside it included: "don't", "l'homme", "rock'n'roll".
TOKEN = re.compile(r"\w+(?:'\w+)*", re.UNICODE)


SPACES = re.compile(r"\s+")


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


def plain_line(value: str) -> str:
    """A field's stored ``value`` as one line of plain text.

    :func:`strip_markup` only when it has markup: most answer fields are plain words, and a
    choice's pool reads every note of a note type, maybe on the main thread; skipping the markup
    pass for them is most of that time.
    """
    if _MARKUP.search(value):
        return strip_markup(value, keep_line_breaks=False)
    return " ".join(value.split())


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

    An answer field that lists several items (``pay off || in the long run``, an HTML list) is
    ONE answer made of them (:meth:`of_field`): shown with its items apart
    (``pay off · in the long run``, :data:`ITEM_GAP`), hinted item by item, never with the
    field's own ``||``.

    Attributes:
        text: The answer field's plain text (``"give up"``, ``"colour; color"``).
        split_long: ``;`` and a spaced slash separate spellings however long the parts are
            (a typed answer). False for a spoken answer, whose sentences use them as
            punctuation: there the parts are spellings only when each is at most
            :data:`_VARIANT_MAX_WORDS` words.
        items: The items of an answer field that lists several, as plain text (``text`` is
            them joined by :data:`ITEM_GAP`); ``()`` for an answer that is one item.
    """

    text: str
    split_long: bool = True
    items: tuple[str, ...] = ()

    @classmethod
    def of_field(cls, value: str) -> AnswerText:
        """The answer an answer field's stored ``value`` holds.

        Only the two marks nobody writes inside one answer make it a list of items, ``||`` and
        an HTML list (:meth:`~omnia.core.language.notes.items.splitting.AutoSplitter.listed`):
        a comma or a ``;`` stays part of the answer ("Yes, please", "colour; color").
        """
        items = tuple(AutoSplitter.listed(value or ""))
        if len(items) > 1:
            return cls(ITEM_GAP.join(items), items=items)
        return cls(items[0] if items else plain_line(value or ""))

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
        does a ``;`` inside a sentence (see :attr:`split_long`). An answer of items counts
        whole: one of its items is not the answer, and a ``;`` inside one is that item's.
        """
        variants = (
            () if self.items else _variants(self.text, split_long=self.split_long)
        )
        parts = [self.text, *variants]
        return frozenset(p for p in (normalize(part) for part in parts) if p)

    def matches(self, typed: str) -> bool:
        """``typed`` is this answer, ignoring case, spacing and punctuation."""
        attempt = normalize(typed)
        return bool(attempt) and attempt in self.accepted()

    @property
    def first_spelling(self) -> str:
        """The first accepted spelling, as shown: the one a hint is drawn from.

        A hint for "colour; color" spelling out both would give the answer away. An answer of
        items is hinted item by item: each item's first spelling, the items kept apart.
        """
        if self.items:
            return ITEM_GAP.join(self._first_of(item) for item in self.items)
        return self._first_of(self.shown)

    def _first_of(self, text: str) -> str:
        return _variants(text, split_long=self.split_long)[0].strip()

    def letter_cue(self) -> str:
        """The automatic hint: each word's first letter, the rest as underscores.

        ``give up`` → ``g___ u_``. Only the first accepted spelling is hinted.
        """
        return SPACES.sub(" ", letters_hint(self.first_spelling)).strip()
