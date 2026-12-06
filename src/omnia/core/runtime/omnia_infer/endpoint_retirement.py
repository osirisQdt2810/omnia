"""The endpoint an older build registered for omnia-infer: removed once if nothing names it (ADR-068).

Up to ADR-068, installing omnia-infer added an endpoint, "omnia-infer (local)" (0.3: "omnia-llm
(local)"), marked ``runtime = "omnia_infer"``. A learner who had added their own endpoint for
the same server saw it twice in every picker. From ADR-068 on, the runtime adds none, and at the
first profile open on this build the old one is settled, once per machine:

* **Unused** — no model is chosen on its card, and no stored setting (Omnia's defaults, a
  feature's model, a preset, a Smart Notes field, …) holds its id or a label it had before — it is
  removed, like a removal in Keys.
* **In use** — a model chosen on its card (the Assistant answers through it with no setting
  naming it), or a setting naming it — it is kept, still marked as the runtime's (so the
  Assistant and the hub go on finding it), as an ordinary endpoint the learner can delete in
  Keys. Removing it would lose the learner's model choices, or leave a setting pointing at an
  endpoint that no longer exists, silently breaking a feature (ADR-010).
* **Cannot tell** — the synced settings could not be read (no collection open): nothing is
  done, and the next start asks again.

Its key is kept for the runtime first (:class:`~.runtime_key.RuntimeKey`), so the server goes on
taking the key other programs were given. The outcome is recorded in ``machine.toml``, so a kept
endpoint is never reconsidered.

"Names it" is read conservatively: any stored string, key or value, that CONTAINS the
endpoint's id (``custom:<label>``, compared case-insensitively) counts, so a false match keeps
an endpoint and never removes one in use.

Pure, apart from the repository it is handed.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any, Final

from omnia.core.config.models import custom_provider_label, custom_provider_name
from omnia.core.logging import get_logger
from omnia.core.runtime.omnia_infer.runtime_key import RuntimeKey
from omnia.core.runtime.omnia_infer.served_endpoints import ServedEndpoints
from omnia.core.runtime.omnia_infer.settings import OmniaInferSettings

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository

_logger = get_logger("omnia_infer")

REMOVED: Final = "removed"
KEPT: Final = "kept"

#: Reads the settings stored outside the repository's own files (the collection's), or None
#: when they cannot be read now.
StoredSettings = Callable[[], "Iterable[Any] | None"]


class RegisteredEndpointRetirement:
    """Settles an older build's registered endpoint once (see the module docstring).

    Args:
        repo: The profile's config repository (its own settings are always scanned).
        stored: Every other stored setting that may name an endpoint (the collection's), or
            None when they cannot be read now.
    """

    def __init__(self, repo: ConfigRepository, stored: StoredSettings) -> None:
        self._repo = repo
        self._stored = stored

    def run(self) -> str:
        """Settle it: :data:`REMOVED`, :data:`KEPT`, or ``""`` (nothing to do, or not now)."""
        settings = OmniaInferSettings(self._repo)
        if settings.registered_endpoint():
            return ""
        providers = ServedEndpoints(self._repo).registered()
        if not providers:
            return ""
        elsewhere = self._stored()
        if elsewhere is None:
            return ""
        RuntimeKey(self._repo).keep_registered()
        kept = False
        for provider in providers:
            if self._has_models(provider) or self._named(
                provider, [*elsewhere, self._repo_settings(provider)]
            ):
                kept = True
                _logger.info("omnia_infer: %s is in use; it stays in Keys", provider)
            else:
                self._repo.remove_custom_provider("llm", provider)
                _logger.info("omnia_infer: removed %s, which nothing used", provider)
        outcome = KEPT if kept else REMOVED
        settings.remember_registered_endpoint(outcome)
        return outcome

    def _has_models(self, provider: str) -> bool:
        """Whether a model is chosen on its card: then it is in use with no setting naming it
        (the Assistant answers through it when its own Model is left on the default)."""
        settings = self._repo.llm_settings().subsection(provider)
        return any(
            str(getattr(settings, field, "") or "")
            for field in ("text_model", "image_model", "stt_model")
        )

    def _repo_settings(self, provider: str) -> dict[str, Any]:
        """Everything the repository holds, without the endpoint's own table."""
        stored = self._repo.raw_config()
        custom = stored.get("llm", {}).get("custom", {})
        if isinstance(custom, dict):
            custom.pop(custom_provider_label(provider), None)
        return stored

    def _named(self, provider: str, stored: Iterable[Any]) -> bool:
        """Whether any stored string contains the endpoint's id, or one it had before."""
        settings = self._repo.llm_settings().subsection(provider)
        former = [str(x) for x in getattr(settings, "former_labels", []) or []]
        ids = [provider, *(custom_provider_name(label) for label in former)]
        wanted = [item.casefold() for item in ids]
        return any(_mentions(value, wanted) for value in stored)


def _mentions(value: Any, wanted: list[str]) -> bool:
    """Whether ``value`` — a string, or a mapping / list of them, nested — contains one."""
    if isinstance(value, str):
        folded = value.casefold()
        return any(item in folded for item in wanted)
    if isinstance(value, dict):
        return any(
            _mentions(key, wanted) or _mentions(item, wanted)
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_mentions(item, wanted) for item in value)
    return False
