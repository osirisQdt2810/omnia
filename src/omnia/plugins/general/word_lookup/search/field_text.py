"""One field's raw value read as text: markup stripped, media found, identifiers spotted."""

from __future__ import annotations

import re

from omnia.core.language.notes.field_kind import (
    KIND_AUDIO,
    KIND_IMAGE,
    KIND_TEXT,
    FieldKind,
)
from omnia.core.language.notes.text import strip_markup

# A field that is only an identifier (a bare number, a UUID, a long hex blob) is bookkeeping,
# never the headword — real note types often put such a field FIRST, which would otherwise make
# the panel's title a UUID. Detected by SHAPE, so no field name is ever hardcoded.
_IDENTIFIER_RE = re.compile(
    r"^(?:\d+|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[0-9a-f]{16,})$",
    re.IGNORECASE,
)

__all__ = ["KIND_AUDIO", "KIND_IMAGE", "KIND_TEXT", "FieldText"]


class FieldText:
    """Reads Anki's field markup (``[sound:…]``, ``<img>``, cloze, entities) for display."""

    @staticmethod
    def strip_html(value: str) -> str:
        """Return ``value`` as plain readable text, KEEPING the author's line breaks.

        A thin alias over the shared :func:`omnia.core.language.notes.text.strip_markup`. The lookup panel and
        text-to-speech need exactly the same cleaning, and two copies would drift — a fix applied to
        one (media refs, cloze, entities) would silently miss the other.
        """
        return strip_markup(value)

    @staticmethod
    def media(value: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """Return ``(audio_filenames, image_filenames)`` referenced by a raw field value."""
        return FieldKind.media(value)

    @staticmethod
    def looks_like_identifier(text: str) -> bool:
        """Whether ``text`` is a bare identifier (number / UUID / hex blob) rather than content."""
        return bool(_IDENTIFIER_RE.match(text.strip()))

    @staticmethod
    def kind(text: str, audio: tuple[str, ...], images: tuple[str, ...]) -> str:
        """Pick the render kind for a field from what survived cleaning."""
        if text:
            return KIND_TEXT
        if images:
            return KIND_IMAGE
        if audio:
            return KIND_AUDIO
        return KIND_TEXT
