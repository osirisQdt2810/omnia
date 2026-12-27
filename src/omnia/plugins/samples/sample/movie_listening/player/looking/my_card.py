"""A word found on a card the learner studies already (:class:`MyCard`, pure).

Word Lookup answers with every note that holds the word somewhere. What a line of a film needs is
the note that is *about* the word: its title, or one short field, is the word itself.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

from omnia.core.language.notes import word_variants
from omnia.plugins.samples.sample.movie_listening.player.looking.meaning import (
    ENGLISH,
)


@dataclass(frozen=True)
class MyCard:
    """The learner's own card for a word.

    Attributes:
        word: What the card is about.
        meaning: What it says the word means.
        source: Its note type.
        note_id: Its note.
    """

    word: str
    meaning: str
    source: str
    note_id: int

    #: The longest meaning shown.
    MOST: ClassVar[int] = 160
    _VIETNAMESE: ClassVar[re.Pattern[str]] = re.compile(
        r"vietnam|nghĩa|\(vi\)|\bvi\b", re.I
    )
    _MEANING: ClassVar[re.Pattern[str]] = re.compile(
        r"mean|defin|translat|gloss|nghĩa", re.I
    )

    @classmethod
    def of(cls, found: Mapping[str, Any], word: str, language: str) -> Optional[MyCard]:
        """The first card of Word Lookup's answer that is about ``word`` and says what it
        means, in ``language`` where it has both; None: there is none."""
        forms = {form.lower() for form in word_variants(word)} | {word.lower()}
        for card in found.get("cards") or ():
            fields = [
                (str(f.get("name") or ""), str(f.get("text") or "").strip())
                for f in card.get("fields") or ()
                if f.get("kind") == "text"
            ]
            title = str(card.get("title") or "").strip()
            about = next(
                (
                    text
                    for text in (title, *(text for _name, text in fields))
                    if text.lower() in forms
                ),
                "",
            )
            meaning = cls._meaning(fields, language) if about else ""
            if meaning:
                return cls(
                    about,
                    meaning,
                    str(card.get("note_type") or ""),
                    int(card.get("note_id") or 0),
                )
        return None

    @classmethod
    def _meaning(cls, fields: list[tuple[str, str]], language: str) -> str:
        said = [(name, text) for name, text in fields if text]
        own = [t for name, t in said if cls._VIETNAMESE.search(name)]
        other = [
            t
            for name, t in said
            if cls._MEANING.search(name) and not cls._VIETNAMESE.search(name)
        ]
        first = [*other, *own] if language == ENGLISH else [*own, *other]
        text = first[0] if first else ""
        return text if len(text) <= cls.MOST else text[: cls.MOST - 1].rstrip() + "…"

    def payload(self) -> dict[str, Any]:
        """For the page."""
        return {"word": self.word, "meaning": self.meaning, "source": self.source}
