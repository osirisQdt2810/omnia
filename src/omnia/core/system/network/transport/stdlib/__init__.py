"""The stdlib implementation of :class:`~omnia.core.system.network.transport.transport.HttpClient`.

:class:`UrllibHttpClient` (``urllib_client``): urllib, retries, streaming; nothing vendored, the
same on macOS and Windows.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.system.network.transport.stdlib.urllib_client import (
    UrllibHttpClient,
)

__all__ = ["UrllibHttpClient"]
