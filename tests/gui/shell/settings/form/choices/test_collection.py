"""The collection's decks, note types and fields, as the pickers offer them."""

from __future__ import annotations

import pytest

from omnia.core.system import anki_compat
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices


class TestReadingTheCollection:
    def test_names_are_sorted_as_anki_lists_them_once_each(self, monkeypatch):
        monkeypatch.setattr(
            anki_compat,
            "deck_names",
            lambda: [(3, "b::child"), (1, "Default"), (2, "a"), (4, "a")],
        )
        monkeypatch.setattr(anki_compat, "note_type_names", lambda: ["cloze", "Basic"])
        monkeypatch.setattr(anki_compat, "note_type_field_names", lambda name: [])
        monkeypatch.setattr(anki_compat, "note_type_template_names", lambda name: [])

        choices = CollectionChoices.read()

        assert choices.decks == ("a", "b::child", "Default")
        assert choices.note_types == ("Basic", "cloze")

    def test_each_note_types_fields_keep_the_note_types_own_order(self, monkeypatch):
        fields = {"Basic": ["Front", "Back"], "Cloze": ["Text", "Back Extra"]}
        monkeypatch.setattr(anki_compat, "deck_names", lambda: [])
        monkeypatch.setattr(anki_compat, "note_type_names", lambda: list(fields))
        monkeypatch.setattr(anki_compat, "note_type_field_names", fields.__getitem__)
        monkeypatch.setattr(anki_compat, "note_type_template_names", lambda name: [])

        choices = CollectionChoices.read()

        assert choices.fields_of("Basic") == ("Front", "Back")
        assert choices.fields_of("Cloze") == ("Text", "Back Extra")

    def test_each_note_types_card_templates_keep_their_order(self, monkeypatch):
        templates = {"Basic": ["Card 1"], "Vocab": ["word2mean", "mean2word"]}
        monkeypatch.setattr(anki_compat, "deck_names", lambda: [])
        monkeypatch.setattr(anki_compat, "note_type_names", lambda: list(templates))
        monkeypatch.setattr(anki_compat, "note_type_field_names", lambda name: [])
        monkeypatch.setattr(
            anki_compat, "note_type_template_names", templates.__getitem__
        )

        choices = CollectionChoices.read()

        assert choices.templates_of("Vocab") == ("word2mean", "mean2word")
        assert choices.templates_of("Missing") == ()

    def test_a_collection_that_cannot_be_read_offers_nothing_and_does_not_raise(
        self, monkeypatch
    ):
        def closed():
            raise RuntimeError("collection is closed")

        monkeypatch.setattr(anki_compat, "deck_names", closed)

        assert CollectionChoices.read() == CollectionChoices()


class TestWhatAPickerOffers:
    _CHOICES = CollectionChoices(decks=("Default",), note_types=("Basic",))

    @pytest.mark.parametrize(
        ("kind", "names"), [("deck", ("Default",)), ("note_type", ("Basic",))]
    )
    def test_each_kind_gets_its_own_names(self, kind, names):
        assert self._CHOICES.names_for(kind) == names

    def test_any_other_kind_gets_none(self):
        assert self._CHOICES.names_for("text") == ()

    def test_every_note_types_fields_once_each_for_a_features_own_page(self):
        choices = CollectionChoices(
            fields_by_note_type={"Basic": ("Front", "Back"), "Vocab": ("Word", "Back")}
        )

        assert choices.all_fields() == ("Back", "Front", "Word")

    def test_a_note_type_it_does_not_have_has_no_fields(self):
        choices = CollectionChoices(fields_by_note_type={"Basic": ("Front", "Back")})

        assert choices.fields_of("Basic") == ("Front", "Back")
        assert choices.fields_of("Gone") == ()
