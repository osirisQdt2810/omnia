"""What an omnia-infer endpoint's ``/admin`` call can fail with, beyond a plain
:class:`~omnia.core.intelligence.providers.errors.ProviderError`."""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text


class InferRefusedError(ProviderError):
    """The server refused (``{"error": {"code"}}``): ``code`` is its stable ``ErrorCode``, and
    the message Omnia's own words for it."""

    def __init__(self, message: Text, *, status_code: int, code: str) -> None:
        super().__init__(message, status_code=status_code)
        self.code = code


class ServerTooOldError(ProviderError):
    """The endpoint is an omnia-infer older than 0.8: Omnia does not speak its API."""


class NotInferServerError(ProviderError):
    """The endpoint answers no ``/admin`` and is not an omnia-infer (a stock server)."""
