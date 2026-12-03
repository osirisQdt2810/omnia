"""Read an Anki card template's source: which fields its ``{{type:...}}`` boxes ask for.

A ``{{type:Field}}`` tag is where Anki itself checks recall character by character, so several
places need the same answer to "does this card have a typing box, and for which field?":
the truth-template default (``anki_compat``), Memory Stages' setup check and its answer overlay
(which must not draw a second box). One reader here, so they cannot disagree.

Pure stdlib, no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re

# One template tag: ``{{Field}}``, ``{{type:Field}}``, ``{{type:cloze:Text}}``, ``{{#Field}}``.
_TAG = re.compile(r"\{\{([^{}]+?)\}\}")
_TYPE = "type"


def type_answer_fields(source: str) -> list[str]:
    """The fields the template's typing boxes ask for, in order (``[]``: no typing box).

    ``{{type:Word}}`` asks for Word; ``{{type:cloze:Text}}`` and ``{{type:nc:Word}}`` ask for the
    last part (the modifiers come first, as in every Anki tag).
    """
    fields = []
    for tag in _TAG.findall(source):
        parts = [part.strip() for part in tag.split(":")]
        if len(parts) > 1 and parts[0] == _TYPE and parts[-1]:
            fields.append(parts[-1])
    return fields


def asks_typing(source: str) -> bool:
    """The template has at least one ``{{type:...}}`` box."""
    return bool(type_answer_fields(source))
