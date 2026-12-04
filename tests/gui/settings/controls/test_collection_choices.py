"""The collection's decks and note types, as the pickers offer them."""

from __future__ import annotations

import pytest

from omnia.core import anki_compat
from omnia.gui.settings.controls.collection_choices import CollectionChoices


class TestReadingTheCollection:
    def test_names_are_sorted_as_anki_lists_them_once_each(self, monkeypatch):
        monkeypatch.setattr(
            anki_compat,
            "deck_names",
            lambda: [(3, "b::child"), (1, "Default"), (2, "a"), (4, "a")],
        )
        monkeypatch.setattr(anki_compat, "note_type_names", lambda: ["cloze", "Basic"])

        choices = CollectionChoices.read()

        assert choices.decks == ("a", "b::child", "Default")
        assert choices.note_types == ("Basic", "cloze")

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
