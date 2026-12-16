"""What one note field holds: text, audio or an image, read from its stored value.

Pure: no ``aqt``/``anki`` imports. Shared by the features that must tell a field's kind from its
data (Word Lookup draws a field by it; Memory Stages swaps only fields of the same kind and
switches only audio on a card's back), so they never grow two answers to the same question.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable
from typing import Optional

from omnia.core.language.notes.audio_tag import AudioTag
from omnia.core.language.notes.text import strip_markup

# Anki's media syntaxes: a sound tag and an image element.
_SOUND_RE = re.compile(r"\[sound:([^\]]+)\]", re.IGNORECASE)
_IMG_RE = re.compile(r"<img[^>]*\bsrc\s*=\s*[\"']([^\"']+)[\"'][^>]*>", re.IGNORECASE)
# A field holding nothing but a media file's name (a bare name ending .mp3), as an "… audio filename"
# field a template reads with ``{{text:…}}`` does.
_AUDIO_FILE_RE = re.compile(
    r"^[^\s<>\[\]]+\.(?:mp3|ogg|oga|opus|wav|m4a|aac|flac|webm|spx)$", re.IGNORECASE
)
_IMAGE_FILE_RE = re.compile(
    r"^[^\s<>\[\]]+\.(?:png|jpe?g|gif|webp|svg|bmp|avif)$", re.IGNORECASE
)

KIND_TEXT = "text"
KIND_AUDIO = "audio"
KIND_IMAGE = "image"


class FieldKind:
    """Reads the kind of a field's raw stored value."""

    @staticmethod
    def media(value: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """``(audio_filenames, image_filenames)`` referenced by a raw field value.

        Audio in both of Anki's forms: ``[sound:x]`` tags, then HTML5 ``<audio src>``
        elements (:class:`~omnia.core.language.notes.audio_tag.AudioTag`).
        """
        if not value:
            return (), ()
        sounds = (name.strip() for name in _SOUND_RE.findall(value) if name.strip())
        audio = (*sounds, *AudioTag.sources(value))
        images = tuple(name.strip() for name in _IMG_RE.findall(value) if name.strip())
        return audio, images

    @classmethod
    def of(cls, value: str) -> Optional[str]:
        """``"text"``, ``"audio"`` or ``"image"``; None for an empty field.

        Words win over the media beside them (a sentence with its sound is text). A bare
        media file name is that media.
        """
        raw = (value or "").strip()
        if not raw:
            return None
        if _AUDIO_FILE_RE.match(raw):
            return KIND_AUDIO
        if _IMAGE_FILE_RE.match(raw):
            return KIND_IMAGE
        audio, images = cls.media(raw)
        if strip_markup(raw).strip():
            return KIND_TEXT
        if images:
            return KIND_IMAGE
        if audio:
            return KIND_AUDIO
        return None

    @classmethod
    def dominant(cls, values: Iterable[str]) -> Optional[str]:
        """The kind most of ``values`` hold (empty ones left out); None when all are empty.

        A tie goes to text, then audio, then image.
        """
        counts = Counter(kind for kind in (cls.of(v) for v in values) if kind)
        if not counts:
            return None
        order = (KIND_TEXT, KIND_AUDIO, KIND_IMAGE)
        return max(order, key=lambda kind: (counts[kind], -order.index(kind)))
