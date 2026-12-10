"""What Memory Stages' page reads from the collection, and its setup check (NoteTypeInspector).

Nothing read is fatal: a collection that cannot be read reads as empty, and a check that cannot
read finds nothing — it must never stand between the learner and Save.
"""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.gui.reviewing.word_mastery.inspector import NoteTypeInspector
from omnia.plugins.reviewing.word_mastery.rendering import CardRenderer
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    NoteTypeSetup,
    TemplateSpec,
)


def _fail(*_args, **_kwargs):
    raise RuntimeError("no collection")


@pytest.fixture
def repo():
    return types.SimpleNamespace(
        is_enabled=lambda _id: False, raw_section=lambda _s: {}
    )


class TestReading:
    def test_what_cannot_be_read_reads_as_nothing(self, monkeypatch, repo):
        for name in (
            "note_type_names",
            "note_type_template_names",
            "note_type_typed_template_names",
            "note_type_field_names",
        ):
            monkeypatch.setattr(anki_compat, name, _fail)
        inspector = NoteTypeInspector(repo)

        assert inspector.note_types() == []
        assert inspector.templates("Vocab") == []
        assert inspector.typed_templates("Vocab") == []
        assert inspector.fields("Vocab") == []

    def test_what_can_be_read_is_read(self, monkeypatch, repo):
        monkeypatch.setattr(anki_compat, "note_type_names", lambda: ["Vocab"])
        monkeypatch.setattr(
            anki_compat, "note_type_template_names", lambda _n: ["Typing"]
        )

        inspector = NoteTypeInspector(repo)

        assert inspector.note_types() == ["Vocab"] and inspector.templates("x") == [
            "Typing"
        ]


class TestTheCheck:
    def test_a_note_type_that_cannot_be_read_finds_nothing_and_is_read_once(
        self, monkeypatch, repo
    ):
        reads: list[str] = []

        def fields(name):
            reads.append(name)
            raise RuntimeError("gone")

        monkeypatch.setattr(anki_compat, "note_type_field_names", fields)
        inspector = NoteTypeInspector(repo)

        for _ in range(2):
            assert inspector.check("Vocab", NoteTypeSetup("Vocab")) == []
        assert reads == ["Vocab"]

    def test_a_chain_naming_a_missing_template_is_found_wanting(
        self, monkeypatch, repo
    ):
        monkeypatch.setattr(anki_compat, "note_type_field_names", lambda _n: ["Front"])
        monkeypatch.setattr(
            anki_compat,
            "note_type_template_sources",
            lambda _n: [("Card 1", "{{Front}}", "{{FrontSide}}")],
        )
        monkeypatch.setattr(anki_compat, "note_type_is_cloze", lambda _n: False)
        monkeypatch.setattr(anki_compat, "note_type_field_values", lambda *_a, **_k: [])
        monkeypatch.setattr(anki_compat, "note_type_template_deck_ids", lambda _n: {})

        setup = NoteTypeSetup(
            "Vocab",
            templates={"Card 1": TemplateSpec("Card 1", unlocks_after="Card 9")},
        )

        found = NoteTypeInspector(repo).check("Vocab", setup)

        assert [w.code for w in found] == ["template_missing"]


class TestTheSwapChoices:
    def test_each_template_offers_its_own_sides(self, monkeypatch, repo):
        fields = ["Word", "Definition", "Example", "Def audio", "Ex audio"]
        monkeypatch.setattr(anki_compat, "note_type_field_names", lambda _n: fields)
        monkeypatch.setattr(
            anki_compat,
            "note_type_template_sources",
            lambda _n: [
                ("Card 1", "{{Word}}", "{{FrontSide}}{{Definition}}{{Def audio}}"),
                ("Card 2", "{{Definition}}{{type:Word}}", "{{Word}}"),
            ],
        )
        monkeypatch.setattr(anki_compat, "note_type_is_cloze", lambda _n: False)
        note = {
            "Word": "resilient",
            "Definition": "able to recover",
            "Example": "She was resilient.",
            "Def audio": "[sound:d.mp3]",
            "Ex audio": "e.mp3",
        }
        monkeypatch.setattr(
            anki_compat, "note_type_field_values", lambda *_a, **_k: [(1, note)]
        )
        monkeypatch.setattr(anki_compat, "note_type_template_deck_ids", lambda _n: {})

        choices = NoteTypeInspector(repo).swap_choices("Vocab")

        assert choices["Card 1"]["back"] == {"Def audio": ["Ex audio"]}
        assert choices["Card 2"]["front"] == {"Definition": ["Word", "Example"]}
        assert choices["Card 2"]["back"] == {}

    def test_a_note_type_that_cannot_be_read_offers_nothing(self, monkeypatch, repo):
        monkeypatch.setattr(anki_compat, "note_type_field_names", _fail)
        assert NoteTypeInspector(repo).swap_choices("Vocab") == {}


class TestThePreviewsFronts:
    @pytest.fixture
    def read(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "note_type_field_names", lambda _n: ["Front"])
        monkeypatch.setattr(
            anki_compat,
            "note_type_template_sources",
            lambda _n: [("Card 1", "{{Front}}", "{{FrontSide}}")],
        )
        monkeypatch.setattr(anki_compat, "note_type_is_cloze", lambda _n: False)
        monkeypatch.setattr(
            anki_compat,
            "note_type_field_values",
            lambda *_a, **_k: [(11, {"Front": "a"}), (22, {"Front": "b"})],
        )
        monkeypatch.setattr(anki_compat, "note_type_template_deck_ids", lambda _n: {})

    def test_the_sampled_notes_card_is_rendered_once_per_plan(
        self, monkeypatch, repo, read
    ):
        asked = []
        card = object()

        def note_card(nid, template):
            asked.append((nid, template))
            return card

        monkeypatch.setattr(anki_compat, "note_template_card", note_card)
        monkeypatch.setattr(
            CardRenderer, "front", lambda _self, c, plan: (f"front {plan}", "css")
        )

        fronts = NoteTypeInspector(repo).fronts("Vocab", 1, "Card 1", ["p1", "p2"])

        assert asked == [(22, "Card 1")]
        assert fronts == [("front p1", "css"), ("front p2", "css")]

    def test_no_card_no_note_or_a_failed_render_is_nothing(
        self, monkeypatch, repo, read
    ):
        inspector = NoteTypeInspector(repo)
        monkeypatch.setattr(anki_compat, "note_template_card", lambda *_a: None)
        assert inspector.fronts("Vocab", 0, "Card 1", ["p"]) == []
        assert inspector.fronts("Vocab", 5, "Card 1", ["p"]) == []

        monkeypatch.setattr(anki_compat, "note_template_card", _fail)
        assert inspector.fronts("Vocab", 0, "Card 1", ["p"]) == []
