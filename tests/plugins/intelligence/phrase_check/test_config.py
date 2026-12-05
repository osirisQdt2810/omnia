"""Phrase Check's settings form: where saved corrections go is picked, not typed."""

from __future__ import annotations

from omnia.gui.settings.controls.collection_choices import CollectionChoices
from omnia.gui.settings.form.config_panel import panel_payload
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
    def test_the_deck_and_the_note_type_are_pickers_that_take_a_new_name(self):
        rows = _rows()

        assert (rows["save_deck"]["control"], rows["save_deck"]["allowNew"]) == (
            "picker",
            True,
        )
        assert rows["save_deck"]["options"] == ["Default"]
        assert rows["save_note_type"]["options"] == ["Basic"]
        assert rows["save_note_type"]["allowNew"] is True

    def test_the_defaults_are_kept_though_the_collection_has_neither_yet(self):
        # Both are created on the first save, so a fresh collection lacks them.
        rows = _rows()

        assert rows["save_deck"]["value"] == PhraseCheckSettings().save_deck
        assert rows["save_note_type"]["value"] == PhraseCheckSettings().save_note_type
