"""A client bounded by the provider limiter, and the process-wide default.

:class:`ThrottledHttpClient` (``limited_client``) wraps another
:class:`~omnia.core.system.network.transport.transport.HttpClient`; ``DEFAULT_HTTP_CLIENT`` is the
one every provider gets unless a test injects its own.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.system.network.transport.throttled.limited_client import (
    DEFAULT_HTTP_CLIENT,
    ThrottledHttpClient,
)

__all__ = ["DEFAULT_HTTP_CLIENT", "ThrottledHttpClient"]
