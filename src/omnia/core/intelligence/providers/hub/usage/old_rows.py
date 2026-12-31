"""Usage rows as they were recorded before a call was counted under its configured provider.

They are synced (``omnia:usage``) and never rewritten (ADR-010): they are read here, each time.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, NamedTuple

from omnia.core.language.i18n import Text


class UsageKey(NamedTuple):
    """What a row of one kind counts; ``voice`` is ``""`` for text and images."""

    provider: str
    model: str
    voice: str = ""


#: The class name an older build recorded a call under -> how a row left under it is named. The
#: first served only the learner's own endpoints; the second, OpenAI and OpenRouter as well.
CLASS_LABELS: dict[str, Text] = {
    "infer": Text(
        "Your server (before this version)",
        "Server của bạn (trước phiên bản này)",
    ),
    "openai_compatible": Text(
        "Server or cloud service (before this version)",
        "Server hoặc dịch vụ trên mạng (trước phiên bản này)",
    ),
}


class OldRows:
    """Says what a stored row counts, whichever build wrote it.

    Args:
        kind: The rows' kind (``text`` / ``image`` / ``sound``).
        listed: What the table lists under its configured provider: where an older row belongs.
    """

    #: What an older build wrote for a voice (as for a model) nobody chose.
    _DEFAULT = "(default)"

    def __init__(self, kind: str, listed: Iterable[UsageKey]) -> None:
        self._kind = kind
        self._listed = set(listed)

    @classmethod
    def is_old(cls, kind: str, row: Mapping[str, Any]) -> bool:
        """Whether ``row`` is from before: a sound row without a ``voice``, or any other row
        under the name of the class several providers share."""
        if kind == "sound":
            return "voice" not in row
        return row.get("provider") in CLASS_LABELS

    @classmethod
    def own_key(cls, kind: str, row: Mapping[str, Any]) -> UsageKey:
        """What ``row`` says it counts; an old sound row's ``model`` is the voice it spoke in."""
        provider, model = str(row.get("provider", "")), str(row.get("model", ""))
        if kind != "sound":
            return UsageKey(provider, model)
        if cls.is_old(kind, row):
            return UsageKey(provider, "", "" if model == cls._DEFAULT else model)
        return UsageKey(provider, model, str(row["voice"] or ""))

    def key(self, row: Mapping[str, Any]) -> UsageKey:
        """The listed row ``row`` counts towards, or its own.

        An old row under a class name goes to the one listed row that class serves with the same
        model (text, image) or voice (sound). With none, or several, whose calls they were
        cannot be told, so it keeps a row of its own.
        """
        own = self.own_key(self._kind, row)
        if not self.is_old(self._kind, row) or own.provider not in CLASS_LABELS:
            return own
        same = "voice" if self._kind == "sound" else "model"
        found = [
            key
            for key in self._listed
            if getattr(key, same) == getattr(own, same)
            and self._class_name(key.provider) == own.provider
        ]
        return found[0] if len(found) == 1 else own

    def _class_name(self, provider: str) -> str:
        """The class name an older build recorded ``provider``'s calls under."""
        from omnia.core.components.config.models import custom_provider_label
        from omnia.core.intelligence.providers.llm.registry import get_llm
        from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY

        sound = self._kind == "sound"
        if custom_provider_label(provider):
            return "infer" if sound else "openai_compatible"
        cls = TTS_REGISTRY.get(provider) if sound else get_llm(provider)
        return cls.name if cls is not None else provider
