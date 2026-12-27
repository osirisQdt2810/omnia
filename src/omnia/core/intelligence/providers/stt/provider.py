"""Speech-to-text provider interface: audio bytes in, a :class:`Transcript` out.

The third provider kind (after LLM and TTS), on the same generic
:class:`~omnia.core.intelligence.providers.registry.ProviderRegistry` (ADR-014). Pure module — no Anki
imports; a provider receives the recorded audio as bytes and never touches the recorder.

:meth:`STTProvider.transcribe_detailed` is the diagnostic twin of ``transcribe`` (a new method,
never a new keyword: ADR-016): the same audio, with each word's timing and the model's
probability for it, when the engine can say. Grading never calls it.

:meth:`STTProvider.with_prompt` is how a caller biases recognition (a new method too, ADR-016):
it returns a provider whose every transcription carries a short text the model reads as what
came before (Whisper's ``initial_prompt``, the OpenAI protocol's ``prompt``). An isolated word
has no context, so "surf" is heard as a more common word; a prompt naming it fixes that.

:meth:`STTProvider.transcribe_phonemes` asks a phoneme model what SOUNDS it heard (ADR-101):
another new method; a word model refuses it.
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from typing import ClassVar, Optional

from omnia.core.intelligence.providers.base import ProviderBase
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.phonemes import PhonemeTranscript
from omnia.core.language.i18n import Text

#: A word model asked for sounds.
WORDS_ONLY = Text(
    "This model hears words, not sounds: pick a sounds model in Voice Answer's Checking "
    "settings.",
    "Model này nghe từ, không nghe âm: hãy chọn một model nghe âm trong phần cài đặt Kiểm tra "
    "của Voice Answer.",
)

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


def audio_mime(ext: str) -> str:
    """The MIME type of audio saved with extension ``ext`` (``audio/wav`` when unknown).

    The inverse of :data:`AUDIO_EXTENSIONS`, for audio that arrives as a file or as a TTS clip
    (whose provider names its container by extension).
    """
    wanted = ext.strip().lower().lstrip(".")
    for mime, known in AUDIO_EXTENSIONS.items():
        if known == wanted:
            return mime
    return "audio/wav"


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


@dataclass(frozen=True)
class TimedWord:
    """One word as the engine heard it.

    Attributes:
        text: The word as transcribed, punctuation included (``"Hello,"``).
        start: Seconds from the start of the audio, or None when the engine gives no timing.
        end: Seconds from the start of the audio, or None.
        probability: ``0.0``-``1.0``: how sure the model was of this word, or None when the
            engine does not say (every cloud API). Comparable only within one engine.
    """

    text: str
    start: Optional[float] = None
    end: Optional[float] = None
    probability: Optional[float] = None


@dataclass(frozen=True)
class DetailedTranscript:
    """A transcript with its words, for diagnostics (never for grading).

    Attributes:
        text: The whole transcription, as :class:`Transcript` has it.
        words: Each word in order; without timing or probability when the engine gives none.
        confidence: The segments' mean probability, when the engine reports it.
        language: The language detected or given.
        model: The model that heard it (``"small.en"``), or ``""`` when unknown.
        duration: The audio's length in seconds, when the engine reports it.
    """

    text: str
    words: tuple[TimedWord, ...] = ()
    confidence: Optional[float] = None
    language: str = ""
    model: str = ""
    duration: Optional[float] = None

    @classmethod
    def from_transcript(
        cls, transcript: Transcript, model: str = ""
    ) -> DetailedTranscript:
        """``transcript`` split into words with no timing and no probability."""
        return cls(
            text=transcript.text,
            words=tuple(TimedWord(word) for word in transcript.text.split()),
            confidence=transcript.confidence,
            language=transcript.language,
            model=model,
        )


class STTProvider(ProviderBase):
    """Transcribes recorded speech.

    Inherits ``name`` / ``requires_api`` / ``from_config`` from :class:`ProviderBase` and adds
    the one thing speech recognition does.
    """

    #: The models a picker offers for this provider (a builtin engine's sizes, a cloud service's
    #: models); empty: the provider's own default only.
    offered_models: ClassVar[tuple[str, ...]] = ()
    #: Where it runs its models, as a picker says it (``"CPU"``); ``""``: not said (a remote
    #: service, whose server decides).
    runs_on: ClassVar[str] = ""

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

    @property
    def model(self) -> str:
        """The model this provider transcribes with (``""`` when it names none)."""
        return ""

    def transcribe_detailed(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> DetailedTranscript:
        """What was said in ``audio``, word by word, for a diagnostic view.

        This default is :meth:`transcribe` split on spaces: words without timing or
        probability. An engine that reports them (the local faster-whisper server) overrides
        it. Blocking, like ``transcribe``; the same errors.
        """
        transcript = self.transcribe(audio, mime=mime, language=language)
        return DetailedTranscript.from_transcript(transcript, self.model)

    def warm(self) -> None:
        """Have the model loaded before the first take, where it is not there all the time.

        For a caller that knows a take is coming (an exercise was opened): a server of the
        learner's own loads a model with the first request that names it, which can take ten
        seconds. This default does nothing: a cloud service is always ready, and is never sent
        a sound nobody said. Blocking; best effort, so it raises nothing.
        """

    def with_prompt(self, prompt: str) -> STTProvider:
        """A provider that sends ``prompt`` with every transcription (``""``: none).

        The prompt is context, not a constraint: the model still writes what it hears, but
        leans toward the words it names. This default is the provider itself, unchanged: an
        engine that takes no prompt transcribes as before. A provider that does overrides it
        and returns a copy, so the provider it was asked on is never changed.
        """
        del prompt
        return self

    def transcribe_phonemes(
        self,
        audio: bytes,
        *,
        mime: str = "audio/wav",
        language: str = "",
        reference: str = "",
    ) -> PhonemeTranscript:
        """The SOUNDS heard in ``audio`` (a phoneme model), and ``reference``'s own sounds.

        ``reference`` is the text the take was meant to be: the server only turns it into the
        sounds it should have, it never hears with it. This default refuses: a word model hears
        words. Blocking, like ``transcribe``.

        Raises:
            ProviderError: A model that hears words, a server too old, or an HTTP failure.
        """
        del audio, mime, language, reference
        raise ProviderError(WORDS_ONLY)

    def pending_download(self) -> str:
        """What the next :meth:`transcribe` will download before it can answer, or ``""``.

        A local engine fetches its model on first use; a caller about to transcribe asks this
        so it can say "downloading the speech model (~480 MB)" instead of appearing to hang.
        A remote provider downloads nothing, which is this default.
        """
        return ""
