"""The spoken verdict's voice: bundled clips picked at random, and the pause (:class:`VerdictClips`).

The clips are short MP3s in ``gui/reviewing/voice_answer/web/verdict/``, generated once with
Omnia's Edge TTS (voice ``en-US-AriaNeural``), leading and trailing silence trimmed. Each
verdict has several, and a pick never repeats the verdict's last one, so a run of wrong answers
hears "Wrong", "Not quite", "Nope"… rather than one word over and over.

A try on the back may be told by a tone instead (:meth:`VerdictClips.tone`, "How right and wrong
are told"): one high and one low, made by ``scripts/dev/tones.py`` and kept beside the clips.

The pause after the verdict is a WAV of silence of that length, written once (stdlib ``wave``)
under the add-on's ``user_files``: Anki's player plays a queue of files, so a silent file is
the pause.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import random
import wave
from pathlib import Path
from typing import ClassVar, Optional

from omnia.plugins.reviewing.voice_answer.feedback.verdict.judge import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
)

#: The silence's format: 16 kHz, mono, 16-bit.
_RATE = 16_000


class VerdictClips:
    """The clips of each verdict, and the pause.

    Args:
        folder: Where the bundled clips are.
        cache: Where the silence files are written (created when first needed).
        rng: The random source (seeded in tests).
    """

    #: Each verdict's clips: ``(file name, what it says)``, spoken in English whatever the interface
    #: language.
    WORDS: ClassVar[dict[str, tuple[tuple[str, str], ...]]] = {
        INCORRECT: (
            ("incorrect.mp3", "Incorrect"),
            ("wrong.mp3", "Wrong"),
            ("not-quite.mp3", "Not quite"),
            ("thats-not-it.mp3", "That's not it"),
            ("nope.mp3", "Nope"),
            ("missed-it.mp3", "Missed it"),
        ),
        CORRECT: (
            ("correct.mp3", "Correct"),
            ("right.mp3", "Right"),
            ("thats-right.mp3", "That's right"),
            ("exactly.mp3", "Exactly"),
            ("yes.mp3", "Yes"),
            ("well-done.mp3", "Well done"),
        ),
        NO_ANSWER: (
            ("no-answer.mp3", "No answer"),
            ("didnt-hear.mp3", "I didn't hear an answer"),
        ),
    }

    #: The tone that tells a try right or wrong.
    TONES: ClassVar[dict[str, str]] = {
        CORRECT: "correct-tone.wav",
        INCORRECT: "incorrect-tone.wav",
    }

    def __init__(
        self, folder: Path, cache: Path, rng: Optional[random.Random] = None
    ) -> None:
        self._folder = folder
        self._cache = cache
        self._rng = rng or random.Random()
        self._last: dict[str, str] = {}

    @classmethod
    def bundled(cls, user_files: Path) -> VerdictClips:
        """The clips that ship in ``gui/reviewing/voice_answer/web/verdict``, with the pauses
        written under ``user_files``."""
        import omnia.gui.reviewing.voice_answer as gui

        return cls(
            Path(gui.__file__).parent / "web" / "verdict", user_files / "voice_answer"
        )

    def pick(self, verdict: str) -> Path:
        """A clip of ``verdict`` at random, never its last one (KeyError: no such verdict)."""
        names = [name for name, _words in self.WORDS[verdict]]
        last = self._last.get(verdict)
        choices = [name for name in names if name != last] or names
        name = self._rng.choice(choices)
        self._last[verdict] = name
        return self._folder / name

    def tone(self, verdict: str) -> Path:
        """The tone of ``verdict`` (KeyError: it has none)."""
        return self._folder / self.TONES[verdict]

    def silence(self, seconds: float) -> Path:
        """A WAV of ``seconds`` of silence, written the first time it is asked for."""
        millis = max(0, round(seconds * 1000))
        path = self._cache / f"silence-{millis}ms.wav"
        if not path.is_file():
            self._cache.mkdir(parents=True, exist_ok=True)
            frames = _RATE * millis // 1000
            partial = path.with_suffix(".part")
            with wave.open(str(partial), "wb") as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(_RATE)
                out.writeframes(b"\x00\x00" * frames)
            partial.replace(path)
        return path
