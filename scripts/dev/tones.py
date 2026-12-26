"""Make the two short tones that tell right and wrong on the back of a card.

Writes ``correct-tone.wav`` (high) and ``incorrect-tone.wav`` (low) beside Voice Answer's spoken
verdicts: about 0.3 s each, soft, one note with a faint octave above it, faded in and out so
neither edge clicks. They are Omnia's own, made here from nothing but a sine.

Usage:
    python -m scripts.dev.tones
"""

from __future__ import annotations

import math
import wave
from array import array
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from scripts import REPO_ROOT
from scripts.console import Utf8Console


class ToneMaker:
    """Makes the tones and writes them as 16-bit mono WAV."""

    TARGET = REPO_ROOT / "src/omnia/gui/reviewing/voice_answer/web/verdict"
    #: Each file and its note, in Hz: high for right, low for wrong.
    NOTES: Mapping[str, float] = MappingProxyType(
        {"correct-tone.wav": 880.0, "incorrect-tone.wav": 293.66}
    )
    RATE = 24_000
    SECONDS = 0.3
    #: The loudest sample, as a share of full scale (-12 dBFS: soft beside a voice).
    PEAK = 0.25
    #: How much of the octave above is mixed in.
    OCTAVE = 0.2
    #: How long it fades in, in seconds; it fades out over the rest.
    ATTACK = 0.02

    def samples(self, note: float) -> array[int]:
        """The tone at ``note`` Hz."""
        frames = round(self.RATE * self.SECONDS)
        attack = round(self.RATE * self.ATTACK)
        out = array("h")
        for index in range(frames):
            turn = 2 * math.pi * note * index / self.RATE
            sound = (math.sin(turn) + self.OCTAVE * math.sin(2 * turn)) / (
                1 + self.OCTAVE
            )
            if index < attack:
                level = 0.5 - 0.5 * math.cos(math.pi * index / attack)
            else:
                gone = (index - attack) / (frames - 1 - attack)
                level = 0.5 + 0.5 * math.cos(math.pi * gone)
            out.append(round(32767 * self.PEAK * level * sound))
        return out

    def write(self, folder: Path = TARGET) -> list[Path]:
        """Write every tone into ``folder``; the files written."""
        written = []
        for name, note in self.NOTES.items():
            path = folder / name
            with wave.open(str(path), "wb") as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(self.RATE)
                out.writeframes(self.samples(note).tobytes())
            written.append(path)
        return written


if __name__ == "__main__":
    Utf8Console.enable()
    for made in ToneMaker().write():
        print(made)
