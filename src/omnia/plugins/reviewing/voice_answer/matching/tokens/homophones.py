"""English words that sound the same but are spelled differently (pure).

Double Metaphone lifts two words that sound alike only when their shared code is long enough
(:data:`~.similarity.MIN_CODE` consonant sounds), so short homophones ("there" / "their",
"time" / "thyme", "site" / "sight") stay at their spelling ratio. Lowering the code length
would also match "fill" and "fell", so the common short groups are listed instead:
:class:`Homophones` says whether two words are one of them, and the scorer gives such a pair
the score of two forms of one word.

Words are compared as the cleaner writes them: lower case, apostrophes dropped ("they're" is
listed as "theyre", the form a transcript without the apostrophe gives; one with it is spelled
out into two words, "they are", and is not a single word to compare).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable

#: The groups, lower case. Each word belongs to one group.
GROUPS: tuple[tuple[str, ...], ...] = (
    ("there", "their", "they're"),
    ("to", "too", "two"),
    ("your", "you're"),
    ("its", "it's"),
    ("by", "buy", "bye"),
    ("no", "know"),
    ("not", "knot"),
    ("new", "knew"),
    ("right", "write", "rite"),
    ("time", "thyme"),
    ("site", "sight", "cite"),
    ("sea", "see"),
    ("be", "bee"),
    ("for", "four", "fore"),
    ("one", "won"),
    ("son", "sun"),
    ("hear", "here"),
    ("meet", "meat"),
    ("week", "weak"),
    ("which", "witch"),
    ("whole", "hole"),
    ("hour", "our"),
    ("flour", "flower"),
    ("peace", "piece"),
    ("plain", "plane"),
    ("rain", "reign", "rein"),
    ("road", "rode"),
    ("sail", "sale"),
    ("tail", "tale"),
    ("wait", "weight"),
    ("way", "weigh"),
    ("would", "wood"),
    ("knight", "night"),
    ("mail", "male"),
    ("pair", "pear"),
    ("brake", "break"),
    ("steal", "steel"),
    ("threw", "through"),
    ("allowed", "aloud"),
    ("bare", "bear"),
    ("lead", "led"),
    ("past", "passed"),
    ("principal", "principle"),
    ("stationary", "stationery"),
    ("weather", "whether"),
    ("ate", "eight"),
    ("blew", "blue"),
    ("cell", "sell"),
    ("dear", "deer"),
    ("die", "dye"),
    ("fair", "fare"),
    ("flew", "flu"),
    ("grate", "great"),
    ("heal", "heel"),
    ("hi", "high"),
    ("hire", "higher"),
    ("idle", "idol"),
    ("in", "inn"),
    ("knows", "nose"),
    ("made", "maid"),
    ("missed", "mist"),
    ("morning", "mourning"),
    ("pale", "pail"),
    ("poor", "pour", "pore"),
    ("red", "read"),
    ("role", "roll"),
    ("scene", "seen"),
    ("so", "sew", "sow"),
    ("some", "sum"),
    ("stair", "stare"),
    ("tide", "tied"),
    ("toe", "tow"),
    ("waist", "waste"),
    ("ware", "wear", "where"),
    ("whose", "who's"),
)


class Homophones:
    """Which listed words sound the same.

    Args:
        groups: The groups of words that sound alike (default: :data:`GROUPS`); a word in
            several groups belongs to all of them.
    """

    def __init__(self, groups: Iterable[Iterable[str]] = GROUPS) -> None:
        self._groups: dict[str, set[int]] = {}
        for index, group in enumerate(groups):
            for word in group:
                self._groups.setdefault(self._key(word), set()).add(index)

    def alike(self, a: str, b: str) -> bool:
        """Whether ``a`` and ``b`` are two different words of one group."""
        first, second = self._key(a), self._key(b)
        if first == second:
            return False
        return bool(self._groups.get(first, set()) & self._groups.get(second, set()))

    @staticmethod
    def _key(word: str) -> str:
        return word.casefold().replace("'", "").replace("’", "")
