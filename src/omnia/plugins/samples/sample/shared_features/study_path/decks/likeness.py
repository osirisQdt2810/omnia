"""How well a deck's name spells a topic tag's segment: :class:`NameLikeness`.

Pure: no ``aqt``/``anki`` import.

A tag is written short and a deck is named for a reader, so the two rarely read the same:
``classic-ds`` is the deck ``01 Data Structures (Classic)``, ``observability-ops`` is
``08 Observability and operations``. Both are cut into words (the number in front, case and
small words like *and* dropped). Each word of the tag must be found in the deck's name:

- the same word, or one the start of the other, three letters at least (``api`` -> *apis*);
- else a short form of one word: its first letter, then more of its letters in order, three
  letters at least (``ops`` -> *operations*, ``mgmt`` -> *management*);
- or the starts of two or more words in a row (``ds`` -> *Data Structures*, ``datastructs``
  too).

A tag with a word the name does not spell scores 0. One that is fully spelled scores more than
a half, and more again the more of the deck's name it uses: ``ds`` likes ``Data Structures``
(two of two words) better than ``Data Structures (Classic)`` (two of three).
"""

from __future__ import annotations

from typing import Optional

from omnia.plugins.samples.sample.shared_features.study_path.decks.layout import slug

#: Words a deck name carries that say nothing of its topic.
_SMALL_WORDS = frozenset(
    {"a", "an", "and", "for", "in", "of", "on", "the", "to", "with"}
)
#: The shortest word start that counts as the word.
_MIN_START = 3


class NameLikeness:
    """Scores a topic segment against a deck's own name (one segment each)."""

    @staticmethod
    def words(name: str) -> list[str]:
        """A name's words, as matched (``01 Networking and APIs`` -> networking, apis)."""
        return [w for w in slug(name).split("-") if w and w not in _SMALL_WORDS]

    def score(self, topic: str, deck: str) -> float:
        """0 when the deck's name misses a word of the topic, else in (0.5, 1]."""
        wanted, offered = self.words(topic), self.words(deck)
        if not wanted or not offered:
            return 0.0
        used = [False] * len(offered)
        for word in wanted:
            if not (
                self._one_word(word, offered, used)
                or self._initials(word, offered, used)
            ):
                return 0.0
        return 0.5 + 0.5 * sum(used) / len(offered)

    def _one_word(self, word: str, offered: list[str], used: list[bool]) -> bool:
        """Claim the first free deck word that is ``word`` or starts it (or it starts), else
        the first one ``word`` is a short form of."""
        for alike in (self._same_start, self._short_form):
            for index, other in enumerate(offered):
                if not used[index] and alike(word, other):
                    used[index] = True
                    return True
        return False

    @staticmethod
    def _same_start(word: str, other: str) -> bool:
        """``word`` is ``other``, or one starts the other (three letters at least)."""
        short = min(len(word), len(other))
        return word == other or (short >= _MIN_START and word[:short] == other[:short])

    @staticmethod
    def _short_form(word: str, other: str) -> bool:
        """``word`` is ``other``'s first letter, then more of its letters in order."""
        if len(word) < _MIN_START or word[0] != other[0]:
            return False
        letters = iter(other)
        return all(letter in letters for letter in word)

    def _initials(self, word: str, offered: list[str], used: list[bool]) -> bool:
        """Claim two or more free deck words in a row whose starts spell ``word``."""
        for start in range(len(offered)):
            end = self._spell(word, offered, used, start)
            if end is not None and end - start >= 2:
                for index in range(start, end):
                    used[index] = True
                return True
        return False

    def _spell(
        self, rest: str, offered: list[str], used: list[bool], at: int
    ) -> Optional[int]:
        """Where spelling ``rest`` from the starts of ``offered[at:]`` ends, or None."""
        if not rest:
            return at
        if at >= len(offered) or used[at]:
            return None
        other = offered[at]
        for length in range(min(len(other), len(rest)), 0, -1):
            if rest[:length] == other[:length]:
                end = self._spell(rest[length:], offered, used, at + 1)
                if end is not None:
                    return end
        return None
