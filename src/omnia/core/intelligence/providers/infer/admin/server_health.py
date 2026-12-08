"""``ServerHealth``: what a server's open ``GET /health`` says about it (pure).

omnia-infer 0.7 and newer answer ``{"status": "ok", "version": "0.8.0"}``; 0.6 and older answered
``{"ok": true}`` (some with a ``version``). ``status == "ok"`` alone is NOT enough to call a
server omnia-infer: a stock OpenAI-compatible server (llama.cpp's own ``GET /health``, hit
directly since :func:`~..client_factory.InferClientFactory._address` strips the ``/v1`` suffix)
answers exactly ``{"status": "ok"}`` too, with no version — that reads as a server that is not
an omnia-infer at all (vLLM, Ollama), the same as any other answer or none.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, ClassVar

_RELEASE = re.compile(r"(\d+)\.(\d+)")


@dataclass(frozen=True)
class ServerHealth:
    """One ``/health`` answer, read.

    Attributes:
        is_infer: The server is an omnia-infer, of any version.
        version: The version it says it runs; "" when it says none (0.5 and older).
    """

    #: The oldest omnia-infer release Omnia speaks to.
    MINIMUM: ClassVar[tuple[int, int]] = (0, 8)

    is_infer: bool
    version: str = ""

    @classmethod
    def read(cls, body: Any) -> ServerHealth:
        """``body``: the decoded JSON of ``GET /health``, or None when it answered none.

        ``ok: true`` is 0.6's own shape (too old, :attr:`supported` is False); ``status: "ok"``
        is only omnia-infer's when it carries a version :attr:`supported` can parse — without
        one it is indistinguishable from a stock server's generic health answer (llama.cpp's
        own ``GET /health`` says exactly ``{"status": "ok"}``), so that reads as not an
        omnia-infer at all, the same as any other answer or none.
        """
        if not isinstance(body, dict):
            return cls(False)
        version = str(body.get("version") or "")
        if body.get("ok") is True:
            return cls(True, version)
        if body.get("status") == "ok" and _RELEASE.match(version):
            return cls(True, version)
        return cls(False)

    @property
    def supported(self) -> bool:
        """An omnia-infer at :attr:`MINIMUM` or newer (a version it does not say is older)."""
        found = _RELEASE.match(self.version)
        if not self.is_infer or found is None:
            return False
        return (int(found.group(1)), int(found.group(2))) >= self.MINIMUM
