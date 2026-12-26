"""What a text is spoken with (:class:`Voice`): a feature's sound choice, for one language.

The provider hub's sound choice (a provider, its model and voice), or the Auto-detect voice of
the language; Omnia's default until one is picked.

Pure: no ``aqt``/``anki`` imports (the provider hub is handed in).
"""

from __future__ import annotations

import contextlib
import hashlib
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.presets import AIChoice


@dataclass(frozen=True)
class Voice:
    """What one text is spoken with: the provider, its model and voice, and the language."""

    provider: str = ""
    model: str = ""
    mode: str = ""
    voice: str = ""
    language: str = ""
    speed: float = 1.0

    @classmethod
    def of(
        cls, hub: Any, language: str, speed: float, own: Optional[AIChoice] = None
    ) -> Voice:
        """What speaks ``language``: a note type's or card's ``own`` sound choice, else that of
        ``hub``'s feature (main thread: it reads the settings)."""
        choice = own if own is not None and not own.inherits else hub.sound_choice()
        if not choice.auto_voice:
            # A chosen voice fixes the language; without one the model's own voice speaks it.
            said_in = "" if choice.voice else language
            return cls(
                choice.provider,
                choice.model,
                choice.mode,
                choice.voice,
                said_in,
                speed,
            )
        provider, voice = "", ""
        # No Auto-detect voice for the language: Omnia's default voice speaks it.
        with contextlib.suppress(ProviderError):
            provider, voice = hub.resolve_auto_voice(language)
        return cls(provider, voice=voice, language=language, speed=speed)

    @staticmethod
    def mark(own: Optional[AIChoice]) -> str:
        """What tells the sounds of a note type's or card's ``own`` choice from the shared ones
        (:class:`~.name.WordSoundName`): its voice's name and a code of all that speaks, so
        neither two providers' unnamed voices nor two voices of one name share a file. ``""``:
        the shared sounds, also for Auto-detect, which speaks as everything else does.
        """
        if own is None or own.inherits or own.auto_voice:
            return ""
        speaks = "\x1f".join((own.provider, own.model, own.voice))
        code = hashlib.sha256(speaks.encode()).hexdigest()[:6]
        return f"{own.voice or own.model or own.provider}-{code}"

    def speak(self, hub: Any, text: str) -> tuple[bytes, str]:
        """``text`` spoken, as ``(audio, extension)`` (any thread; slow)."""
        tts = hub.tts(
            provider=self.provider, voice=self.voice, model=self.model, mode=self.mode
        )
        audio = tts.synthesize(
            text,
            lang=self.language or None,
            voice=self.voice or None,
            speed=self.speed,
        )
        return audio, str(tts.audio_ext)
