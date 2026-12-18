"""Turning a generated result into what a note field stores (media written once per note)."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from omnia.core.language.notes import AudioTag
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.engine import (
    GenerationResult,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldRule,
    )


def fell_back(rule: SmartNotesFieldRule, result: GenerationResult) -> bool:
    """Whether a NON-FIRST tool of ``rule``'s chain produced ``result``.

    Reads the provenance the pipeline stamps on the result (``GenerationResult.tool``) against
    the chain's first entry. An unstamped result (a rule generated outside the pipeline in a
    test) counts as no fallback.
    """
    first = rule.tools[0].name if rule.tools else ""
    return bool(result.tool) and result.tool != first


def materialize(nid: int, rule: Any, result: GenerationResult) -> str:
    """Turn a :class:`GenerationResult` into the string written into a note field.

    Text is the rendered HTML; image/tts write the bytes to media and return the embed tag
    (a tts row with ``audio_tag="html5"`` gets an ``<audio>`` element, ADR-102). A tts row that
    speaks one clip per item writes each clip (``-1``, ``-2``… after the field's name) and
    returns their tags one after another, in the items' order.
    Shared by the batch runner, the editor button, and review-time generation so all three
    embed media identically.
    """
    if result.kind == "text":
        return result.text or ""
    if result.kind == "tts" and result.clips:
        return "".join(
            _audio_tag(
                rule,
                anki_compat.add_media_file(
                    f"omnia-{nid}-{rule.target_field}-{index}.{result.ext}", clip
                ),
            )
            for index, clip in enumerate(result.clips, 1)
        )
    filename = f"omnia-{nid}-{rule.target_field}.{result.ext}"
    stored = anki_compat.add_media_file(filename, result.data or b"")
    if result.kind == "image":
        return f'<img src="{stored}">'
    return _audio_tag(rule, stored)  # tts


def _audio_tag(rule: Any, stored: str) -> str:
    """How ``rule``'s field refers to the clip ``stored``: ``<audio>`` or ``[sound:]``."""
    if getattr(rule, "audio_tag", "") == AudioTag.HTML5:
        return AudioTag.html5(stored)
    return f"[sound:{stored}]"


def note_materializer(nid: int) -> Callable[[Any, GenerationResult], str]:
    """Return a per-note :func:`materialize` that writes each field's media exactly ONCE.

    Two moments need the string a result becomes, and they are not the same moment. The
    generation chain needs it DURING the run — a tool reading an audio field must see the
    ``[sound:…]`` reference the note is going to hold, or it reads blank and the field is
    dropped before the tool is ever consulted. The writer needs it afterwards.

    Calling :func:`materialize` at both moments would add the same bytes to the media folder
    twice, and Anki renames on collision — so the second call would return a DIFFERENT filename
    from the one already handed downstream, and the extracted name would point at a file the
    note does not reference. Memoising per target field makes the two moments agree.
    """
    written: dict[str, str] = {}

    def materialize_once(rule: Any, result: GenerationResult) -> str:
        key = str(rule.target_field)
        if key not in written:
            written[key] = materialize(nid, rule, result)
        return written[key]

    return materialize_once
