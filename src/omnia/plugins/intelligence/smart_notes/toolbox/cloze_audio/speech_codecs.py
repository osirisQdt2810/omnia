"""How spoken audio is opened and saved for splicing: WAV in-process, anything else via the audio runtime."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.speech.audio.wav import WavClip, WavFormatError
from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.audio_codec.transcoder import AudioCodecRuntime
from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
    ToolError,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.params import (
    voices_named,
)

if TYPE_CHECKING:
    from collections.abc import Callable


class SpeechCodec(ABC):
    """Turns a TTS provider's audio bytes into PCM, and the spliced PCM back into a file.

    The splice itself is format-agnostic, so this is the only thing that differs between a WAV
    voice and an MP3 one: one implementation is the stdlib, the other is the ``av`` sidecar.
    """

    #: Extension of the bytes :meth:`encode` returns (what the media file is named with).
    ext: ClassVar[str]

    @abstractmethod
    def decode(self, data: bytes) -> WavClip:
        """Return ``data`` as a 16-bit PCM clip.

        Raises:
            ToolError: If the bytes cannot be turned into PCM. It raises rather than declines because the
                alternative is a later tool speaking the answer.
        """

    @abstractmethod
    def encode(self, clip: WavClip) -> bytes:
        """Return ``clip`` as the bytes of a playable media file.

        Raises:
            ToolError: If the clip cannot be written.
        """


class WavCodec(SpeechCodec):
    """The zero-install codec: the provider already speaks 16-bit PCM (piper, viet-tts)."""

    ext: ClassVar[str] = "wav"

    def decode(self, data: bytes) -> WavClip:
        try:
            return WavClip.from_bytes(data)
        except WavFormatError as exc:
            raise ToolError(
                Text(
                    "cloze_audio cannot cut this voice's audio ({error}). Use a WAV voice "
                    "({wav}), or install the audio runtime in Tools → Omnia → AI → "
                    "Settings → Native runtimes to handle compressed voices.",
                    "cloze_audio không cắt được âm thanh của giọng này ({error}). Hãy dùng "
                    "một giọng WAV ({wav}), hoặc cài runtime âm thanh ở Tools → Omnia → AI → "
                    "Cài đặt → Runtime cục bộ để xử lý giọng nén.",
                ).format(error=exc, wav=voices_named("wav"))
            ) from exc

    def encode(self, clip: WavClip) -> bytes:
        return clip.to_bytes()


class SidecarCodec(SpeechCodec):
    """The managed-runtime codec: PyAV decodes/encodes out of process (ADR-005).

    Required for every cloud voice, all of which return MP3. Until the runtime is installed the
    field FAILS with the install hint — it must never quietly become plain TTS.
    """

    ext: ClassVar[str] = "mp3"

    def __init__(self, sidecar: AudioCodecRuntime) -> None:
        """Initialise the codec.

        Args:
            sidecar: The runtime wrapper to drive (the tool passes its context's).
        """
        self._sidecar = sidecar

    def decode(self, data: bytes) -> WavClip:
        wav = self._run(lambda: self._sidecar.decode(data), "decode")
        try:
            return WavClip.from_bytes(wav)
        except WavFormatError as exc:
            raise ToolError(
                Text(
                    "the audio runtime returned audio cloze_audio cannot cut ({error}).",
                    "runtime âm thanh trả về âm thanh mà cloze_audio không cắt được ({error}).",
                ).format(error=exc)
            ) from exc

    def encode(self, clip: WavClip) -> bytes:
        return self._run(lambda: self._sidecar.encode(clip.to_bytes()), "encode")

    @staticmethod
    def _run(call: Callable[[], bytes], what: str) -> bytes:
        """Run one sidecar call, turning any provider-level failure into a ``ToolError``."""
        try:
            return call()
        except ProviderError as exc:
            raise ToolError(
                Text(
                    "cloze_audio needs the audio runtime to {what} this voice's audio ({mp3} "
                    "return MP3, which Anki's Python cannot open): {error}",
                    "cloze_audio cần runtime âm thanh để {what} âm thanh của giọng này ({mp3} "
                    "trả về MP3, thứ mà Python của Anki không mở được): {error}",
                ).format(what=what, mp3=voices_named("mp3"), error=exc)
            ) from exc
