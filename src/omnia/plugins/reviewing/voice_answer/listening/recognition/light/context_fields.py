"""Light's context: the card's Context fields as plain text (:class:`ContextFields`, pure).

The fields a note type or card picks ("Context fields", in order), else, by name, its
Definition, then its Meaning, then its Example field: what a learner reads to recall the
answer, never the answer. Each field's HTML, ``[sound:]`` references and cloze markers are
stripped; the fields are joined as sentences.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping

from omnia.core.language.notes import strip_markup
from omnia.plugins.reviewing.voice_answer.matching.reference import parse_field_list

#: The words a field's name is matched against when none is picked, in the order joined.
AUTO_NAMES = ("definition", "meaning", "example")
_END = ".!?…"


class ContextFields:
    """The Context fields one scope picked (``""``: by name).

    Args:
        chosen: The picked field names, comma-separated, in order (the setting's value).
    """

    def __init__(self, chosen: str = "") -> None:
        self._chosen = parse_field_list(chosen)

    def names(self, fields: Mapping[str, str]) -> tuple[str, ...]:
        """The fields of a note (``{name: HTML}``) the context is read from, in order."""
        if self._chosen:
            return tuple(name for name in self._chosen if name in fields)
        found: list[str] = []
        for word in AUTO_NAMES:
            match = next(
                (name for name in fields if word in name.lower() and name not in found),
                "",
            )
            if match:
                found.append(match)
        return tuple(found)

    def text(self, fields: Mapping[str, str]) -> str:
        """Those fields' plain text, joined as sentences (``""``: none, or all empty)."""
        parts = [
            strip_markup(fields[name], keep_line_breaks=False)
            for name in self.names(fields)
        ]
        joined = ""
        for part in (part.strip() for part in parts):
            if not part:
                continue
            if joined and not joined.endswith(tuple(_END)):
                joined += "."
            joined = f"{joined} {part}".strip()
        return joined
