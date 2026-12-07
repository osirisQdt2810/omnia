"""Which of the learner's endpoints this computer's omnia-infer serves (ADR-068).

Installing omnia-infer adds no endpoint: the runtime's row shows the address it listens on and
its key, and the learner adds an endpoint with them in 🔑 Keys, like any server of their own.
What makes an endpoint the managed runtime's is therefore where it points: a loopback host
(``127.0.0.1``, ``localhost``, ``::1``) and the port the runtime was given (forgotten by an
Uninstall, so a server of the learner's own on it is never taken for the runtime). That is how the
provider hub knows to wake the runtime before a call (ADR-049), and how the Assistant and the
endpoint's card in Keys recognise this computer's omnia-infer.

An endpoint an older build registered (``runtime = "omnia_infer"``, or 0.3's ``"omnia_llm"``)
is served too, whatever its address says.

When the runtime's address or key changes under the learner (its port was taken by another
program, a reinstall that landed elsewhere, New key), :meth:`ServedEndpoints.follow` points the
endpoints that hold the runtime's key at its address and key, so what the learner added keeps
working. It never adds an endpoint, and an address alone is never proof that an endpoint is the
runtime's.

Pure, apart from the repository it is handed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from omnia.core.components.config.models import custom_provider_name
from omnia.core.system.native_runtimes.omnia_infer.settings import (
    RUNNING,
    STOPPED,
    OmniaInferSettings,
)
from omnia.core.system.native_runtimes.omnia_infer.spec import LEGACY_NAME, NAME, SPEC

if TYPE_CHECKING:
    from omnia.core.components.config.repository import ConfigRepository

#: The hosts that reach this computer (what the runtime listens on is ``SPEC.host``).
_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})


class ServedEndpoints:
    """The learner's endpoints this computer's omnia-infer serves (see the module docstring)."""

    def __init__(self, repo: ConfigRepository) -> None:
        self._repo = repo

    @staticmethod
    def address_at(port: int) -> str:
        """The address (Base URL) the runtime serves on ``port``."""
        return f"http://{SPEC.host}:{port}/v1"

    @staticmethod
    def loopback_port(base_url: str) -> int:
        """The port ``base_url`` reaches on a loopback host, or 0 (another host, no port, or
        a port that cannot be read). Its path is not compared."""
        try:
            parts = urlsplit(str(base_url or "").strip())
            given = parts.port
        except ValueError:
            return 0
        host = (parts.hostname or "").lower()
        return (given or 0) if host in _LOOPBACK else 0

    @classmethod
    def points_at(cls, base_url: str, port: int) -> bool:
        """Whether ``base_url`` reaches a loopback host on ``port``.

        Pure: ``http://localhost:8771/v1``, ``http://127.0.0.1:8771`` and
        ``http://[::1]:8771/v1/`` all point at port 8771; a URL with no port, another host, or
        a port that cannot be read points at nothing.
        """
        return bool(port) and cls.loopback_port(base_url) == port

    def address(self) -> str:
        """Where the installed runtime serves, or ``""`` while it is not installed."""
        choice = OmniaInferSettings(self._repo).read()
        installed = choice.desired in (RUNNING, STOPPED)
        return self.address_at(choice.port) if installed and choice.port else ""

    def serves(self, base_url: str) -> bool:
        """Whether ``base_url`` is the runtime's address: a loopback host on the port it was
        given. Uninstall forgets the port, so afterwards a server of the learner's own on that
        port is theirs again."""
        return self.points_at(base_url, OmniaInferSettings(self._repo).read().port)

    def is_served(self, provider: str) -> bool:
        """Whether endpoint ``provider`` is the runtime's: registered for it, or at its address."""
        settings = self._repo.llm_settings().subsection(provider)
        return settings is not None and self._served(settings)

    def providers(self) -> list[str]:
        """Every endpoint the runtime serves, in 🔑 Keys' order."""
        return [
            custom_provider_name(label)
            for label, endpoint in self._repo.llm_settings().custom.items()
            if self._served(endpoint)
        ]

    def registered(self) -> list[str]:
        """The endpoints an older build registered for the runtime (``runtime`` set)."""
        return [
            custom_provider_name(label)
            for label, endpoint in self._repo.llm_settings().custom.items()
            if endpoint.runtime in (NAME, LEGACY_NAME)
        ]

    def follow(self, *, port: int, key: str, key_before: str = "") -> list[str]:
        """Align the endpoints that hold the runtime's key with where it serves now.

        Idempotent: run after every start, and on New key. An endpoint proves it is the
        runtime's by its key (``key``, or ``key_before`` when New key just replaced it; both
        compared stripped): if its Base URL is a loopback address on another port (a port taken
        by another program, a reinstall that landed elsewhere), it gets the address on
        ``port``; if it held ``key_before``, it gets ``key``. An address alone proves nothing
        (another program may hold that port, and the learner's endpoint for it stays as they
        made it). Writes nothing when everything is already aligned.

        Returns:
            The provider ids that were updated.
        """
        key, key_before = key.strip(), key_before.strip()
        owned = {k for k in (key, key_before) if k}
        if not owned or not port:
            return []
        updated: list[str] = []
        for label, endpoint in self._repo.llm_settings().custom.items():
            held = str(endpoint.api_key or "").strip()
            if held not in owned:
                continue
            fields: list[tuple[str, str, str]] = []
            elsewhere = self.loopback_port(endpoint.base_url)
            if elsewhere and elsewhere != port:
                fields.append(("base_url", "text", self.address_at(port)))
            if held != key:
                fields.append(("api_key", "secret", key))
            if fields:
                provider = custom_provider_name(label)
                self._repo.set_provider_fields("llm", provider, fields)
                updated.append(provider)
        return updated

    def _served(self, endpoint: Any) -> bool:
        runtime = str(getattr(endpoint, "runtime", "") or "")
        if runtime in (NAME, LEGACY_NAME):
            return True
        return self.serves(str(getattr(endpoint, "base_url", "") or ""))
