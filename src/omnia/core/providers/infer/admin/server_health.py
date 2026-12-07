"""``ServerHealth``: what a server's open ``GET /health`` says about it (pure).

omnia-infer 0.7 answers ``{"status": "ok", "version": "0.7.0"}``; 0.6 and older answered
``{"ok": true}`` (some with a ``version``). Any other answer, or none, is a server that is not an
omnia-infer at all (vLLM, Ollama).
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
    MINIMUM: ClassVar[tuple[int, int]] = (0, 7)

    is_infer: bool
    version: str = ""

    @classmethod
    def read(cls, body: Any) -> ServerHealth:
        """``body``: the decoded JSON of ``GET /health``, or None when it answered none."""
        if not isinstance(body, dict):
            return cls(False)
        if body.get("status") != "ok" and body.get("ok") is not True:
            return cls(False)
        return cls(True, str(body.get("version") or ""))

    @property
    def supported(self) -> bool:
        """An omnia-infer at :attr:`MINIMUM` or newer (a version it does not say is older)."""
        found = _RELEASE.match(self.version)
        if not self.is_infer or found is None:
            return False
        return (int(found.group(1)), int(found.group(2))) >= self.MINIMUM
