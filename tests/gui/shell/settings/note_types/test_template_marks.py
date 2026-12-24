"""The marks a list of fields needs in the card templates: which are missing, and writing them."""

from __future__ import annotations

import pytest

from omnia.core.system import anki_compat
from omnia.gui.shell.settings.note_types import TemplateMarkOps

_TEMPLATES = [
    ("plain", "{{Word}}", "<p>{{Synonyms}}</p>"),
    ("marked", "", '<p data-omnia-field="Synonyms">{{Synonyms}}</p>'),
    ("scripted", "", "<script>'{{Synonyms}}'</script>"),
    ("without", "", "{{Word}}"),
]
_ALL = [name for name, _front, _back in _TEMPLATES]


@pytest.fixture
def written(monkeypatch) -> list:
    """The template backs written; a collection op runs at once."""
    saved: list = []

    def run(op, *, on_success, on_failure):
        try:
            changes = op("col")
        except Exception as error:
            on_failure(error)
        else:
            on_success(changes)

    monkeypatch.setattr(
        anki_compat, "note_type_template_sources", lambda name, col=None: _TEMPLATES
    )
    monkeypatch.setattr(anki_compat, "run_collection_op", run)
    monkeypatch.setattr(
        anki_compat,
        "set_template_backs",
        lambda col, name, backs: saved.append((name, backs)),
    )
    return saved


class TestMissing:
    def test_each_field_with_the_cards_it_is_not_marked_on(self, written):
        found = TemplateMarkOps().missing("Vocab", _ALL, ["Synonyms", "", "Synonyms"])

        assert found == {
            "cards": 4,
            "fields": [
                {"field": "Synonyms", "markable": ["plain"], "byHand": ["scripted"]}
            ],
        }

    def test_only_the_scopes_cards_are_looked_at(self, written):
        ops = TemplateMarkOps()

        assert ops.missing("Vocab", ["marked", "without"], ["Synonyms"])["fields"] == []
        assert ops.missing("Vocab", ["marked"], ["Synonyms"])["cards"] == 1

    def test_unreadable_templates_warn_of_nothing(self, monkeypatch):
        def broken(name, col=None):
            raise RuntimeError("closed")

        monkeypatch.setattr(anki_compat, "note_type_template_sources", broken)

        found = TemplateMarkOps().missing("Vocab", _ALL, ["Synonyms"])

        assert found == {"cards": 0, "fields": []}


class TestMark:
    def test_it_writes_the_cards_that_can_be_marked_and_tells_which(self, written):
        told: list = []
        TemplateMarkOps().mark("Vocab", _ALL, "Synonyms", told.append)

        back = '<p data-omnia-field="Synonyms">{{Synonyms}}</p>'
        assert written == [("Vocab", {"plain": back})]
        assert told == [{"cards": ["plain"]}]

    def test_a_failure_is_told(self, written, monkeypatch):
        def broken(col, name, backs):
            raise RuntimeError("no")

        monkeypatch.setattr(anki_compat, "set_template_backs", broken)
        told: list = []
        TemplateMarkOps().mark("Vocab", _ALL, "Synonyms", told.append)

        assert told == [{"error": "The card template could not be changed."}]
