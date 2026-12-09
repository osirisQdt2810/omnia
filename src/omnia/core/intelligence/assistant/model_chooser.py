"""Which model answers the Assistant: the learner's choice, the local runtime, the default, or none.

In order (ADR-047, decision 12):

1. **The stored choice** for the ``assistant`` consumer (Model, in the Assistant's pane).
   A stored blank choice is "Omnia's default", chosen on purpose: it goes to step 3.
2. **This computer's omnia-infer**: the first endpoint in Keys it serves (one at its address,
   ADR-068) with a text model chosen on its card, when the runtime is installed and the learner
   left it running (``desired = running``) — even if its
   process is not up yet: the hub's waker starts it on the first request. Stopped by the
   learner, it is ``stopped``: the pane says to press Restart, and nothing wakes it (ADR-049's
   lifecycle rule).
3. **Omnia's default text provider**, when it has what it needs to answer (a key, a credential
   file, or an address).
4. Otherwise **needs setup**: the pane offers to open AI settings.

Called on the answer's worker thread, and on the Qt main thread when the Assistant names its
model (the composer's Model chip, drawn with the page and after every answer): it reads settings
and the runtime's status, a loopback check with a one-second timeout that never starts or stops
anything, so it is cheap enough for either.

Pure, apart from the repository and the runtime it is handed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final, Literal

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.prompting.budget import ContextBudget

logger = get_logger("assistant")

#: The consumer id the Assistant's own model choices are stored under (ADR-048, persisted).
CONSUMER = "assistant"

#: What a pick says about whether it can answer.
PickState = Literal["ready", "stopped", "needs_setup"]
READY: Final = "ready"
STOPPED: Final = "stopped"
NEEDS_SETUP: Final = "needs_setup"
#: omnia-infer's ``desired`` once the learner installed or restarted it (``"stopped"`` after Stop).
RUNNING = "running"


@dataclass(frozen=True)
class ModelPick:
    """What answers, and whether it can.

    Attributes:
        provider: The provider id to pin, or ``""`` to follow the consumer's preset (the stored
            choice, else Omnia's default).
        local: It runs on this computer. The pane says a first answer may take a moment to
            start; the answer itself is asked and checked the same as any model's (ADR-058).
        state: ``ready``, ``stopped`` (omnia-infer stopped by the learner) or ``needs_setup``.
        label: The provider as the footer names it.
        model: The model as the footer names it.
    """

    provider: str
    local: bool
    state: PickState
    label: str = ""
    model: str = ""


class AssistantModelChooser:
    """Picks the model (see the module docstring).

    Args:
        repo: The config repository (the preset, the providers' settings).
        runtime: The omnia-infer runtime (``status()`` and the endpoint's id), or None where it
            is not available.
    """

    def __init__(self, repo: Any, runtime: Any = None) -> None:
        self._repo = repo
        self._runtime = runtime

    def pick(self) -> ModelPick:
        """The model that answers now."""
        preset = self._repo.stored_ai_preset(CONSUMER)
        if "text" in preset.choices:
            choice = preset.choices["text"]
            if choice.provider:
                return self._chosen(choice.provider, choice.model)
            return self._default()
        managed = self._managed()
        if managed is not None:
            return managed
        return self._default()

    # --- the steps ----------------------------------------------------------------------
    def _chosen(self, provider: str, model: str) -> ModelPick:
        settings = self._repo.llm_settings().subsection(provider)
        if settings is None:
            # The choice synced from a computer that has this endpoint; this one does not.
            return ModelPick(provider, False, NEEDS_SETUP, label=self._label(provider))
        state: PickState = READY
        if self._served(provider) and self._desired() == STOPPED:
            state = STOPPED
        return ModelPick(
            "",
            self._is_local(settings),
            state,
            label=self._label(provider),
            model=model or str(getattr(settings, "text_model", "") or ""),
        )

    def _managed(self) -> ModelPick | None:
        if self._runtime is None:
            return None
        try:
            status = self._runtime.status()
            provider = self._endpoint_id()
        # Boundary: a runtime that cannot say where it stands is not chosen; the default may be.
        except Exception:
            logger.exception("assistant: could not read omnia-infer's status")
            return None
        if not provider or status.desired not in (RUNNING, STOPPED):
            return None
        if getattr(status.state, "value", "") == "not_installed":
            return None
        settings = self._repo.llm_settings().subsection(provider)
        model = str(getattr(settings, "text_model", "") or "")
        if not model:
            # Installed with no model yet: nothing is picked for the learner (they choose one
            # on the endpoint's card in Keys); the default, or "needs setup", answers instead.
            return None
        state: PickState = STOPPED if status.desired == STOPPED else READY
        return ModelPick(
            provider,
            True,
            state,
            label=self._label(provider),
            model=model,
        )

    def _default(self) -> ModelPick:
        settings = self._repo.llm_settings()
        provider = str(settings.provider or "")
        active = settings.subsection(provider) if provider else None
        if active is None or not self._can_answer(provider, active):
            return ModelPick("", False, NEEDS_SETUP)
        state: PickState = READY
        if self._served(provider) and self._desired() == STOPPED:
            state = STOPPED
        return ModelPick(
            "",
            self._is_local(active),
            state,
            label=self._label(settings.canonical_provider(provider)),
            model=str(getattr(active, "text_model", "") or ""),
        )

    # --- helpers ------------------------------------------------------------------------
    def _endpoint_id(self) -> str:
        """The first endpoint this computer's omnia-infer serves with a text model, or ""."""
        from omnia.core.system.native_runtimes.omnia_infer import ServedEndpoints

        settings = self._repo.llm_settings()
        for provider in ServedEndpoints(self._repo).providers():
            if getattr(settings.subsection(provider), "text_model", ""):
                return provider
        return ""

    def _served(self, provider: str) -> bool:
        """Whether ``provider`` is an endpoint this computer's omnia-infer serves."""
        from omnia.core.system.native_runtimes.omnia_infer import ServedEndpoints

        return ServedEndpoints(self._repo).is_served(provider)

    def _desired(self) -> str:
        from omnia.core.system.native_runtimes.omnia_infer import OmniaInferSettings

        return OmniaInferSettings(self._repo).read().desired

    @staticmethod
    def _can_answer(provider: str, settings: Any) -> bool:
        """Whether a provider's settings hold what a call needs (a key, a file, an address)."""
        if getattr(settings, "api_key", ""):
            return True
        if getattr(settings, "credentials_path", "") or getattr(
            settings, "access_token", ""
        ):
            return bool(getattr(settings, "project", ""))
        # A self-hosted endpoint may take no key at all; its address is what it needs.
        return provider.startswith("custom:") and bool(
            getattr(settings, "base_url", "")
        )

    @staticmethod
    def _is_local(settings: Any) -> bool:
        return ContextBudget.is_local(
            {
                "runtime": getattr(settings, "runtime", ""),
                "base_url": getattr(settings, "base_url", ""),
            }
        )

    @staticmethod
    def _label(provider: str) -> str:
        return provider.removeprefix("custom:")
