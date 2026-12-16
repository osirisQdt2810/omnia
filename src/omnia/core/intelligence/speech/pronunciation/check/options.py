"""A Pronunciation check window's own picks: the hint, what it listens to, the sounds model
(pure).

Every page that shows the check draws the same three controls above its results (the shared
panel, ``gui/shell/kit/web/pronunciation-panel.js``): **Listen to** Words or Sounds (ADR-101),
in Sounds the **sounds model**, and **Hint the expected answer** (every transcription of the
take is sent the expected answer as its prompt). :class:`CheckOptions` holds them and words
them; each page keeps them its own way (Voice Answer remembers them with its settings, the
playground for as long as AI settings is open).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.core.intelligence.providers.presets import MODEL_MODES

# The registry alone: the modes import this package's report.
from omnia.core.intelligence.speech.pronunciation.modes.registry import (
    DEFAULT_MODE,
    MODES,
)
from omnia.core.language.i18n import Text, tr

#: The longest model id kept from a pick (a hand-written one included).
_MAX_MODEL = 200

#: The window's words for its own picks.
LABELS = {
    "hint": Text("Hint the expected answer", "Gợi ý đáp án"),
    "hint_help": Text(
        "Tells the speech model the expected answer before it hears your take. Off: the "
        "check hears your take plainly.",
        "Cho model nhận dạng biết đáp án mong đợi trước khi nghe bản ghi của bạn. Tắt: phần "
        "kiểm tra nghe bản ghi của bạn mà không có gợi ý.",
    ),
    "listens_to": Text("Listen to", "Nghe"),
    "sounds_model": Text("Sounds model", "Model nghe âm"),
    "sounds_help": Text(
        "The model that hears your sounds: one installed on one of your own endpoints that "
        "hears sounds rather than words.",
        "Model nghe các âm của bạn: một model đã cài trên một endpoint của riêng bạn, nghe âm "
        "thay vì nghe từ.",
    ),
    "keys_link": Text(
        "Download a sounds model in AI settings → Keys",
        "Tải một model nghe âm trong Cài đặt AI → Key",
    ),
}


@dataclass(frozen=True)
class ModelPick:
    """A model picked in the shared two-source control: a provider, its model, where it runs.

    Attributes:
        provider: The provider id the hub is asked with (``custom:<label>``); ``""``: none.
        model: Its model (``""``: its own default).
        mode: Where an endpoint runs it (``cpu``/``gpu``); ``""``: the server's own choice.
    """

    provider: str = ""
    model: str = ""
    mode: str = ""

    @classmethod
    def of(cls, provider: Any, model: Any, mode: Any = "") -> ModelPick:
        """The pick a stored or sent ``(provider, model, mode)`` means."""
        mode = str(mode or "").strip()
        return cls(
            str(provider or "").strip(),
            str(model or "").strip()[:_MAX_MODEL],
            mode if mode in MODEL_MODES else "",
        )

    @property
    def chosen(self) -> bool:
        """Whether it names a model."""
        return bool(self.provider and self.model)

    def payload(self) -> dict[str, str]:
        """The pick as the shared control starts on it."""
        return {"provider": self.provider, "model": self.model, "mode": self.mode}


def _mode(value: Any) -> str:
    """A stored or sent mode id; one this build does not know reads as the default."""
    return value if isinstance(value, str) and value in MODES else DEFAULT_MODE


@dataclass(frozen=True)
class CheckOptions:
    """The window's picks.

    Attributes:
        hint: Whether the check sends the expected answer as the take's prompt.
        listens_to: What the check listens to, a :data:`MODES` id.
        sounds: The sounds model (not :attr:`ModelPick.chosen`: none picked yet).
    """

    hint: bool = True
    listens_to: str = DEFAULT_MODE
    sounds: ModelPick = field(default_factory=ModelPick)

    @classmethod
    def of(cls, hint: Any, listens_to: Any, sounds: ModelPick) -> CheckOptions:
        """The picks as a page stored them (an unknown mode reads as the default)."""
        return cls(bool(hint), _mode(listens_to), sounds)

    def picked(self, data: Mapping[str, Any]) -> CheckOptions:
        """These picks with what the window sent changed (a pick it did not send stays)."""
        hint = data.get("hint")
        listens = data.get("listens_to")
        sounds = data.get("sounds")
        return CheckOptions(
            hint if isinstance(hint, bool) else self.hint,
            _mode(listens) if listens is not None else self.listens_to,
            (
                ModelPick.of(
                    *(sounds.get(key) for key in ("provider", "model", "mode"))
                )
                if isinstance(sounds, Mapping)
                else self.sounds
            ),
        )

    @property
    def hears_sounds(self) -> bool:
        """Whether the check listens to sounds too."""
        return MODES.create(self.listens_to).hears_sounds

    def prompt(self, prompt: str) -> str:
        """What the check sends for a take whose prompt would be ``prompt``."""
        return prompt if self.hint else ""

    def payload(
        self, sounds_picker: Mapping[str, Any], *, locked: bool = False
    ) -> dict[str, Any]:
        """The picks as the window draws them, every word in Omnia's language.

        Args:
            sounds_picker: The sounds model picker's ``{sources, labels, selected, empty}``.
            locked: The controls wait (a re-check or a probe is under way).
        """
        return {
            "labels": {key: tr(text) for key, text in LABELS.items()},
            "hint": self.hint,
            "listens_to": self.listens_to,
            "locked": locked,
            "modes": [
                {"id": mode_id, "label": tr(label), "help": tr(MODES.help()[mode_id])}
                for mode_id, label in MODES.labels().items()
            ],
            "sounds": dict(sounds_picker) if self.hears_sounds else None,
        }
