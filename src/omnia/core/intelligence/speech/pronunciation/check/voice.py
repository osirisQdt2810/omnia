"""A text spoken in the configured TTS voice for its language, once per check (pure).

The Pronunciation check speaks a word or the whole expected answer (🔊), and "is it me or the
model?" has a synthetic voice read the expected answer. :class:`CheckVoice` synthesises each text
once, in the Auto-detect voice for the take's language when there is one, else the default
voice. Synthesis runs off the Qt thread, so the clips are guarded by a lock.
"""

from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable
from typing import Any

from omnia.core.intelligence.providers.errors import ProviderError


class CheckVoice:
    """Synthesises texts for one check, keeping each clip for the next time it is asked for.

    Args:
        providers: Returns the provider hub (``resolve_auto_voice``, ``tts``).
    """

    def __init__(self, providers: Callable[[], Any]) -> None:
        self._providers = providers
        self._clips: dict[tuple[str, str], tuple[bytes, str]] = {}
        self._lock = threading.Lock()

    def clip(self, text: str, language: str) -> tuple[bytes, str]:
        """``text`` spoken in ``language``'s voice, as ``(audio, extension)`` (slow).

        Raises:
            ProviderError: The TTS provider cannot be built or fails.
        """
        key = (text, language)
        with self._lock:
            if key in self._clips:
                return self._clips[key]
        hub = self._providers()
        provider, voice = "", ""
        # No Auto-detect voice for the language: the default voice speaks it.
        with contextlib.suppress(ProviderError):
            provider, voice = hub.resolve_auto_voice(language)
        tts = hub.tts(provider=provider, voice=voice)
        clip = (
            tts.synthesize(text, lang=language or None, voice=voice or None),
            tts.audio_ext,
        )
        with self._lock:
            self._clips[key] = clip
        return clip
