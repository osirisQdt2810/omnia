"""An item's sound: its clip in the target's Sound field, else a spoken copy, else nothing.

``matcher`` finds the clip whose file name holds the item's words (:class:`ClipMatcher`);
``fallback`` says what plays when none does and names a spoken copy (:class:`SoundFallback`);
``speech`` speaks an item into the media folder and plays it (:class:`ItemSpeech`, Anki glue).

``matcher`` and ``fallback`` are pure; ``speech`` reaches Anki only through ``anki_compat``.
"""

from omnia.plugins.reviewing.word_mastery.extraction.sound.fallback import (
    NO_CLIP_CHOICES,
    SILENT,
    SPEAK,
    SoundFallback,
)
from omnia.plugins.reviewing.word_mastery.extraction.sound.matcher import ClipMatcher

__all__ = ["NO_CLIP_CHOICES", "SILENT", "SPEAK", "ClipMatcher", "SoundFallback"]
