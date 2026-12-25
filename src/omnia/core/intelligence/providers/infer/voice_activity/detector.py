"""``InferSpeechDetector``: a voice-activity model on one of the learner's omnia-infer servers.

Built by ``ProviderHub.speech_detector`` from the endpoint's flattened config; each listen is a
:class:`~.track.LiveTrack`. Pure, apart from what it opens: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.voice_activity.track import LiveTrack
from omnia.core.intelligence.providers.stt.voice_activity import SpeechDetector
from omnia.core.language.i18n import Text
from omnia.core.system.network.transport import HttpClient

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.client import ActivityStream

#: No server of the learner's own could run the model.
NO_ENDPOINT = Text(
    "there is no omnia-infer to run the model: install it in AI settings → Local models",
    "chưa có omnia-infer để chạy model: hãy cài trong Cài đặt AI → Model trên máy",
)
#: Seconds to connect and shake hands.
_TIMEOUT = 5.0


def _open_stream(
    base_url: str, headers: Mapping[str, str], *, model: str, sample_rate: int
) -> ActivityStream:
    """The route's stream on the server at ``base_url``, its start sent.

    Raises:
        InferError: The server refused it (a wrong key, a server without the route).
        OSError: It could not be reached.
    """
    from omnia.core.intelligence.providers.infer.client import (
        ActivityStart,
        ActivityStream,
        ApiPaths,
    )

    start = ActivityStart(model=model, sample_rate=sample_rate)
    url = base_url + ApiPaths.AUDIO_ACTIVITY
    return ActivityStream.open(url, headers, start, _TIMEOUT)


class InferSpeechDetector(SpeechDetector):
    """One endpoint's voice-activity model.

    Args:
        config: The endpoint's flattened config (``base_url``, ``api_key``, ``runtime``) with the
            ``model`` (``""``: the server's first installed one) and its ``mode``; empty when
            the learner has no server.
        factory: Reads the address and wakes a local runtime (DIP; tests inject a fake).
        http: An HTTP client for the default factory (ignored when ``factory`` is given).
        connect: Opens a stream (:func:`_open_stream`'s shape); injected by tests.
    """

    def __init__(
        self,
        config: Mapping[str, Any],
        factory: Optional[InferClientFactory] = None,
        http: Optional[HttpClient] = None,
        connect: Callable[..., ActivityStream] = _open_stream,
    ) -> None:
        self._config = dict(config)
        self._factory = factory or InferClientFactory(http)
        self._connect = connect

    @property
    def model(self) -> str:
        """The model it asks for (``""``: the server's first installed one)."""
        return str(self._config.get("model", "") or "")

    def listen(self, sample_rate: int) -> LiveTrack:
        track = LiveTrack(lambda: self._open(sample_rate), self.model)
        track.begin()
        return track

    def _open(self, sample_rate: int) -> ActivityStream:
        """Wake the runtime if it is this computer's, and connect (blocking).

        Raises:
            ProviderError: No server is configured.
            InferError: The server refused it.
            OSError: The server could not be reached.
        """
        if not self._config.get("base_url"):
            raise ProviderError(NO_ENDPOINT)
        self._factory.wake(self._config)
        base_url, headers = self._factory.address(self._config)
        return self._connect(
            base_url, headers, model=self.model, sample_rate=sample_rate
        )
