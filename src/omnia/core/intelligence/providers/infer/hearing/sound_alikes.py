"""``InferSoundAlikes``: the English words that sound like a word, asked of omnia-infer.

omnia-infer 1.3's ``GET /v1/audio/neighbours`` answers from a table it ships (CMUdict with a
feature-weighted phoneme edit distance, ranked by closeness and then by frequency): "pounce" ->
"pounds", "bounce", "pounced". Voice Answer's Sound-alikes hint puts a word among them in the
speech model's prompt. No model answers it, so any of the learner's omnia-infer endpoints will
do: they are asked in the order given, the first that answers wins, and every answer is kept
for the session (a word's neighbours never change within a release).

Pure, apart from the HTTP client it builds: no ``aqt``/``anki``. Blocking.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.language.i18n import Text
from omnia.core.system.network.transport import HttpClient

#: No endpoint could be asked.
NO_ENDPOINT = Text(
    "Sound-alikes need omnia-infer 1.3 or newer on one of your endpoints.",
    "Từ nghe giống cần omnia-infer 1.3 trở lên trên một endpoint của bạn.",
)


class InferSoundAlikes:
    """Asks the learner's omnia-infer endpoints for a word's sound-alikes.

    Args:
        configs: The endpoints' flattened configs (``base_url``, ``api_key``, ``runtime``), in
            the order to ask them.
        factory: Builds the endpoints' clients (DIP; tests inject a fake one).
        http: An HTTP client for the default factory (ignored when ``factory`` is given).
    """

    #: ``(word, language) -> neighbours``, the most ever asked for, kept for the session.
    _known: ClassVar[dict[tuple[str, str], tuple[str, ...]]] = {}
    _lock: ClassVar[threading.Lock] = threading.Lock()

    def __init__(
        self,
        configs: Sequence[Mapping[str, Any]],
        factory: Optional[InferClientFactory] = None,
        http: Optional[HttpClient] = None,
    ) -> None:
        self._configs = [dict(config) for config in configs]
        self._factory = factory or InferClientFactory(http)

    def neighbours(self, word: str, limit: int = 3, language: str = "en") -> list[str]:
        """At most ``limit`` words that sound like ``word`` (none for a word the table does
        not hold, or another language than English).

        Raises:
            ProviderError: No endpoint answered (none is set, all are unreachable, or every
                one is older than 1.3).
        """
        key = (word.strip().lower(), language or "en")
        with self._lock:
            known = self._known.get(key)
        if known is not None and len(known) >= limit:
            return list(known[:limit])
        found = self._ask(key[0], limit, key[1])
        with self._lock:
            if len(found) >= len(self._known.get(key, ())):
                self._known[key] = tuple(found)
        return found[:limit]

    def _ask(self, word: str, limit: int, language: str) -> list[str]:
        from omnia.core.intelligence.providers.infer.client import InferError

        failure: Optional[Exception] = None
        for config in self._configs:
            try:
                reply = self._factory.client(config).neighbours(word, limit, language)
            except (InferError, ProviderError, OSError) as exc:
                failure = exc
                continue
            return [str(other) for other in reply.neighbours]
        raise ProviderError(NO_ENDPOINT) from failure

    @classmethod
    def forget(cls) -> None:
        """Drop every kept answer (a test, or a newer server's table)."""
        with cls._lock:
            cls._known.clear()
