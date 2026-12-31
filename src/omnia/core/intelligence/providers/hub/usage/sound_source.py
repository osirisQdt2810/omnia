"""What a sound call is counted under: its configured provider, the model and the voice."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SoundSource:
    """One configured way to speak, named as the learner configured it.

    Attributes:
        provider: The configured provider id (``custom:<label>``, ``edge_tts``), never the name
            of the class that serves it.
        model: The model that speaks; ``""`` for a provider that has none to name (Edge TTS).
        voice: The configured voice, spoken when a call names none; ``""``: the provider's own.
        one_voice: The model speaks with ``voice`` whatever a call asks for (a piper voice,
            which is a model of its own).
    """

    provider: str
    model: str = ""
    voice: str = ""
    one_voice: bool = False

    def spoken(self, asked: str = "") -> str:
        """The voice heard when a call asks for ``asked`` (``""``: the provider's default)."""
        return self.voice if self.one_voice or not asked else asked
