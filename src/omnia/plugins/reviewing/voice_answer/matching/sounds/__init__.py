"""The sound half of Word match: how alike two English words sound, 0..1 (ADR-147, pure).

One interface, :class:`SoundLikeness`, and one subpackage per algorithm, each registered by id in
:data:`SOUNDS`; the ``word_sound`` setting picks one. A pair the chosen one cannot score is
scored by :data:`~.registry.FALLBACK_SOUND`. :class:`SoundRule` weighs the sound with the spelling.

Modules:

- ``likeness``: The interface, and the edit likeness both algorithms score by.
- ``registry``: The algorithms by id.
- ``rule``: What a card's settings make of a pair's spelling and sound.
- ``ipa``: Two words' sounds, from the pronouncing dictionary.
- ``double_metaphone``: Two words' Double Metaphone codes.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

# Imported for their ``@register_sound`` (the order is the settings' order).
from omnia.plugins.reviewing.voice_answer.matching.sounds.ipa import IpaLikeness
from omnia.plugins.reviewing.voice_answer.matching.sounds.likeness import (
    SoundLikeness,
    levenshtein_ratio,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds.registry import (
    DEFAULT_SOUND,
    SOUNDS,
    register_sound,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds.rule import (
    DEFAULT_RULE,
    SoundRule,
)

from omnia.plugins.reviewing.voice_answer.matching.sounds.double_metaphone import (  # isort: skip
    MetaphoneLikeness,
)

__all__ = [
    "DEFAULT_RULE",
    "DEFAULT_SOUND",
    "SOUNDS",
    "IpaLikeness",
    "MetaphoneLikeness",
    "SoundLikeness",
    "SoundRule",
    "levenshtein_ratio",
    "register_sound",
]
