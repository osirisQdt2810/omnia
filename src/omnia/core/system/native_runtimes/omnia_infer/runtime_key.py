"""The key omnia-infer takes requests with: made by Omnia, kept in the secrets store (ADR-068).

omnia-infer adopts one key (``token adopt --stdin``), and the learner copies it from the runtime's
row into the endpoint they add in 🔑 Keys. Omnia keeps it under :data:`SECRET_NAME` in the
secrets store, never in a TOML, on a command line or in a log, and keeps it through an
Uninstall, so a reinstall adopts the same key and the learner's endpoint goes on working.

Before ADR-068 the key lived only on the endpoint Omnia registered (``runtime = "omnia_infer"``,
or 0.3's ``"omnia_llm"``). While nothing is stored under :data:`SECRET_NAME` yet, that endpoint's
key is read instead, so an existing install keeps its key; the next start stores it here.

Pure, apart from the repository it is handed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.system.native_runtimes.omnia_infer.spec import LEGACY_NAME, NAME

if TYPE_CHECKING:
    from omnia.core.components.config.repository import ConfigRepository

#: Where the key is kept in the secrets store (a persisted name, ADR-010). The ``runtime.``
#: domain cannot collide with a provider's ``<domain>.<provider>.<field>`` file.
SECRET_NAME = f"runtime.{NAME}.api_key"


class RuntimeKey:
    """Reads and keeps the runtime's key (see the module docstring)."""

    def __init__(self, repo: ConfigRepository) -> None:
        self._repo = repo

    def read(self) -> str:
        """The key, or ``""`` when Omnia has none (never installed, or the key was lost)."""
        return self._repo.secret(SECRET_NAME) or self.registered()

    def keep(self, token: str) -> None:
        """Store ``token`` as the key (nothing is written when it is already the one)."""
        if token and self._repo.secret(SECRET_NAME) != token:
            self._repo.store_secret(SECRET_NAME, token)

    def keep_registered(self) -> None:
        """Store the registered endpoint's key as the runtime's, unless one is stored already
        (a key made since is never replaced by an older one)."""
        if not self._repo.secret(SECRET_NAME):
            self.keep(self.registered())

    def registered(self) -> str:
        """The key on an endpoint an older build registered for the runtime, or ``""``."""
        settings = self._repo.llm_settings()
        for endpoint in settings.custom.values():
            if endpoint.runtime in (NAME, LEGACY_NAME) and endpoint.api_key:
                return str(endpoint.api_key)
        return ""
