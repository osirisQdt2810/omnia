"""What one card's Word match makes of a pair's spelling and sound (:class:`SoundRule`, pure).

A pair's score is ``share x sound + (1 - share) x spelling``: the share of sound is the learner's
for IPA (``word_sound_share``), and half for Double Metaphone, also when it stands in for IPA on a
word the dictionary does not list.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from omnia.plugins.reviewing.voice_answer.matching.sounds.ipa import IpaLikeness
from omnia.plugins.reviewing.voice_answer.matching.sounds.registry import (
    DEFAULT_SOUND,
    SOUNDS,
)


@dataclass(frozen=True)
class SoundRule:
    """The sound algorithm a card compares words by, and how much sound weighs.

    Attributes:
        algorithm: An id of :data:`SOUNDS` (the card's ``word_sound``).
        ipa_share: The share of sound in a pair IPA scored, 0..1.
    """

    algorithm: str = DEFAULT_SOUND
    ipa_share: float = IpaLikeness.share

    def score(
        self, spelling: float, expected: Sequence[str], heard: Sequence[str]
    ) -> float:
        """``spelling`` weighed with how alike the two runs of words sound; ``spelling`` alone
        when no algorithm can read them (a number)."""
        for sound in SOUNDS.chain(self.algorithm):
            likeness = sound.likeness(expected, heard)
            if likeness is not None:
                share = self.ipa_share if sound.id == IpaLikeness.id else sound.share
                # Rounded, or a pair that makes 0.80 could come a hair under it.
                return round(share * likeness + (1 - share) * spelling, 6)
        return spelling


#: A card with the settings' defaults.
DEFAULT_RULE = SoundRule()
