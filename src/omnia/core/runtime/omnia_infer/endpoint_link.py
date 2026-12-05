"""The endpoint omnia-infer is reached through: registered once, kept up to date, never duplicated.

A managed omnia-infer is an ordinary OpenAI-compatible endpoint to the rest of Omnia (ADR-022's
named endpoints): every AI feature can choose it, the Keys tab shows it, and no provider code
knows it is local. What makes it the managed one is ``runtime = "omnia_infer"`` on its table —
which is also how the hub knows to wake the runtime before each call (ADR-049).

:class:`OmniaInferEndpointLink` is the only writer, through the same repository methods the
Keys tab uses (``add_custom_provider`` / ``set_provider_fields``), so the key lands in the
secrets store exactly as a typed one would. Safe to run on every start:

* the endpoint that already carries ``runtime = "omnia_infer"`` (or 0.3's ``"omnia_llm"``) is
  updated, whatever the learner renamed it to;
* otherwise one is created as "omnia-infer (local)", or "omnia-infer (local) 2", … when the
  learner already has an endpoint of that name (theirs is never edited or taken over);
* nothing is written when the stored values already match — a start must not rewrite
  ``providers.toml`` (and drop every cached provider) for nothing;
* Omnia's default provider and every Per feature choice are left alone: the learner decides
  whether to use the local model.

**The rename (ADR-010).** An endpoint omnia-llm 0.3 registered is called "omnia-llm (local)" and
carries ``runtime = "omnia_llm"``. :meth:`migrate` relabels it "omnia-infer (local)" through
:meth:`ConfigRepository.rename_custom_provider`, which keeps the old label as an alias: a synced
preset or a Smart Notes field that pinned ``custom:omnia-llm (local)`` still resolves to it. A
label the learner chose is never renamed.

Pure, apart from the repository it is handed.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, ClassVar

from omnia.core.config.models import custom_provider_label, label_in_use
from omnia.core.runtime.omnia_infer.spec import LEGACY_NAME, NAME

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository


class OmniaInferEndpointLink:
    """Finds, creates and updates the endpoint that carries ``runtime = "omnia_infer"``."""

    #: The label a new endpoint gets (persisted as the table name, ADR-010).
    LABEL: ClassVar[str] = "omnia-infer (local)"
    #: The label omnia-llm 0.3 gave it, renamed by :meth:`migrate` (kept as an alias).
    LEGACY_LABEL: ClassVar[str] = "omnia-llm (local)"

    def __init__(self, repo: ConfigRepository) -> None:
        self._repo = repo

    def find(self) -> str:
        """The provider id of the managed endpoint, or ``""`` when there is none."""
        settings = self._repo.llm_settings()
        for provider in settings.custom_providers():
            runtime = getattr(settings.subsection(provider), "runtime", "")
            if runtime in (NAME, LEGACY_NAME):
                return provider
        return ""

    def token(self) -> str:
        """The managed endpoint's key (resolved from the secrets store), or ``""``."""
        provider = self.find()
        if not provider:
            return ""
        settings = self._repo.llm_settings().subsection(provider)
        return str(getattr(settings, "api_key", "") or "")

    def models(self) -> tuple[str, str]:
        """The managed endpoint's ``(text_model, stt_model)``; empty while there is none."""
        settings = self._repo.llm_settings().subsection(self.find())
        return (
            str(getattr(settings, "text_model", "") or ""),
            str(getattr(settings, "stt_model", "") or ""),
        )

    def migrate(self) -> str:
        """Bring an endpoint omnia-llm 0.3 registered up to date; its provider id, or ``""``.

        ``runtime`` becomes ``"omnia_infer"``, and the label 0.3 gave it ("omnia-llm (local)",
        or "omnia-llm (local) 2", …) becomes the new one, the old kept as an alias. Writes
        nothing when there is nothing to change.
        """
        provider = self.find()
        if not provider:
            return ""
        label = custom_provider_label(provider)
        if re.fullmatch(re.escape(self.LEGACY_LABEL) + r"( \d+)?", label):
            provider = self._repo.rename_custom_provider(
                "llm", provider, self._free_label()
            )
        settings = self._repo.llm_settings().subsection(provider)
        if getattr(settings, "runtime", "") != NAME:
            self._repo.set_provider_fields("llm", provider, [("runtime", "text", NAME)])
        return provider

    def link(
        self,
        *,
        base_url: str,
        token: str,
        model: str | None = None,
        stt_model: str | None = None,
    ) -> str:
        """Point the managed endpoint at ``base_url`` with ``token`` and its models.

        Creates the endpoint when there is none (its models empty: nothing is chosen until the
        learner picks one in Keys). ``model`` and ``stt_model`` of None keep what is stored.
        Returns its provider id.
        """
        provider = self.migrate()
        wanted = {"base_url": base_url, "api_key": token}
        if model is not None:
            wanted["text_model"] = model
        if stt_model is not None:
            wanted["stt_model"] = stt_model
        if provider and self._matches(provider, wanted):
            return provider
        if not provider:
            provider = self._repo.add_custom_provider("llm", self._free_label())
            wanted.setdefault("text_model", "")
        fields = [
            (key, "secret" if key == "api_key" else "text", value)
            for key, value in wanted.items()
        ]
        self._repo.set_provider_fields(
            "llm", provider, [*fields, ("runtime", "text", NAME)]
        )
        return provider

    def _matches(self, provider: str, wanted: dict[str, str]) -> bool:
        settings = self._repo.llm_settings().subsection(provider)
        return getattr(settings, "runtime", "") == NAME and all(
            getattr(settings, key, None) == value for key, value in wanted.items()
        )

    def _free_label(self) -> str:
        """``LABEL``, or ``LABEL 2``, ``LABEL 3``, … — the first no endpoint uses."""
        taken = list(self._repo.llm_settings().custom)
        label, number = self.LABEL, 1
        while label_in_use(taken, label):
            number += 1
            label = f"{self.LABEL} {number}"
        return label
