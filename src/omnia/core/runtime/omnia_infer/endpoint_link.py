"""The endpoint omnia-infer is reached through: registered once, kept up to date, never duplicated.

A managed omnia-infer is an ordinary OpenAI-compatible endpoint to the rest of Omnia (ADR-022's
named endpoints): every AI feature can choose it, the Keys tab shows it, and no provider code
knows it is local. What makes it the managed one is ``runtime = "omnia_infer"`` on its table —
which is also how the hub knows to wake the runtime before each call (ADR-049).

:class:`OmniaInferEndpointLink` is the only writer, through the same repository methods the Keys
tab uses (``add_custom_provider`` / ``set_provider_fields``), so the key lands in the secrets
store exactly as a typed one would. Safe to run on every start:

* the endpoint that already carries ``runtime = "omnia_infer"`` is updated, whatever the learner
  renamed it to;
* otherwise one is created as "omnia-infer (local)", or "omnia-infer (local) 2", … when the learner
  already has an endpoint of that name (theirs is never edited or taken over);
* nothing is written when the stored values already match — a start must not rewrite
  ``providers.toml`` (and drop every cached provider) for nothing;
* Omnia's default provider and every Per feature choice are left alone: the learner decides
  whether to use the local model.

Pure, apart from the repository it is handed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from omnia.core.config.models import custom_provider_name, label_in_use
from omnia.core.runtime.omnia_infer.spec import NAME

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository


class OmniaInferEndpointLink:
    """Finds, creates and updates the endpoint that carries ``runtime = "omnia_infer"``."""

    #: The label a new endpoint gets (persisted as the table name, ADR-010).
    LABEL: ClassVar[str] = "omnia-infer (local)"

    def __init__(self, repo: ConfigRepository) -> None:
        self._repo = repo

    def find(self) -> str:
        """The provider id of the managed endpoint, or ``""`` when there is none."""
        for label, settings in self._repo.llm_settings().custom.items():
            if getattr(settings, "runtime", "") == NAME:
                return custom_provider_name(label)
        return ""

    def token(self) -> str:
        """The managed endpoint's key (resolved from the secrets store), or ``""``."""
        provider = self.find()
        if not provider:
            return ""
        settings = self._repo.llm_settings().subsection(provider)
        return str(getattr(settings, "api_key", "") or "")

    def link(self, *, base_url: str, token: str, model: str) -> str:
        """Point the managed endpoint at ``base_url`` with ``token`` and ``model``.

        Creates the endpoint when there is none. Returns its provider id.
        """
        provider = self.find()
        if provider and self._matches(provider, base_url, token, model):
            return provider
        if not provider:
            provider = self._repo.add_custom_provider("llm", self._free_label())
        self._repo.set_provider_fields(
            "llm",
            provider,
            [
                ("base_url", "text", base_url),
                ("api_key", "secret", token),
                ("text_model", "text", model),
                ("runtime", "text", NAME),
            ],
        )
        return provider

    def _matches(self, provider: str, base_url: str, token: str, model: str) -> bool:
        settings = self._repo.llm_settings().subsection(provider)
        return (
            getattr(settings, "base_url", None) == base_url
            and getattr(settings, "api_key", None) == token
            and getattr(settings, "text_model", None) == model
        )

    def _free_label(self) -> str:
        """``LABEL``, or ``LABEL 2``, ``LABEL 3``, … — the first no endpoint uses."""
        taken = list(self._repo.llm_settings().custom)
        label, number = self.LABEL, 1
        while label_in_use(taken, label):
            number += 1
            label = f"{self.LABEL} {number}"
        return label
