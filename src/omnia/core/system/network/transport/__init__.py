"""HTTP client abstraction for the provider layer.

An :class:`HttpClient` (ABC) defines the small surface providers need; :class:`UrllibHttpClient`
is the stdlib-only implementation (so the add-on needs nothing vendored for HTTP, and runs
identically on macOS + Windows). Providers depend on the abstraction and receive a client by
injection (DIP), so tests pass a fake instead of monkeypatching globals.

Calls are blocking — run them off the Qt main thread (see CONVENTIONS Part 2 → Threading).
All failures raise :class:`~omnia.core.intelligence.providers.errors.ProviderError`.

- ``retry``: :class:`RetryPolicy`, which failures are retried and how long to wait.
- ``multipart``: a ``multipart/form-data`` body (:class:`MultipartFile`, ``encode_multipart``).
- ``transport``: :class:`HttpClient`, the surface providers depend on.
- ``stdlib``: :class:`UrllibHttpClient`, the stdlib implementation (a subpackage).
- ``throttled``: :class:`ThrottledHttpClient`, a client bounded by the provider limiter, and
  the process-wide ``DEFAULT_HTTP_CLIENT`` (a subpackage).
"""

from __future__ import annotations

from omnia.core.system.network.transport.multipart import (
    MultipartFile,
    encode_multipart,
)
from omnia.core.system.network.transport.retry import (
    RetryPolicy,
    parse_retry_after,
)
from omnia.core.system.network.transport.stdlib import (
    UrllibHttpClient,
)
from omnia.core.system.network.transport.throttled import (
    DEFAULT_HTTP_CLIENT,
    ThrottledHttpClient,
)
from omnia.core.system.network.transport.transport import (
    DEFAULT_TIMEOUT,
    HttpClient,
)

__all__ = [
    "DEFAULT_HTTP_CLIENT",
    "DEFAULT_TIMEOUT",
    "HttpClient",
    "MultipartFile",
    "RetryPolicy",
    "ThrottledHttpClient",
    "UrllibHttpClient",
    "encode_multipart",
    "parse_retry_after",
]
