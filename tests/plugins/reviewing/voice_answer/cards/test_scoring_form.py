"""What the form says of the Scoring method on one page (pure)."""

from __future__ import annotations

from omnia.core.components.config.fields import ConfigField
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards.scoring_form import ScoringFormNotes
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

_FIELDS = [
    ConfigField(
        "hint_strength",
        "Bias recognition",
        "choice",
        help=Text("How much.", "Bao nhiêu."),
    ),
    ConfigField("neighbours", "Neighbours", "int", 3),
]


def _notes(**settings) -> dict[str, ConfigField]:
    fields = ScoringFormNotes(VoiceAnswerSettings(**settings)).apply(_FIELDS)
    return {field.key: field for field in fields}


def test_hint_strength_names_the_method_in_use():
    assert _notes()["hint_strength"].help.endswith(
        "Scoring method in use: By words (speech model)."
    )
    sounds = _notes(scoring_method="sounds")["hint_strength"].help
    assert sounds.endswith("By sounds (phoneme model).") and "Theo âm" in sounds.vi
    assert _notes()["neighbours"] == _FIELDS[1]


def test_settings_that_cannot_be_read_note_nothing():
    notes = ScoringFormNotes.read(lambda: {"neighbours": "lots"})

    assert notes.apply(_FIELDS) == _FIELDS
    assert notes.speech_choice().provider == ""
