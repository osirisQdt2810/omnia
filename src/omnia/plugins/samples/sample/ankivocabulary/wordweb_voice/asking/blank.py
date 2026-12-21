"""One blank of the wordweb card's front, as the page reports it: :class:`Blank` (pure).

The wordweb front shows up to three blanks, each with the first letter of the one word it takes:
the synonym (≈), the opposite (≠) and the word family's form (⟲, a sentence with a gap). Which
synonym and which opposite is drawn on the page (they rotate from review to review), so the
page says them once the card is drawn; Python never guesses them.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import html
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

#: The kinds, in the order they are asked (the page's ``data-slot`` names).
SYNONYM = "syn"
OPPOSITE = "ant"
FAMILY = "fam"
ORDER = (SYNONYM, OPPOSITE, FAMILY)
#: Each kind's sign, as the card draws it.
SIGNS = {SYNONYM: "≈", OPPOSITE: "≠", FAMILY: "⟲"}  # i18n: keep (symbols)

_TAG = re.compile(r"<[^>]+>")
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class Blank:
    """One blank: what it asks and the one word it takes.

    Attributes:
        kind: :data:`SYNONYM`, :data:`OPPOSITE` or :data:`FAMILY`.
        answer: The word, as the card shows it once answered.
    """

    kind: str
    answer: str

    @property
    def letter(self) -> str:
        """The first letter the blank shows (``""`` when the word has none)."""
        return next((c.lower() for c in self.answer if c.isalpha()), "")

    @property
    def sign(self) -> str:
        """The blank's sign on the card."""
        return SIGNS.get(self.kind, "")

    @classmethod
    def parse_all(cls, data: Mapping[str, Any]) -> tuple[Blank, ...]:
        """The blanks a page reported, in the order they are asked.

        ``data["blanks"]`` is ``[{"kind": "syn", "answer": "sturdy"}, …]``. An unknown kind,
        a blank with no word, and a second blank of one kind are left out: the report comes
        from template code, and a missing blank is simply not asked.
        """
        found: dict[str, Blank] = {}
        reported = data.get("blanks")
        for item in reported if isinstance(reported, list) else ():
            if not isinstance(item, Mapping):
                continue
            kind = str(item.get("kind", ""))
            answer = _plain(str(item.get("answer", "") or ""))
            if kind in ORDER and answer and kind not in found:
                found[kind] = cls(kind, answer)
        return tuple(found[kind] for kind in ORDER if kind in found)


def _plain(text: str) -> str:
    """``text`` without markup, entities decoded, spaces collapsed."""
    return _SPACES.sub(" ", html.unescape(_TAG.sub(" ", text))).strip()
