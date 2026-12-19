"""What the form says of the Scoring method on one page (:class:`ScoringFormNotes`, pure).

Drawn when the form is drawn, from the settings the page shows (Voice Answer's own, or a note
type's or card's): Bias recognition's ⓘ ends naming the Scoring method in use ("By sounds (phoneme
model)").

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any, Optional

from omnia.core.components.config.fields import ConfigField
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    fields as recognition_fields,
)

#: The last line of Bias recognition's ⓘ: how the Scoring model weighs a take on this page.
METHOD_IN_USE = Text(
    "• Scoring method in use: {method}.", "• Cách chấm điểm đang dùng: {method}."
)


#: A help text and one more line under it (each half from its own language).
_LINE_ADDED = Text("{help}\n{line}", "{help_vi}\n{line_vi}")  # i18n: keep (a frame)


class ScoringFormNotes:
    """The Scoring method's notes on one page's fields.

    Args:
        settings: The page's settings (their ``scoring_method`` and ``speech_choice()``); None
            when they cannot be read (nothing is noted).
    """

    def __init__(self, settings: Optional[Any]) -> None:
        self._settings = settings

    @classmethod
    def read(cls, values: Callable[[], Mapping[str, Any]]) -> ScoringFormNotes:
        """The notes of the settings ``values`` returns (a section, or the values on a note
        type's page); none when they cannot be read."""
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

        try:
            return cls(VoiceAnswerSettings.parse_obj(dict(values() or {})))
        # Boundary: values the model refuses (or a store that cannot say) name nothing.
        except (ValueError, TypeError, AttributeError):
            return cls(None)

    def speech_choice(self) -> AIChoice:
        """The page's own speech model (ADR-115); blank when it has none, or none is read."""
        return (
            self._settings.speech_choice() if self._settings is not None else AIChoice()
        )

    def apply(self, fields: Sequence[ConfigField]) -> list[ConfigField]:
        """``fields`` with the notes (see the module docstring)."""
        settings = self._settings
        if settings is None:
            return list(fields)
        labels = recognition_fields.SCORING_METHOD_LABELS
        method = labels.get(
            settings.scoring_method, labels[recognition_fields.BY_WORDS]
        )
        in_use = METHOD_IN_USE.format(method=method)
        return [
            (
                replace(field, help=self._joined(field.help, in_use))
                if field.key == "hint_strength"
                else field
            )
            for field in fields
        ]

    @staticmethod
    def _joined(help_text: str, line: Text) -> Text:
        """``help_text`` (a pair, or plain words) with ``line`` added as its last line."""
        return _LINE_ADDED.format(
            help=str(help_text),
            line=str(line),
            help_vi=getattr(help_text, "vi", "") or str(help_text),
            line_vi=line.vi,
        )
