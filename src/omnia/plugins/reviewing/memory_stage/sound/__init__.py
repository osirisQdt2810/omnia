"""A Level-2 item's sound when no clip of the target's Sound field is its: a spoken copy, or nothing.

The clip itself is matched by :class:`~omnia.core.language.notes.items.ClipMatcher`.
``fallback`` says what plays when none does and names a spoken copy (:class:`SoundFallback`);
``speech`` speaks an item into the media folder and plays it (:class:`ItemSpeech`, Anki glue).

``fallback`` is pure; ``speech`` reaches Anki only through ``anki_compat``.
"""

from omnia.plugins.reviewing.memory_stage.sound.fallback import (
    NO_CLIP_CHOICES,
    SILENT,
    SPEAK,
    SoundFallback,
)

__all__ = ["NO_CLIP_CHOICES", "SILENT", "SPEAK", "SoundFallback"]
