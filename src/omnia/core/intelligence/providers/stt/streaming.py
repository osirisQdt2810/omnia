"""Live speech-to-text: audio fed while it is spoken, words back as they are heard (ADR-120).

Pure: no ``aqt``/``anki``. The second shape of speech recognition beside
:class:`~.provider.STTProvider` (one recording in, one transcript out): a
:class:`StreamingSTTProvider` runs ONE live utterance at a time. :meth:`~StreamingSTTProvider.
start` opens it with the callbacks that hear it (:class:`StreamListener`), :meth:`~
StreamingSTTProvider.feed` hands it 16-bit mono PCM as the microphone captures it, and
:meth:`~StreamingSTTProvider.finish` asks for the final pass, the whole utterance decoded
again; :meth:`~StreamingSTTProvider.cancel` drops it.

Two passes, as the server sends them: ``on_partial`` carries everything heard so far (tentative:
the next one may change it), ``on_final`` the corrected transcript after ``finish``; a server
that hears the speaker stop says so through ``on_endpoint``. None of the calls blocks: the
network runs on the provider's own threads, and every callback comes from one of them, never
the Qt main thread (the caller posts what it shows).

Which languages a model follows live is the server's to say (:meth:`~StreamingSTTProvider.
languages`, blocking, asked once): a language it does not stream is transcribed from a whole
recording instead.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass

from omnia.core.intelligence.providers.stt.provider import Transcript


@dataclass(frozen=True)
class StreamListener:
    """Where one live utterance reports, each called on a provider thread.

    Attributes:
        on_partial: Everything heard so far (tentative), each time it changes.
        on_final: The final pass's transcript, once, after :meth:`StreamingSTTProvider.finish`.
        on_error: The utterance failed (it cannot open, or the server refused it); nothing more
            is reported after it.
        on_endpoint: The server heard the speaker stop (a pause after the voice), once.
        on_ready: The model listens (it has loaded), once.
    """

    on_partial: Callable[[str], None]
    on_final: Callable[[Transcript], None]
    on_error: Callable[[Exception], None]
    on_endpoint: Callable[[], None] = lambda: None
    on_ready: Callable[[], None] = lambda: None


class StreamingSTTProvider(ABC):
    """Transcribes one utterance at a time while it is spoken (see the module docstring)."""

    @property
    @abstractmethod
    def model(self) -> str:
        """The model it listens with."""

    @abstractmethod
    def languages(self) -> tuple[str, ...]:
        """The spoken languages its model transcribes live (ISO 639-1); ``()`` when it cannot.

        Blocking (it asks the server once, then remembers): call it off the Qt main thread.
        """

    def known_languages(self) -> tuple[str, ...] | None:
        """What :meth:`languages` learnt already (None: not asked yet). Never blocks.

        This default knows nothing until asked: a provider that remembers overrides it.
        """
        return None

    @abstractmethod
    def start(self, sample_rate: int, language: str, listener: StreamListener) -> None:
        """Open a live utterance: audio at ``sample_rate`` Hz in ``language`` (``""``: the
        model's own). Returns at once; ``listener`` hears the rest.

        Raises:
            RuntimeError: An utterance is already open on this provider.
        """

    @abstractmethod
    def feed(self, pcm16: bytes) -> None:
        """Hand over captured audio: 16-bit little-endian mono PCM at the start's rate.

        Never blocks (the audio is queued); audio fed before the model listens is kept.
        Ignored when no utterance is open.
        """

    @abstractmethod
    def finish(self) -> None:
        """No more audio: the final pass follows (``on_final``). Never blocks."""

    @abstractmethod
    def cancel(self) -> None:
        """Drop the utterance: nothing more is reported. Never blocks; safe when none is
        open."""
