"""What Memory Stages' page reads from the collection, and its setup check (NoteTypeInspector).

Nothing read is fatal: a collection that cannot be read reads as empty, and a check that cannot
read finds nothing — it must never stand between the learner and Save.
"""

from __future__ import annotations

import pytest

from omnia.core.system import anki_compat
from omnia.gui.reviewing.memory_stage.inspector import NoteTypeInspector
from omnia.plugins.reviewing.memory_stage.rendering import CardRenderer, RenderOutcome
from omnia.plugins.reviewing.memory_stage.stages.template_spec import (
    NoteTypeSetup,
    SwapPair,
    TemplateSpec,
)


def _fail(*_args, **_kwargs):
    raise RuntimeError("no collection")


class TestReading:
    def test_what_cannot_be_read_reads_as_nothing(self, monkeypatch):
        for name in (
            "note_type_names",
            "note_type_template_names",
            "note_type_typed_template_names",
            "note_type_field_names",
        ):
            monkeypatch.setattr(anki_compat, name, _fail)
        inspector = NoteTypeInspector()

        assert inspector.note_types() == []
        assert inspector.templates("Vocab") == []
        assert inspector.typed_templates("Vocab") == []
        assert inspector.fields("Vocab") == []

    def test_what_can_be_read_is_read(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "note_type_names", lambda: ["Vocab"])
        monkeypatch.setattr(
            anki_compat, "note_type_template_names", lambda _n: ["Typing"]
        )

        inspector = NoteTypeInspector()

        assert inspector.note_types() == ["Vocab"] and inspector.templates("x") == [
            "Typing"
        ]


class TestTheCheck:
    def test_a_note_type_that_cannot_be_read_finds_nothing_and_is_read_once(
        self, monkeypatch
    ):
        reads: list[str] = []

        def fields(name):
            reads.append(name)
            raise RuntimeError("gone")

        monkeypatch.setattr(anki_compat, "note_type_field_names", fields)
        inspector = NoteTypeInspector()

        for _ in range(2):
            assert inspector.check("Vocab", NoteTypeSetup("Vocab")) == []
        assert reads == ["Vocab"]

    def test_a_chain_naming_a_missing_template_is_found_wanting(self, monkeypatch):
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

        found = NoteTypeInspector().check("Vocab", setup)

        assert [w.code for w in found] == ["template_missing"]


class TestTheSwapChoices:
    def test_each_template_offers_its_own_sides(self, monkeypatch):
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

        choices = NoteTypeInspector().swap_choices("Vocab")

        # Any kind may stand in for any other: each shown field offers every other.
        assert choices["Card 1"]["back"] == {
            "Definition": ["Word", "Example", "Def audio", "Ex audio"],
            "Def audio": ["Word", "Definition", "Example", "Ex audio"],
        }
        assert choices["Card 2"]["front"] == {
            "Definition": ["Word", "Example", "Def audio", "Ex audio"]
        }
        assert choices["Card 2"]["back"] == {
            "Word": ["Definition", "Example", "Def audio", "Ex audio"]
        }

    def test_a_note_type_that_cannot_be_read_offers_nothing(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "note_type_field_names", _fail)
        assert NoteTypeInspector().swap_choices("Vocab") == {}


class TestTheTrialRender:
    @pytest.fixture
    def read(self, monkeypatch):
        fields = ["Word", "Definition", "Example"]
        monkeypatch.setattr(anki_compat, "note_type_field_names", lambda _n: fields)
        monkeypatch.setattr(
            anki_compat,
            "note_type_template_sources",
            lambda _n: [("mean2word", "{{Definition}}", "{{FrontSide}}{{Word}}")],
        )
        monkeypatch.setattr(anki_compat, "note_type_is_cloze", lambda _n: False)
        note = {
            "Word": "resilient",
            "Definition": "able",
            "Example": "She is resilient.",
        }
        monkeypatch.setattr(
            anki_compat,
            "note_type_field_values",
            lambda *_a, **_k: [(11, dict(note)), (22, dict(note))],
        )

    @staticmethod
    def _setup(**values) -> NoteTypeSetup:
        spec = TemplateSpec(
            "mean2word",
            answer_field="Word",
            front_swaps=(SwapPair("Definition", "Example"),),
            **values,
        )
        return NoteTypeSetup("Vocab", templates={"mean2word": spec})

    def test_each_pair_is_rendered_on_the_sampled_cards_once_per_setup(
        self, monkeypatch, read
    ):
        tried: list[int] = []

        def note_card(nid, template):
            tried.append(nid)
            return f"card {nid}"

        monkeypatch.setattr(anki_compat, "note_template_card", note_card)
        monkeypatch.setattr(
            CardRenderer, "copy", lambda _self, _card, _plan: RenderOutcome(raised=True)
        )
        inspector = NoteTypeInspector()

        for _ in range(2):
            found = inspector.check("Vocab", self._setup())
            assert [w.code for w in found] == ["render_failed"]
        assert tried == [11, 22]  # the second check reused the first's renders

    def test_the_answer_shown_is_said_once(self, monkeypatch, read):
        monkeypatch.setattr(anki_compat, "note_template_card", lambda *_a: "card")
        monkeypatch.setattr(
            CardRenderer,
            "copy",
            lambda _self, _card, _plan: RenderOutcome("She is resilient.", "x"),
        )
        found = NoteTypeInspector().check("Vocab", self._setup())
        assert [w.code for w in found] == ["front_unmasked"]

        # The field check already says the answer is not in the example: said once.
        note = {"Word": "resilient", "Definition": "able", "Example": "She is strong."}
        monkeypatch.setattr(
            anki_compat, "note_type_field_values", lambda *_a, **_k: [(11, note)]
        )
        found = NoteTypeInspector().check("Vocab", self._setup())
        assert [w.code for w in found] == ["mask_unmatched"]

    def test_a_note_that_cannot_be_read_is_not_tried(self, monkeypatch, read):
        monkeypatch.setattr(anki_compat, "note_template_card", _fail)
        assert NoteTypeInspector().check("Vocab", self._setup()) == []


