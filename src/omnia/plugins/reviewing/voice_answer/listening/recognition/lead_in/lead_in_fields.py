"""Lead-in's candidates: the card's Lead-in fields as plain text (:class:`LeadInFields`, pure).

The fields a note type or card picks ("Lead-in fields", tried in order), else, by name, the
fields that hold an example sentence: Example, Example 1, Example 2, Sentence, Context, in the
note's order. A sentence answer is spoken after a question, not inside an example, so by name
its candidates are the fields named Prompt or Question. A name matches whole, a number after it
allowed ("Example 1 (vi)" and "Prompt audio" do not). Each field's HTML, ``[sound:]`` references
and cloze markers are stripped; an empty field is skipped.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from omnia.core.language.notes import strip_markup
from omnia.plugins.reviewing.voice_answer.matching.reference import parse_field_list

#: The names of the fields an example sentence is read from when none is picked.
_EXAMPLE_NAMES = re.compile(r"(?:example|sentence|context)s?(?: ?\d+)?")
#: The names of the fields a sentence answer's question is read from when none is picked.
_QUESTION_NAMES = re.compile(r"(?:prompt|question)s?(?: ?\d+)?")


class LeadInFields:
    """The Lead-in fields one scope picked (``""``: by name).

    Args:
        chosen: The picked field names, comma-separated, in order (the setting's value).
    """

    def __init__(self, chosen: str = "") -> None:
        self._chosen = parse_field_list(chosen)

    def names(
        self, fields: Mapping[str, str], *, sentence: bool = False
    ) -> tuple[str, ...]:
        """The fields of a note (``{name: HTML}``) tried for a lead-in, in order; by name,
        the question fields when the answer is a ``sentence``."""
        if self._chosen:
            return tuple(name for name in self._chosen if name in fields)
        pattern = _QUESTION_NAMES if sentence else _EXAMPLE_NAMES
        return tuple(name for name in fields if pattern.fullmatch(name.strip().lower()))

    def texts(
        self, fields: Mapping[str, str], *, sentence: bool = False
    ) -> tuple[str, ...]:
        """Those fields' plain text, in order, the empty ones left out."""
        parts = (
            strip_markup(fields[name], keep_line_breaks=False).strip()
            for name in self.names(fields, sentence=sentence)
        )
        return tuple(part for part in parts if part)
