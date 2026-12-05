"""Which model the Pronunciation check re-checks with: always an explicit one (pure).

The choice is made in the shared two-source control and stored as ``recheck_provider`` +
``recheck_model``. Before that control, only ``recheck_model`` existed, holding a builtin size
or ``""``, which meant "the next size up from the model that heard the answer". There is no
such choice any more, so an older section is translated on read (ADR-024), never rewritten
until the learner saves the form:

* a provider is stored: that provider and its model, as they are (a remote endpoint's blank
  model is its own default);
* no provider, and a builtin size: that builtin size;
* anything else (``""``, or a size this build does not have): the builtin size one up from the
  one this computer runs now (``small.en`` → ``medium.en``), the largest when none is larger.
  When this computer's size cannot be read, the engine's own default stands in for it, so a
  broken provider section never preselects the largest (a ~3 GB download on the next save).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.logging import get_logger
from omnia.core.providers.stt import LOCAL_STT_MODELS, LOCAL_STT_PROVIDER
from omnia.core.providers.stt.faster_whisper import DEFAULT_MODEL, FasterWhisperSTT

logger = get_logger("voice_answer")

#: The longest model id kept from a stored choice (a hand-written one included).
_MAX_MODEL = 200


@dataclass(frozen=True)
class RecheckChoice:
    """One explicit re-check model: a provider id and its model id.

    Attributes:
        provider: The provider id, as the hub is asked with (``faster_whisper``, ``openai``,
            ``custom:<label>``); never blank.
        model: Its model: a builtin size, or what a remote one serves (``""``: its own default).
    """

    provider: str
    model: str

    @classmethod
    def of(cls, provider: str, model: str, machine_model: str) -> RecheckChoice:
        """The explicit choice a stored ``(provider, model)`` means.

        Args:
            provider: The stored ``recheck_provider`` (``""`` in a section written before it).
            model: The stored ``recheck_model``.
            machine_model: The size the builtin engine runs on this computer now, for a
                section that stores no explicit model (``""``: unknown, the engine's default
                stands in).
        """
        provider = str(provider or "").strip()
        model = str(model or "").strip()[:_MAX_MODEL]
        if provider and provider != LOCAL_STT_PROVIDER:
            return cls(provider, model)
        if model in LOCAL_STT_MODELS:
            return cls(LOCAL_STT_PROVIDER, model)
        larger = FasterWhisperSTT.next_size_up(machine_model or DEFAULT_MODEL)
        return cls(LOCAL_STT_PROVIDER, larger or LOCAL_STT_MODELS[-1])

    @classmethod
    def stored(cls, provider: str, model: str, hub: Any) -> RecheckChoice:
        """:meth:`of`, with this computer's size read off Voice Answer's provider ``hub``."""
        return cls.of(provider, model, cls.machine_model(hub))

    @staticmethod
    def machine_model(hub: Any) -> str:
        """The builtin size this computer runs now, or ``""`` when it cannot say.

        Voice Answer's own speech-to-text model when that is a builtin size, else the size the
        builtin engine is set to (``[stt.faster_whisper]``). Building a provider only reads
        settings, so this is cheap; one that cannot be built (an unknown provider, a broken
        section) is no reason to refuse to show the choice.
        """
        try:
            model = str(hub.stt().model)
            if model in LOCAL_STT_MODELS:
                return model
            return str(hub.stt(provider=LOCAL_STT_PROVIDER).model)
        # Boundary: the provider layer raises whatever a broken configuration makes it.
        except Exception as exc:
            logger.warning("voice_answer: no builtin size for the re-check: %s", exc)
            return ""

    def to_values(self) -> dict[str, str]:
        """The settings keys this choice is stored under."""
        return {"recheck_provider": self.provider, "recheck_model": self.model}
