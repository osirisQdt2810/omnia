"""Which of the learner's endpoints this computer's omnia-infer serves (ADR-068).

Installing omnia-infer adds no endpoint: the runtime's row shows the address it listens on and
its key, and the learner adds an endpoint with them in 🔑 Keys, like any server of their own.
What makes an endpoint the managed runtime's is therefore where it points: a loopback host
(``127.0.0.1``, ``localhost``, ``::1``) and the port the runtime was given (remembered after an
Uninstall, so a request there is told "not installed" rather than refused). That is how the
provider hub knows to wake the runtime before a call (ADR-049), and how the Assistant and the
endpoint's card in Keys recognise this computer's omnia-infer.

An endpoint an older build registered (``runtime = "omnia_infer"``, or 0.3's ``"omnia_llm"``)
is served too, whatever its address says.

When the runtime's address or key changes under the learner (its port was taken by another
program, they pressed New key, or the stored key was lost and a new one made),
:meth:`ServedEndpoints.follow` points the endpoints that reached the old one at the new one, so
what the learner added keeps working. It never adds an endpoint and never touches one that
pointed elsewhere.

Pure, apart from the repository it is handed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from omnia.core.config.models import custom_provider_name
from omnia.core.runtime.omnia_infer.settings import (
    RUNNING,
    STOPPED,
    OmniaInferSettings,
)
from omnia.core.runtime.omnia_infer.spec import LEGACY_NAME, NAME, SPEC

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository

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
    def points_at(base_url: str, port: int) -> bool:
        """Whether ``base_url`` reaches a loopback host on ``port`` (its path is not compared).

        Pure: ``http://localhost:8771/v1``, ``http://127.0.0.1:8771`` and
        ``http://[::1]:8771/v1/`` all point at port 8771; a URL with no port, another host, or
        a port that cannot be read points at nothing.
        """
        if not port:
            return False
        try:
            parts = urlsplit(str(base_url or "").strip())
            given = parts.port
        except ValueError:
            return False
        host = (parts.hostname or "").lower()
        return host in _LOOPBACK and given == port

    def address(self) -> str:
        """Where the installed runtime serves, or ``""`` while it is not installed."""
        choice = OmniaInferSettings(self._repo).read()
        installed = choice.desired in (RUNNING, STOPPED)
        return self.address_at(choice.port) if installed and choice.port else ""

    def serves(self, base_url: str) -> bool:
        """Whether ``base_url`` is the runtime's address: a loopback host on the port it was
        given. Still true once it is uninstalled (the port is remembered), so a request there
        is told "not installed — install it" by its waker instead of a refused connection.
        """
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

    def follow(
        self, *, port_before: int, port_now: int, key_before: str, key_now: str
    ) -> list[str]:
        """Point the endpoints that reached the runtime before at where it is now.

        An endpoint that pointed at ``port_before`` gets the address on ``port_now``. One of
        those, one already at ``port_now``, or one an older build registered for the runtime,
        that held ``key_before`` gets ``key_now``. With no ``key_before`` (the key was lost and
        a new one made), every endpoint at the runtime's address gets ``key_now``: whatever it
        held, the server no longer takes it. Any other endpoint is left alone. Writes nothing
        when nothing changed.

        Returns:
            The provider ids that were updated.
        """
        moved = bool(port_before) and port_before != port_now
        rekeyed = key_before != key_now
        if not (moved or rekeyed):
            return []
        updated: list[str] = []
        for label, endpoint in self._repo.llm_settings().custom.items():
            at_before = self.points_at(endpoint.base_url, port_before)
            here = at_before or self.points_at(endpoint.base_url, port_now)
            registered = endpoint.runtime in (NAME, LEGACY_NAME)
            if not (here or registered):
                continue
            fields: list[tuple[str, str, str]] = []
            if moved and at_before:
                fields.append(("base_url", "text", self.address_at(port_now)))
            if rekeyed and (
                (key_before and endpoint.api_key == key_before)
                or (not key_before and here and endpoint.api_key != key_now)
            ):
                fields.append(("api_key", "secret", key_now))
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
