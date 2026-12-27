"""A long recording read a stretch at a time (:class:`WavFile`, pure)."""

from __future__ import annotations

import io
import wave
from pathlib import Path


class WavFile:
    """A 16-bit WAV on disk, read a stretch at a time (a film's is 200 MB)."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def between(self, start: float, end: float) -> bytes:
        """``start`` to ``end`` seconds, as a WAV file of their own."""
        with wave.open(str(self.path), "rb") as source:
            rate = source.getframerate()
            first = min(source.getnframes(), max(0, int(start * rate)))
            source.setpos(first)
            data = source.readframes(max(0, int(end * rate) - first))
            out = io.BytesIO()
            with wave.open(out, "wb") as writer:
                writer.setnchannels(source.getnchannels())
                writer.setsampwidth(source.getsampwidth())
                writer.setframerate(rate)
                writer.writeframes(data)
            return out.getvalue()
