"""``InferStreamingSTT``: an endpoint's live speech model over omnia-infer's
``WebSocket /v1/audio/stream`` (omnia-infer 1.5, D50; Omnia's ADR-120).

The :class:`~omnia.core.intelligence.providers.stt.streaming.StreamingSTTProvider` for the
learner's own omnia-infer endpoints, built by ``ProviderHub.streaming_stt`` from the same choice
as the speech provider (the endpoint's address, key and runtime, the model and its mode). One
utterance at a time, each a :class:`~.utterance.LiveUtterance` on threads of its own; which
languages the model follows live comes from :class:`~.support.StreamSupport`.

Pure, apart from the client it builds: no ``aqt``/``anki``. Only :meth:`languages` blocks.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.streaming.support import StreamSupport
from omnia.core.intelligence.providers.infer.streaming.utterance import LiveUtterance
from omnia.core.intelligence.providers.stt.streaming import (
    StreamingSTTProvider,
    StreamListener,
)
from omnia.core.system.network.transport import HttpClient


class InferStreamingSTT(StreamingSTTProvider):
    """One endpoint's live model (see the module docstring).

    Args:
        config: The endpoint's flattened speech config (``base_url``, ``api_key``,
            ``runtime``, ``model``, ``mode``).
        factory: Builds the endpoint's clients, waking a local runtime first (DIP; tests
            inject a fake one); an utterance opens through it.
        http: An HTTP client for the default factories (ignored when ``factory`` is given).
        utterance: Builds an utterance (``(open_stream, model, listener)``); injected by tests.
        reader: Builds the client :meth:`languages` asks through; one that never wakes the
            runtime by default (asking whether a model is live never starts a server), the
            injected ``factory`` when there is one.
    """

    def __init__(
        self,
        config: Mapping[str, Any],
        factory: Optional[InferClientFactory] = None,
        http: Optional[HttpClient] = None,
        utterance: Callable[..., LiveUtterance] = LiveUtterance,
        reader: Optional[InferClientFactory] = None,
    ) -> None:
        self._config = dict(config)
        self._factory = factory or InferClientFactory(http)
        self._reader = reader or factory or InferClientFactory(http, wake=False)
        self._utterance = utterance
        self._open: Optional[LiveUtterance] = None

    @property
    def model(self) -> str:
        return str(self._config.get("model", "") or "")

    @property
    def base_url(self) -> str:
        return str(self._config.get("base_url", "") or "")

    def languages(self) -> tuple[str, ...]:
        """The languages the model follows live, asked of the endpoint once (blocking; it never
        starts a stopped runtime: a server that cannot answer is asked again next time).
        """
        if not self.model:
            return ()
        return StreamSupport.languages(
            self._reader.client(self._config), self.base_url, self.model
        )

    def known_languages(self) -> Optional[tuple[str, ...]]:
        """What :meth:`languages` learnt already (None: not asked yet). Never blocks."""
        return StreamSupport.known(self.base_url, self.model)

    def start(self, sample_rate: int, language: str, listener: StreamListener) -> None:
        if self._open is not None and not self._open.over:
            raise RuntimeError("a live utterance is already open on this provider")
        from omnia.core.intelligence.providers.infer.client import StreamStart

        start = StreamStart(
            model=self.model, language=language, sample_rate=int(sample_rate)
        )
        factory, config = self._factory, self._config
        self._open = self._utterance(
            lambda: factory.client(config).stream_transcription(start),
            self.model,
            listener,
        )
        self._open.begin()

    def feed(self, pcm16: bytes) -> None:
        if self._open is not None:
            self._open.feed(pcm16)

    def finish(self) -> None:
        if self._open is not None:
            self._open.finish()

    def cancel(self) -> None:
        if self._open is not None:
            self._open.cancel()
            self._open = None
