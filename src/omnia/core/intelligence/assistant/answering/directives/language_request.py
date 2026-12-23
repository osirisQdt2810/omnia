"""The language a message explicitly asks its answer in (:class:`LanguageRequest`, ADR-137).

The answer's language follows the CURRENT message only: a language it asks for, or else the
language it is written in (:class:`~omnia.core.language.notes.LanguageGuess`). Nothing is
sticky: "answer in Vietnamese" and then "translate to English" gives English, and a later
English question an English answer.

A language counts as asked for when a verb of answering comes before it ("answer in
Vietnamese", "translate it to English", "trả lời bằng tiếng Việt", "dịch sang tiếng Anh"):
"Does Phrase Check work in English?" names a language without asking for one. A message that is
nothing but a follow-up directive ("tiếng Việt nhé", "English please") asks for its language
whatever its verb; :class:`~.reader.DirectiveReader` reads that with
:meth:`LanguageRequest.without`.

Everything is read on the guard's normalised text: lowercase, folded ("tiếng Việt" →
"tieng viet"), one space.

Pure: stdlib only.
"""

from __future__ import annotations

import re

#: A language as written: English words with their preposition, or "tiếng …" folded.
_LANGUAGE = (
    r"(?:(?:in|into|to) (?P<en>english|vietnamese)"
    r"|(?:bang|sang|qua|ra) tieng (?P<vi>anh|viet))"
)
#: A verb of answering, EN and VI (folded).
_VERB = (
    r"(?:answer|reply|respond|translate|write|say|explain|tell|put|switch|change|rewrite"
    r"|repeat|tra loi|dich|viet|noi|giai thich|chuyen|doi)"
)
#: A language asked for in any message: a verb, then at most six words, then the language.
_ASKED = re.compile(rf"\b{_VERB}\b(?: [a-z0-9]+){{0,6}}? {_LANGUAGE}\b")
#: A language named at all, with or without its preposition (what a directive is made of).
_NAMED = re.compile(
    r"\b(?:(?:in|into|to) )?(?P<en>english|vietnamese)\b"
    r"|\b(?:(?:bang|sang|qua|ra) )?tieng (?P<vi>anh|viet)\b"
)
#: The language code of each name.
_CODES = {"english": "en", "vietnamese": "vi", "anh": "en", "viet": "vi"}


class LanguageRequest:
    """Reads the language a message asks for (see the module docstring)."""

    @staticmethod
    def of(normalised: str) -> str:
        """``"en"``/``"vi"`` when ``normalised`` asks its answer in that language (the last
        one asked wins); ``""`` when it asks for none."""
        found = list(_ASKED.finditer(normalised))
        return LanguageRequest._code(found[-1]) if found else ""

    @staticmethod
    def without(normalised: str) -> tuple[str, str]:
        """``normalised`` without every language it names, and the last one named (``""``:
        none), for a message read as nothing but a directive."""
        found = list(_NAMED.finditer(normalised))
        rest = _NAMED.sub(" ", normalised)
        return " ".join(rest.split()), LanguageRequest._code(found[-1]) if found else ""

    @staticmethod
    def _code(match: re.Match[str]) -> str:
        return _CODES[match.group("en") or match.group("vi")]
