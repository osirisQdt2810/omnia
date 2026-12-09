"""Phrase Check's settings form: what its pane offers, and what moved to the Clippers page."""

from __future__ import annotations

from omnia.gui.shell.settings.form import panel_payload
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin
from omnia.plugins.intelligence.phrase_check.config import PhraseCheckSettings


def _rows() -> dict[str, dict]:
    plugin = PhraseCheckPlugin()
    payload = panel_payload(
        plugin_id=plugin.id,
        name=plugin.name,
        fields=plugin.config_schema(),
        values=PhraseCheckSettings().dict(),
        choices=CollectionChoices(decks=("Default",), note_types=("Basic",)),
    )
    return {row["key"]: row for row in payload["fields"]}


class TestTheForm:
    def test_the_save_deck_and_note_type_are_not_on_the_pane(self):
        """Each clipper sets its own on the Clippers page (AI → Features → Clippers)."""
        rows = _rows()

        assert "save_deck" not in rows and "save_note_type" not in rows
        assert "model" not in rows
        assert {"target_language", "language", "default_mode"} <= set(rows)

    def test_the_two_stay_on_the_model_for_the_clippers_to_fall_back_on(self):
        settings = PhraseCheckSettings()

        assert settings.save_deck == "Omnia::Phrase Check"
        assert settings.save_note_type == "Omnia Phrase Check"
