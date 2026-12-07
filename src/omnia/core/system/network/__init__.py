"""Generic network transports (HTTP, WebSocket, pinned downloads) and the provider bound.

These are the low-level transports the provider layer is allowed to use. They live here
(rather than under ``core/intelligence/providers``) because they are not provider-specific: any code
that needs to talk HTTP or WebSocket can depend on them. Like everything in ``core/system/network``,
they stay pure-Python so the add-on vendors and runs on any OS / Anki-bundled Python.

Dependency direction: ``core/intelligence/providers/*`` may import ``core/system/network``, never the reverse — with
one deliberate exception, ``transport`` and ``pinned_download`` raising a
:class:`~omnia.core.intelligence.providers.errors.ProviderError`.
That exception is why the names below are resolved **lazily** (PEP 562, the same mechanism
:mod:`omnia.envs` uses) instead of being imported when this package is. Importing them eagerly
made ``import omnia.core.system.network.limiter`` — a module with no dependencies at all — run
``transport``, and therefore the whole provider package, and therefore ``transport`` again while it was
still half-built: a plain ``ImportError`` for whichever module happened to be imported first.
Nothing about the public surface changes; ``from omnia.core.system.network import HttpClient`` still
works, and now costs only the submodule it actually needs.

Also in this package:

- ``limiter``: A process-wide bound on how many provider requests may be in flight at once.
- ``progress_feedback``: A pinned download's conversation with the progress dialog it runs
  under.
- ``websocket``: A minimal RFC 6455 WebSocket client over a (TLS) socket — standard library
  only.
"""

from __future__ import annotations

from typing import Any

# Public name -> the submodule that defines it. One dict rather than one import per name, so a
# new export is one line and cannot drift from __all__.
_EXPORTS: dict[str, str] = {
    "DEFAULT_HTTP_CLIENT": "transport",
    "DEFAULT_TIMEOUT": "transport",
    "HttpClient": "transport",
    "RetryPolicy": "transport",
    "ThrottledHttpClient": "transport",
    "UrllibHttpClient": "transport",
    "PROVIDER_LIMITER": "limiter",
    "LimiterStats": "limiter",
    "ProviderLimiter": "limiter",
    "ByteStreamer": "pinned_download",
    "DownloadCancelledError": "pinned_download",
    "DownloadFailedError": "pinned_download",
    "DownloadFeedback": "pinned_download",
    "PinnedDownloader": "pinned_download",
    "RemoteAsset": "pinned_download",
    "UrllibByteStreamer": "pinned_download",
    "AnkiProgressFeedback": "progress_feedback",
    "OPCODE_BINARY": "websocket",
    "OPCODE_CLOSE": "websocket",
    "OPCODE_CONTINUATION": "websocket",
    "OPCODE_PING": "websocket",
    "OPCODE_PONG": "websocket",
    "OPCODE_TEXT": "websocket",
    "WebSocketClient": "websocket",
    "WebSocketError": "websocket",
}

__all__ = sorted(_EXPORTS)


def __getattr__(name: str) -> Any:
    # Resolved at access time, not at import time — see the module docstring.
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    import importlib

    module = importlib.import_module(f"{__name__}.{module_name}")
    return getattr(module, name)


def __dir__() -> list[str]:
    return list(__all__)
