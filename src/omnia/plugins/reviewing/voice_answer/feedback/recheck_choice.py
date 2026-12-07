"""Which model the Pronunciation check re-checks with: always an explicit one (pure).

The choice is made in the shared two-source control and stored as ``recheck_provider`` +
``recheck_model``. A section written before that control existed (or one an older build wrote)
names no provider; it is translated on read (ADR-024), never rewritten until the learner saves
the form: Voice Answer's own speech-to-text choice stands in, read without building a provider
(:meth:`~omnia.core.intelligence.providers.hub.ProviderHub.preset_choice`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.components.logs import get_logger

logger = get_logger("voice_answer")

#: The longest model id kept from a stored choice (a hand-written one included).
_MAX_MODEL = 200


@dataclass(frozen=True)
class RecheckChoice:
    """One explicit re-check model: a provider id and its model id.

    Attributes:
        provider: The provider id, as the hub is asked with (``openai``, ``custom:<label>``),
            or ``""`` to follow Omnia's configured speech-to-text provider.
        model: Its model (``""``: its own default).
    """

    provider: str
    model: str

    @classmethod
    def of(cls, provider: str, model: str) -> RecheckChoice:
        """The explicit choice a stored ``(provider, model)`` means."""
        return cls(str(provider or "").strip(), str(model or "").strip()[:_MAX_MODEL])

    @classmethod
    def stored(cls, provider: str, model: str, hub: Any) -> RecheckChoice:
        """:meth:`of`, falling back to Voice Answer's own speech-to-text choice when the
        section names no provider (an older build's, or one written before the picker).
        """
        choice = cls.of(provider, model)
        return choice if choice.provider else cls(*cls._default_choice(hub))

    @staticmethod
    def _default_choice(hub: Any) -> tuple[str, str]:
        """Voice Answer's own effective speech-to-text choice, without building a provider.

        An unset preset's ``provider`` is already ``""`` (Omnia's configured one), which is
        exactly the picker's own "follow the default" meaning — nothing is lost by passing it
        straight through. One that cannot be read (a broken section) is no reason to refuse to
        show the picker.
        """
        try:
            choice = hub.preset_choice("stt")
            return choice.provider, choice.model
        # Boundary: the preset layer raises whatever a broken configuration makes it.
        except Exception as exc:
            logger.warning(
                "voice_answer: no default speech choice for the re-check: %s", exc
            )
            return "", ""

    def to_values(self) -> dict[str, str]:
        """The settings keys this choice is stored under."""
        return {"recheck_provider": self.provider, "recheck_model": self.model}
