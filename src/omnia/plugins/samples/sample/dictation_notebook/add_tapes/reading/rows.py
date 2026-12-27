"""The lines of a script, by their letters (:class:`LetteredRows`). Pure.

People letter them in every way: "(A)", "A.", "* D)", "8. A)". The right answer's star, the
question's number and a pronunciation written into a sentence are left out.
"""

from __future__ import annotations

import re
from typing import ClassVar

from omnia.core.language.notes.tables import FieldRows


class LetteredRows:
    """Reads a field that holds one lettered line a row."""

    _LETTERS: ClassVar[str] = "ABCDEFGH"
    _ROW: ClassVar[re.Pattern[str]] = re.compile(
        r"^[\s*•\-–]*\(?\s*([A-Ha-h])\s*[).:]\s*(.+)$"
    )
    #: The question's own number before its first line: "8. ", "1.) ", "10 A)".
    _NUMBER: ClassVar[re.Pattern[str]] = re.compile(
        r"^[\s*]*(?:\d+\s*[.)]+\s*|\d+\s+(?=[*(\s]*[A-H]\s*[).:]))"
    )
    #: "/ˈlæmp/" or "[ˈlæmp]": told from "open/closed" by a sign only a pronunciation has.
    _SPOKEN: ClassVar[re.Pattern[str]] = re.compile(
        r"\s*(?:/[^/|]*[ˈˌəɪʊɔæɑʌɛɜɒθðŋʃʒː][^/|]*/|\[[^\]|]*[ˈˌəɪʊɔæɑʌɛɜɒθðŋʃʒː][^\]|]*\])"
    )

    @classmethod
    def read(cls, field: str) -> dict[str, str]:
        """``{letter: line}``; empty when ``field`` does not hold at least two, from A on.

        A row without a letter goes on with the line above when it starts small, and is the next
        line, its letter lost, when it starts like a sentence.
        """
        read = (cls._NUMBER.sub("", row) for row in FieldRows.read(field))
        rows = [row for row in read if row]  # the question's number may stand alone
        if not rows or not any(map(cls._ROW.match, rows)):
            return {}
        found: dict[str, str] = {}
        for row in rows:
            match = cls._ROW.match(row)
            following = cls._LETTERS[len(found) : len(found) + 1]
            if match and match[1].upper() == following:
                found[following] = match[2]
            elif match or not (found or row[0].isupper()):
                return {}
            elif row[0].islower():
                last = cls._LETTERS[len(found) - 1]
                found[last] += " " + row
            elif following:
                found[following] = row
        found = {letter: cls.tidy(line) for letter, line in found.items()}
        return found if len(found) > 1 and all(found.values()) else {}

    @classmethod
    def tidy(cls, line: str) -> str:
        """``line`` as a sentence: straight apostrophes, single spaces, its stop, and nothing the
        note's own marks would read."""
        text = cls._SPOKEN.sub("", line).replace("\u2019", "'").replace("\u2018", "'")
        text = " ".join(re.sub(r"\[\[|\]\]|\|", " ", text).split()).strip("* ")
        text = re.sub(r"(?<=[a-z]) '(?=(?:s|re|ve|ll|d|m)\b)", "'", text)
        if not text:
            return ""
        text = text[0].upper() + text[1:]
        return text if text[-1] in ".?!…" else text + "."
