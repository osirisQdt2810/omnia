"""The Pronunciation check window's own picks: the hint, what it listens to, the sounds model
(pure).

A setting that only the Pronunciation check reads lives in its window, never in Voice Answer's
settings form: beside the re-check picker, **Hint the expected answer** (every transcription of
the take — the take, the re-check, Is it me or the model? — is sent the card's recognition
prompt, :class:`~..listening.recognition.hint.RecognitionHint`); above the results, **Listen
to** Words or Sounds (ADR-101) and, in Sounds, the **sounds model**. Each pick is remembered
with the settings (off the form: ``check_hint``, ``check_listens_to``, ``sounds_provider`` /
``sounds_model`` / ``sounds_mode``), like the re-check model, and the window starts on it next
time.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.core.intelligence.speech.pronunciation.modes import DEFAULT_MODE, MODES
from omnia.core.language.i18n import Text, tr
from omnia.plugins.reviewing.voice_answer.feedback.recheck_choice import RecheckChoice

#: The window's words for its own picks.
LABELS = {
    "hint": Text("Hint the expected answer", "Gợi ý đáp án"),
    "hint_help": Text(
        "Tells the speech model the answer the card expects before it hears your take, as "
        "grading does. Off: the check hears your take plainly.",
        "Cho model nhận dạng biết đáp án thẻ đang chờ trước khi nghe bản ghi của bạn, như "
        "phần chấm điểm. Tắt: phần kiểm tra nghe bản ghi của bạn mà không có gợi ý.",
    ),
    "listens_to": Text("Listen to", "Nghe"),
    "sounds_model": Text("Sounds model", "Model nghe âm"),
    "sounds_help": Text(
        "The model that hears your sounds: one installed on one of your own endpoints that "
        "hears sounds rather than words (AI settings → 🔑 Keys → your server's card).",
        "Model nghe các âm của bạn: một model đã cài trên một endpoint của riêng bạn, nghe âm "
        "thay vì nghe từ (Cài đặt AI → 🔑 Key → thẻ server của bạn).",
    ),
}


def _mode(value: Any) -> str:
    """A stored or sent mode id; one this build does not know reads as the default."""
    return value if isinstance(value, str) and value in MODES else DEFAULT_MODE


@dataclass(frozen=True)
class CheckOptions:
    """The window's picks.

    Attributes:
        hint: Whether the check sends the card's recognition prompt.
        listens_to: What the check listens to, a :data:`MODES` id.
        sounds: The sounds model (blank provider: none picked yet).
    """

    hint: bool = True
    listens_to: str = DEFAULT_MODE
    sounds: RecheckChoice = field(default_factory=lambda: RecheckChoice("", ""))

    @classmethod
    def stored(cls, settings: Any) -> CheckOptions:
        """The picks as Voice Answer's settings remember them."""
        return cls(
            bool(settings.check_hint),
            _mode(settings.check_listens_to),
            RecheckChoice.of(
                settings.sounds_provider, settings.sounds_model, settings.sounds_mode
            ),
        )

    def picked(self, data: Mapping[str, Any]) -> CheckOptions:
        """These picks with what the window sent changed (a pick it did not send stays)."""
        hint = data.get("hint")
        listens = data.get("listens_to")
        sounds = data.get("sounds")
        return CheckOptions(
            hint if isinstance(hint, bool) else self.hint,
            _mode(listens) if listens is not None else self.listens_to,
            (
                RecheckChoice.of(
                    *(
                        str(sounds.get(key) or "")
                        for key in ("provider", "model", "mode")
                    )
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
        """What the check sends for a take whose card's prompt is ``prompt``."""
        return prompt if self.hint else ""

    def to_values(self) -> dict[str, Any]:
        """The settings keys these picks are stored under."""
        return {
            "check_hint": self.hint,
            "check_listens_to": self.listens_to,
            "sounds_provider": self.sounds.provider,
            "sounds_model": self.sounds.model,
            "sounds_mode": self.sounds.mode,
        }

    def payload(self, sounds_picker: Mapping[str, Any]) -> dict[str, Any]:
        """The picks as the window draws them, every word in Omnia's language.

        Args:
            sounds_picker: The sounds model picker's ``{sources, labels, selected}``.
        """
        return {
            "labels": {key: tr(text) for key, text in LABELS.items()},
            "hint": self.hint,
            "listens_to": self.listens_to,
            "modes": [
                {"id": mode_id, "label": tr(label), "help": tr(MODES.help()[mode_id])}
                for mode_id, label in MODES.labels().items()
            ],
            "sounds": dict(sounds_picker) if self.hears_sounds else None,
        }
