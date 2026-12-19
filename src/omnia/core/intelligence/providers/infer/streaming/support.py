"""``StreamSupport``: which languages an endpoint's speech model follows live, asked once.

omnia-infer 1.5 lists a live model with the ``stream`` capability and its
``stream_languages`` (``GET /v1/models/{id}``). A model without it, a server that does not say
(older, or not an omnia-infer), or one that cannot be reached streams nothing: ``()``. An answer
is kept per endpoint and model for the session; a failure is not, so the next ask tries again.

Pure, apart from the client it is handed: no ``aqt``/``anki``. Blocking.
"""

from __future__ import annotations

import threading
from typing import Any, ClassVar

from omnia.core.components.logs import get_logger

logger = get_logger("providers")

#: The capability a live model lists (omnia-infer 1.5).
STREAM = "stream"


class StreamSupport:
    """The live languages of ``(endpoint, model)`` pairs, remembered for the session."""

    _known: ClassVar[dict[tuple[str, str], tuple[str, ...]]] = {}
    _lock: ClassVar[threading.Lock] = threading.Lock()

    @classmethod
    def languages(cls, client: Any, base_url: str, model: str) -> tuple[str, ...]:
        """The languages ``model`` on ``base_url`` transcribes live (``()``: none).

        Args:
            client: The endpoint's ``InferClient`` (its ``model(id)``).
            base_url: The endpoint's address, the key it is remembered under.
            model: The speech model's id.
        """
        key = (base_url, model)
        with cls._lock:
            if key in cls._known:
                return cls._known[key]
        try:
            row = client.model(model)
        # Boundary: an endpoint that cannot say streams nothing now; asked again next time.
        except Exception as exc:
            logger.info(
                "providers: cannot ask %s whether %s streams: %s", base_url, model, exc
            )
            return ()
        capabilities = tuple(getattr(row, "capabilities", ()) or ())
        languages = (
            tuple(str(code) for code in getattr(row, "stream_languages", ()) or ())
            if STREAM in capabilities
            else ()
        )
        with cls._lock:
            cls._known[key] = languages
        return languages

    @classmethod
    def known(cls, base_url: str, model: str) -> tuple[str, ...] | None:
        """What was learnt of ``model`` on ``base_url`` (None: not asked yet). Never blocks."""
        with cls._lock:
            return cls._known.get((base_url, model))

    @classmethod
    def forget(cls) -> None:
        """Forget every answer (a server updated; tests)."""
        with cls._lock:
            cls._known.clear()
