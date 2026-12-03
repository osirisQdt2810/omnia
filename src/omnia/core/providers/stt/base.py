"""Speech-to-text provider interface: audio bytes in, a :class:`Transcript` out.

The third provider kind (after LLM and TTS), on the same generic
:class:`~omnia.core.providers.registry.ProviderRegistry` (ADR-014). Pure module — no Anki
imports; a provider receives the recorded audio as bytes and never touches the recorder.
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from typing import Optional

from omnia.core.providers.base import ProviderBase

#: File extension to send with an upload, by MIME type. Transcription endpoints sniff the
#: container from the filename as much as from the bytes, so ``audio.bin`` is refused where
#: ``audio.wav`` is accepted.
AUDIO_EXTENSIONS: dict[str, str] = {
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/mpeg": "mp3",
    "audio/mp4": "m4a",
    "audio/ogg": "ogg",
    "audio/webm": "webm",
    "audio/flac": "flac",
}


def audio_filename(mime: str) -> str:
    """The upload filename for audio of type ``mime`` (``audio.wav`` when unknown)."""
    return f"audio.{AUDIO_EXTENSIONS.get(mime.strip().lower(), 'wav')}"


@dataclass(frozen=True)
class Transcript:
    """What a speech-to-text provider heard.

    Attributes:
        text: The transcription, as the provider returned it (unnormalised).
        confidence: ``0.0``-``1.0`` when the provider reports one, else None. Display only:
            providers compute it differently, so it is never compared across providers.
        language: The language the provider detected or was told, when it says.
    """

    text: str
    confidence: Optional[float] = None
    language: str = ""


class STTProvider(ProviderBase):
    """Transcribes recorded speech.

    Inherits ``name`` / ``requires_api`` / ``from_config`` from :class:`ProviderBase` and adds
    the one thing speech recognition does.
    """

    @abstractmethod
    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
        """Return what was said in ``audio``.

        Blocking (network or a local model) — call it off the Qt main thread.

        Args:
            audio: The recording's bytes, a complete file in the ``mime`` container.
            mime: The container, e.g. ``"audio/wav"``.
            language: ISO 639-1 hint (``"en"``); empty lets the model detect it.

        Raises:
            ProviderError: On bad config, an unavailable runtime, or an HTTP failure.
        """

    def pending_download(self) -> str:
        """What the next :meth:`transcribe` will download before it can answer, or ``""``.

        A local engine fetches its model on first use; a caller about to transcribe asks this
        so it can say "downloading the speech model (~480 MB)" instead of appearing to hang.
        A remote provider downloads nothing, which is this default.
        """
        return ""
