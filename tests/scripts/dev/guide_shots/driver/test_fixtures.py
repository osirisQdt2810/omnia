"""Tests for ``SyntheticCollection``'s pure parts: a forged memory's date, the deck, the guard.

The dealing itself needs a real collection and runs in the scratch Anki; what is checked here is
the arithmetic a guide's picture depends on (a forged card shows the stage its recall says) and
the refusals a list author meets.
"""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.stages.memory import Recall
from scripts.dev.guide_shots.driver.fixtures import (
    DECK_ROOT,
    FORGED_DECAY,
    SyntheticCollection,
)
from scripts.dev.guide_shots.shot_list import (
    DeckSpec,
    NoteSpec,
    NoteTypeSpec,
    Shot,
    ShotList,
    Surface,
    TemplateSpec,
)

_SHOT = Shot(id="01-a", surface=Surface.SETTINGS, pane="x")


class TestAForgedMemory:
    @pytest.mark.parametrize("recall", [0.5, 0.8, 0.95])
    @pytest.mark.parametrize("stability", [1.5, 12.0, 90.0])
    def test_its_last_review_gives_the_recall_memory_stages_reads(
        self, recall, stability
    ):
        elapsed = SyntheticCollection.elapsed_days(recall, stability)
        read = Recall.of(
            stability_days=stability,
            ivl_days=0,
            elapsed_days=elapsed,
            decay=FORGED_DECAY,
        )

        assert read.retrievability == pytest.approx(recall, abs=1e-9)

    def test_a_stronger_memory_was_reviewed_longer_ago_for_the_same_recall(self):
        assert SyntheticCollection.elapsed_days(
            0.8, 30.0
        ) > SyntheticCollection.elapsed_days(0.8, 3.0)


class TestTheCardsStudied:
    _CARDS = {11: "word2mean", 12: "mean2word", 13: "wordweb"}

    def test_a_note_naming_templates_sets_its_other_cards_aside(self):
        spec = NoteSpec("w", "AnkiVocabulary", {}, templates=("mean2word",))

        assert SyntheticCollection.set_aside(spec, self._CARDS) == [11, 13]

    @pytest.mark.parametrize(
        "templates", [(), ("word2mean", "mean2word", "wordweb")], ids=["none", "all"]
    )
    def test_a_note_studied_whole_sets_nothing_aside(self, templates):
        spec = NoteSpec("w", "AnkiVocabulary", {}, templates=templates)

        assert SyntheticCollection.set_aside(spec, self._CARDS) == []


class TestTheDeck:
    def test_it_sits_under_the_demo_root_unless_the_list_names_it(self):
        plain = ShotList(guide="samples/learning-quiz", shots=(_SHOT,))
        named = ShotList(
            guide="assistant", shots=(_SHOT,), deck=DeckSpec(name="Python::01 Lists")
        )

        assert SyntheticCollection.deck_name(plain) == (
            f"{DECK_ROOT}::samples::learning-quiz"
        )
        assert SyntheticCollection.deck_name(named) == "Python::01 Lists"


class _Models:
    def __init__(self, existing):
        self._existing = existing

    def by_name(self, name):
        return self._existing.get(name)


class _Collection:
    def __init__(self, existing):
        self.models = _Models(existing)


class TestANoteType:
    def test_one_of_the_same_name_and_fields_is_reused(self):
        spec = NoteTypeSpec(
            "Demo", ("Front", "Back"), (TemplateSpec("C", "{{Front}}", ""),)
        )
        col = _Collection(
            {"Demo": {"id": 7, "flds": [{"name": "Front"}, {"name": "Back"}]}}
        )

        assert SyntheticCollection(col, samples_root=None).note_type(spec) == 7

    def test_one_of_the_same_name_with_other_fields_is_refused(self):
        spec = NoteTypeSpec(
            "Demo", ("Word", "Meaning"), (TemplateSpec("C", "{{Word}}", ""),)
        )
        col = _Collection({"Demo": {"id": 7, "flds": [{"name": "Word"}]}})

        with pytest.raises(ValueError, match="another name"):
            SyntheticCollection(col, samples_root=None).note_type(spec)
