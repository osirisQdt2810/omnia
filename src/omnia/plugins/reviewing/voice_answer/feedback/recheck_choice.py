"""Which model the Pronunciation check re-checks with: always an explicit one (pure).

The choice is made in the Pronunciation check's own picker (the shared two-source control) and
remembered as the last pick, ``check_provider`` + ``check_model`` (+ ``check_mode``, where an
endpoint runs it), which the picker starts on next time. Before the first pick, the model that
transcribed the take stands in: the card's own speech model (its note type's or card's,
ADR-115), else Voice Answer's own speech-to-text choice, read without building a provider
(:meth:`~omnia.core.intelligence.providers.hub.ProviderHub.preset_choice`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import MODEL_MODES

logger = get_logger("voice_answer")

#: The longest model id kept from a stored choice (a hand-written one included).
_MAX_MODEL = 200


@dataclass(frozen=True)
class RecheckChoice:
    """One explicit re-check model: a provider id, its model id, and where it runs.

    Attributes:
        provider: The provider id, as the hub is asked with (``openai``, ``custom:<label>``),
            or ``""`` to follow Omnia's configured speech-to-text provider.
        model: Its model (``""``: its own default).
        mode: Where an endpoint runs it (``cpu``/``gpu``), named in the re-check request's
            ``X-Omnia-Mode``; ``""``: the server's own choice.
    """

    provider: str
    model: str
    mode: str = ""

    @classmethod
    def of(cls, provider: str, model: str, mode: str = "") -> RecheckChoice:
        """The explicit choice a stored ``(provider, model, mode)`` means."""
        mode = str(mode or "").strip()
        return cls(
            str(provider or "").strip(),
            str(model or "").strip()[:_MAX_MODEL],
            mode if mode in MODEL_MODES else "",
        )

    @classmethod
    def stored(
        cls,
        provider: str,
        model: str,
        hub: Any,
        mode: str = "",
        heard_with: Mapping[str, str] = MappingProxyType({}),
    ) -> RecheckChoice:
        """:meth:`of`, falling back to the model that transcribed the take when no pick was
        made yet: ``heard_with``, the card's own speech model as the hub's pin
        (``{provider, model, mode}``), else Voice Answer's own speech-to-text choice (its mode
        included).
        """
        choice = cls.of(provider, model, mode)
        if choice.provider:
            return choice
        if heard_with.get("provider"):
            return cls.of(
                heard_with["provider"],
                heard_with.get("model", ""),
                heard_with.get("mode", ""),
            )
        return cls.of(*cls._default_choice(hub))

    @staticmethod
    def _default_choice(hub: Any) -> tuple[str, str, str]:
        """Voice Answer's own effective speech-to-text choice, without building a provider.

        An unset preset's ``provider`` is already ``""`` (Omnia's configured one), which is
        exactly the picker's own "follow the default" meaning — nothing is lost by passing it
        straight through. One that cannot be read (a broken section) is no reason to refuse to
        show the picker.
        """
        try:
            choice = hub.preset_choice("stt")
            return choice.provider, choice.model, choice.mode
        # Boundary: the preset layer raises whatever a broken configuration makes it.
        except Exception as exc:
            logger.warning(
                "voice_answer: no default speech choice for the re-check: %s", exc
            )
            return "", "", ""

    def to_values(self) -> dict[str, str]:
        """The settings keys this choice is stored under."""
        return {
            "check_provider": self.provider,
            "check_model": self.model,
            "check_mode": self.mode,
        }
