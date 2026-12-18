"""Robust's "Voice strictness": how voice-like a sound must be to count (pure).

Three cues, each stricter from Low to High:

* **Flatness** (averaged over a few frames): a voice is a row of harmonics, so its spectrum is
  far from flat; a hiss is flat. Above :attr:`Strictness.max_flatness` the sound is noise.
* **Voice-band ratio** (averaged likewise): a voice keeps its energy under 3.4 kHz; a hiss
  spreads it to 8 kHz. Below :attr:`Strictness.min_voice_ratio` the sound is noise.
* **Steadiness**: a voice rises and falls with every syllable; a fan or a hum holds one level.
  A sound whose level stays within :attr:`Strictness.steady_db` for :attr:`Strictness.steady_ms`
  is noise, whatever its colour (this is what ends a turn kept open by a hum).

Low suits a soft or monotonous voice (only an obvious noise is refused); High a noisy room
(a held "ummm" may end the answer). An unknown stored value reads as medium.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.core.intelligence.speech.listening.endpointing import HIGH, LOW, MEDIUM
from omnia.core.language.i18n import Text

#: The stored strictnesses, least to most strict.
STRICTNESSES = (LOW, MEDIUM, HIGH)
#: What each reads as on the setting.
STRICTNESS_LABELS = {
    LOW: Text("Low", "Thấp"),
    MEDIUM: Text("Medium", "Vừa"),
    HIGH: Text("High", "Cao"),
}


@dataclass(frozen=True)
class Strictness:
    """The limits a sound has to stay within to count as voice.

    Attributes:
        max_flatness: The highest averaged spectral flatness of a voice.
        min_voice_ratio: The lowest averaged voice-band ratio of a voice.
        steady_ms: How long a level may hold before the sound is taken for a steady noise.
        steady_db: How little the level must move over that time to be steady.
    """

    max_flatness: float
    min_voice_ratio: float
    steady_ms: int
    steady_db: float

    @classmethod
    def of(cls, value: str) -> Strictness:
        """The limits a stored strictness stands for; an unknown one reads as medium."""
        return _STRICTNESS.get(str(value), _STRICTNESS[MEDIUM])


_STRICTNESS = {
    LOW: Strictness(
        max_flatness=0.5, min_voice_ratio=0.55, steady_ms=2000, steady_db=3.0
    ),
    MEDIUM: Strictness(
        max_flatness=0.42, min_voice_ratio=0.65, steady_ms=1200, steady_db=4.0
    ),
    HIGH: Strictness(
        max_flatness=0.35, min_voice_ratio=0.75, steady_ms=800, steady_db=5.0
    ),
}
