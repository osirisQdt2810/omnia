"""Provider error type."""

from __future__ import annotations

import json
from typing import Optional


class ProviderError(RuntimeError):
    """Raised when an LLM/TTS provider fails (bad config, HTTP error, unsupported op).

    ``status_code`` carries the upstream HTTP status when the failure came from a response
    (e.g. 429 quota, 5xx transient), so callers/tests can distinguish a transient/quota limit
    from a wiring bug without parsing the message. ``body`` is that response's raw body, whole
    (the message keeps only its start): a caller that decodes a structured error body reads it
    from here, never from the message's text.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        body: Optional[bytes] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = body


def server_message(error: str) -> str:
    """The server's own ``{"error": {"message": …}}`` out of an HTTP error text, else ``error``.

    Every OpenAI-shaped server (and the add-on's own local servers) explains a refusal that
    way. "model.bin did not match its pinned checksum" is a sentence a learner can act on, where
    the raw ``HTTP 502 from http://127.0.0.1:…: {...}`` it arrives wrapped in is not.
    """
    start = error.find("{")
    if start < 0:
        return error
    try:
        body = json.loads(error[start:])
    except ValueError:
        return error
    detail = body.get("error") if isinstance(body, dict) else None
    message = detail.get("message") if isinstance(detail, dict) else detail
    return str(message) if isinstance(message, str) and message else error


def readable(exc: ProviderError) -> ProviderError:
    """``exc`` with its message replaced by the server's own, status code kept.

    A message with no server words in it is kept as it was raised — a
    :class:`~omnia.core.language.i18n.Text` keeps its Vietnamese.
    """
    message = exc.args[0] if exc.args else ""
    said = server_message(str(message))
    return ProviderError(
        message if said == str(message) else said, status_code=exc.status_code
    )
