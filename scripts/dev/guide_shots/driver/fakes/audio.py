"""The microphone, canned: a recorder that hands over silence, and a stream that never speaks.

They replace ``MicRecorder`` and ``LiveMicInput`` on Voice Answer's plugin module, the seam its
own tests replace them on. Nothing is ever recorded: the canned transcript the shot names is
what the speech-to-text stand-in "hears" (:mod:`.providers`).
"""

from __future__ import annotations

import io
import wave
from collections.abc import Callable

from omnia.core.intelligence.speech.audio.pcm_format import INT16, PcmFormat

#: The sample rate of the silence handed over, and how long it lasts.
_RATE = 16000
_SECONDS = 2.0
#: How long after a stop the take is handed over.
_HANDOVER_MS = 150


def silent_wav(seconds: float = _SECONDS) -> bytes:
    """A mono 16-bit WAV of ``seconds`` of silence."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(_RATE)
        out.writeframes(b"\x00\x00" * int(_RATE * seconds))
    return buffer.getvalue()


class CannedRecorder:
    """``MicRecorder``'s surface: starts at once, and stops with two seconds of silence."""

    def __init__(self) -> None:
        self._recording = False

    @property
    def recording(self) -> bool:
        """Whether a take is in progress."""
        return self._recording

    def start(self) -> None:
        """Start a take (opens nothing)."""
        self._recording = True

    def stop(self, on_done: Callable[[bytes, str], None]) -> None:
        """End the take and hand over its silence (``"Not recording."`` when none ran).

        A moment later, as Anki's recorder does once it has written the file: a caller that
        says "saving…" after asking for the stop must see the take arrive after that.
        """
        from aqt.qt import QTimer

        if not self._recording:
            QTimer.singleShot(_HANDOVER_MS, lambda: on_done(b"", "Not recording."))
            return
        self._recording = False
        QTimer.singleShot(_HANDOVER_MS, lambda: on_done(silent_wav(), ""))

    def duration(self) -> float:
        """Seconds recorded so far, as the take's timer shows them."""
        return _SECONDS if self._recording else 0.0


class CannedLiveInput:
    """``LiveMicInput``'s surface: opens, and never delivers a sound (it stays "Listening…")."""

    def __init__(self) -> None:
        self._active = False

    @property
    def active(self) -> bool:
        """Whether the stream is open."""
        return self._active

    def start(self, on_chunk: Callable[[bytes], None]) -> PcmFormat:
        """Open the stream; ``on_chunk`` is never called."""
        del on_chunk
        self._active = True
        return PcmFormat(_RATE, 1, INT16)

    def stop(self) -> None:
        """Close the stream."""
        self._active = False
