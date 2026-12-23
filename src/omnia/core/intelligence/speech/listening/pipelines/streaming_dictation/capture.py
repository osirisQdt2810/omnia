"""One live turn's audio: downmixed, kept, and handed to the live provider (pure, stdlib only).

The live listener hands every chunk to :meth:`LiveCapture.take` on its worker thread. The first
chunk names the microphone's format, so that is when the live utterance opens (its rate is the
device's: the server resamples); every chunk then becomes 16-bit mono
(:class:`~omnia.core.intelligence.speech.audio.downmix.Downmix`), is kept, and is fed to the
provider. What is kept is the turn's recording: :meth:`LiveCapture.wav` is it as a WAV, for the
whole-recording transcription a turn falls back on when its live one fails.

One writer (the worker thread) while the turn listens, one reader (the main thread) once it is
over. :meth:`LiveCapture.close` is the line between them: a chunk being taken when it is called
finishes first, and nothing is opened or fed after it, so the main thread may finish or cancel
the utterance safely once it returns.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any, Optional

from omnia.core.intelligence.speech.audio.downmix import Downmix
from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat
from omnia.core.intelligence.speech.audio.wav import WavClip


class LiveCapture:
    """One turn's audio (see the module docstring).

    Args:
        provider: The live provider (``start``, ``feed``), or None to only keep the audio.
        open_utterance: Opens the live utterance on ``provider`` at a rate:
            ``(provider, sample_rate)``; called once, with the first chunk.
    """

    def __init__(
        self,
        provider: Optional[Any],
        open_utterance: Callable[[Any, int], None],
    ) -> None:
        self._provider = provider
        self._open_utterance = open_utterance
        self._downmix: Optional[Downmix] = None
        self._pcm = bytearray()
        self._lock = threading.Lock()
        self._closed = False
        self.live = provider is not None

    @property
    def sample_rate(self) -> int:
        """The kept audio's rate (0 before the first chunk)."""
        return self._downmix.sample_rate if self._downmix is not None else 0

    @property
    def seconds(self) -> float:
        rate = self.sample_rate
        return len(self._pcm) / 2 / rate if rate else 0.0

    def take(self, chunk: bytes, pcm: PcmFormat) -> None:
        """One chunk of the turn (the listener's worker thread); ignored once closed."""
        with self._lock:
            if self._closed:
                return
            if self._downmix is None:
                self._downmix = Downmix(pcm)
                if self._provider is not None:
                    self._open_utterance(self._provider, pcm.sample_rate)
            mono = self._downmix.feed(chunk)
            if not mono:
                return
            self._pcm += mono
            if self.live and self._provider is not None:
                self._provider.feed(mono)

    def close(self) -> None:
        """No more audio: what a chunk being taken does finishes first (the main thread)."""
        with self._lock:
            self._closed = True

    def drop_live(self) -> None:
        """Stop feeding the provider (its utterance failed); the audio is still kept."""
        self.live = False

    def wav(self) -> bytes:
        """What was kept so far, as a complete 16-bit mono WAV (b"" when nothing was); safe
        while chunks still arrive (an interim pass reads the turn it keeps)."""
        with self._lock:
            if not self._pcm or self._downmix is None:
                return b""
            pcm, rate = bytes(self._pcm), self.sample_rate
        return WavClip(1, 2, rate, pcm).to_bytes()