def _note_type(monkeypatch, templates: list[str], cloze: bool = False) -> None:
    """A note type with id 42 holding ``templates`` (a cloze one when ``cloze``)."""
    monkeypatch.setattr(anki_compat, "note_type_id", lambda _n: 42)
    monkeypatch.setattr(anki_compat, "note_type_template_names", lambda _n: templates)
    monkeypatch.setattr(anki_compat, "note_type_is_cloze", lambda _n: cloze)


class TestThePreviewsCard:
    def test_a_random_card_of_the_template_never_the_one_just_shown(self, monkeypatch):
        asked = []
        _note_type(monkeypatch, ["Card 1", 'Card "2"'])

        def find(query):
            asked.append(query)
            return [1, 2]

        monkeypatch.setattr(anki_compat, "find_card_ids", find)
        monkeypatch.setattr(anki_compat, "get_card", lambda cid: f"card {cid}")

        card = NoteTypeInspector.preview_card("Vocab", 'Card "2"', avoid=1)

        assert card == "card 2"
        assert asked == ["mid:42 card:2"]

    def test_none_when_there_is_no_such_card(self, monkeypatch):
        _note_type(monkeypatch, ["Card 1", "Card 2"])
        monkeypatch.setattr(anki_compat, "find_card_ids", lambda _q: [])
        assert NoteTypeInspector.preview_card("Vocab", "Card 2") is None
        assert NoteTypeInspector.preview_card("Vocab", "Card 9") is None
        monkeypatch.setattr(anki_compat, "find_card_ids", _fail)
        assert NoteTypeInspector.preview_card("Vocab", "Card 2") is None


class TestEachTemplatesOpenCards:
    def test_a_card_is_open_unless_suspended(self, monkeypatch):
        _note_type(monkeypatch, ["Card 1", "Card 2"])
        found = {
            "mid:42 card:1": [1, 2, 3],
            "mid:42 card:1 is:suspended": [],
            "mid:42 card:2": [4, 5, 6],
            "mid:42 card:2 is:suspended": [5, 6],
        }
        monkeypatch.setattr(anki_compat, "find_card_ids", found.__getitem__)

        counts = NoteTypeInspector.open_cards("Vocab")

        assert counts == {"Card 1": (3, 3), "Card 2": (1, 3)}

    def test_a_template_named_as_a_number_is_found_by_its_place(self, monkeypatch):
        # Anki reads "card:1" as the first template: a template named "1" in second place
        # must be searched as card:2, or it counts the first template's cards.
        _note_type(monkeypatch, ["Card A", "1"])
        found = {
            "mid:42 card:1": [1, 2],
            "mid:42 card:1 is:suspended": [],
            "mid:42 card:2": [3, 4],
            "mid:42 card:2 is:suspended": [3, 4],
        }
        monkeypatch.setattr(anki_compat, "find_card_ids", found.__getitem__)

        counts = NoteTypeInspector.open_cards("Vocab")

        assert counts == {"Card A": (2, 2), "1": (0, 2)}

    def test_a_cloze_templates_cards_are_all_of_its_note_types(self, monkeypatch):
        _note_type(monkeypatch, ["Cloze"], cloze=True)
        found = {"mid:42": [1, 2, 3], "mid:42 is:suspended": [2]}
        monkeypatch.setattr(anki_compat, "find_card_ids", found.__getitem__)

        assert NoteTypeInspector.open_cards("Vocab") == {"Cloze": (2, 3)}

    def test_nothing_when_it_cannot_be_read(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "note_type_id", lambda _n: None)
        assert NoteTypeInspector.open_cards("Gone") == {}
        monkeypatch.setattr(anki_compat, "note_type_id", _fail)
        assert NoteTypeInspector.open_cards("Vocab") == {}
