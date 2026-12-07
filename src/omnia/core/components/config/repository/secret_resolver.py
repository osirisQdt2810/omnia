"""Credential references resolved before a loaded config is published (:class:`SecretResolver`)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from omnia.core.components.config.models import PROVIDER_SECTIONS, OmniaConfig
from omnia.core.components.config.storage.secrets_store import SecretsStore


class SecretResolver:
    """Turns every ``secret:`` / ``secret-file:`` reference in a config into the real value.

    The TOML stores only references (see :class:`SecretsStore`); providers and the hub get plain
    credentials, because every load is resolved here before it is published.
    """

    def __init__(self, secrets: SecretsStore) -> None:
        self._secrets = secrets

    def resolved(self, config: OmniaConfig) -> OmniaConfig:
        """``config`` with every credential reference resolved (see :meth:`resolve_secrets`)."""
        self.resolve_secrets(config)
        return config

    def resolve_secrets(self, config: OmniaConfig) -> None:
        """Replace any ``secret:`` / ``secret-file:`` reference in ``config``'s provider sections.

        Runs on every load, BEFORE the config is published, so providers receive plain
        credentials; the reference scheme is an on-disk concern only.

        Walks the DICT-valued subsections too, which is where the user's own endpoints live.
        Only direct ``BaseModel`` attributes were visited before, so a custom endpoint's
        ``secret:`` reference was handed to the provider verbatim — it authenticated with the
        literal string ``secret:llm.custom-mine.api_key`` and every request was rejected.
        """
        for domain in sorted(PROVIDER_SECTIONS):
            section = getattr(config, domain)
            for name in type(section).__fields__:
                self._resolve_in(getattr(section, name, None))

    def _resolve_in(self, value: Any) -> None:
        """Replace every credential reference inside ``value``, whatever shape it arrives in.

        One function for both shapes rather than two loops: the next settings model to hold a
        map of subsections gets this for free, and cannot be forgotten the way ``custom`` was.
        """
        if isinstance(value, dict):
            for item in value.values():
                self._resolve_in(item)
            return
        if not isinstance(value, BaseModel):
            return
        for field in type(value).__fields__:
            field_value = getattr(value, field, None)
            if self._secrets.is_ref(field_value):
                setattr(value, field, self._secrets.resolve(field_value))
