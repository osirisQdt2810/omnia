"""The settings elsewhere a sample feature leans on: that each exists, and what its row says."""

from __future__ import annotations

import pytest

import omnia.plugins  # noqa: F401  (runs every @register)
from omnia.core.components.config.schema import schema_from_model
from omnia.core.language.i18n import Text
from omnia.core.registry import get_registered
from omnia.gui.samples.library.leads import CardFronts, SettingLeads
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.sample import registered_sample_features
from omnia.plugins.samples.sample.elsewhere import DEFAULT_MODELS, MODEL_KINDS
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.library_fakes import FakeRepo

_WALK = "data-omnia-walk"
_FEATURES = registered_sample_features()
_DECLARED = [(f, e) for f in _FEATURES.values() for e in f.elsewhere]


class TestWhatTheFeaturesDeclare:
    @pytest.mark.parametrize(
        ("feature", "each"), _DECLARED, ids=[f"{f.id}-{e.id}" for f, e in _DECLARED]
    )
    def test_each_setting_exists_where_it_says(self, feature, each):
        if each.owner == DEFAULT_MODELS:
            assert each.key in MODEL_KINDS and isinstance(each.name, Text)
        else:
            owner = get_registered()[each.owner]
            keys = {field.key for field in schema_from_model(owner.config_model)}
            assert each.key in keys, "renamed or removed: its row would be gone"
        assert isinstance(each.here, Text) and each.here.vi
        assert len(each.here) <= 60, "a few words"

    @pytest.mark.parametrize("feature", _FEATURES.values(), ids=list(_FEATURES))
    def test_each_feature_has_its_few_words(self, feature):
        assert isinstance(feature.brief, Text) and feature.brief.vi
        assert len(feature.brief) <= 70

    def test_what_a_sample_says_is_unused_is_there_to_be_unused(self):
        for sample in SampleCatalog(REPO_ROOT / "docs" / "samples").samples(
            include_hidden=True
        ):
            for decl in sample.manifest.features:
                feature = _FEATURES[decl.feature_id]
                known = set(feature.note_type_model.__fields__)
                known |= {each.id for each in feature.elsewhere}
                assert set(decl.unused) <= known, (sample.id, decl.feature_id)
                assert set(decl.note_type) <= known, (sample.id, decl.feature_id)


def _rows(sections=None, unused=(), fronts=None, enabled=True, models=None):
    repo = FakeRepo(sections)
    repo.is_enabled = lambda _id: enabled
    cards = fronts or {"Fill in": _WALK, "Dictation": _WALK, "Exam": "<div>"}
    leads = SettingLeads(
        repo, get_registered(), lambda _name: CardFronts(7, cards), models
    )
    rows = leads.rows(_FEATURES["lesson_walk"], "Listening", unused)
    return {row["target"]["pane"] + "." + row["name"]: row for row in rows}


def _scoped(section: str, off=(), **cards) -> dict:
    values = get_registered()[section].config_model().dict()
    stored = {
        name.replace("_", " "): {
            "values": {**values, **own},
            **({"enabled": False} if name in off else {}),
        }
        for name, own in cards.items()
    }
    return {section: {"note_type_overrides": {"7": {"name": "L", "cards": stored}}}}


class TestARow:
    def test_says_the_setting_whose_it_is_and_its_value(self):
        row = _rows()["auto_flip.Question shown for"]

        assert row["owner"] == "Auto Flip" and row["hue"] == "indigo"
        assert row["line"] == "Then the answer shows by itself."
        assert row["values"] == [{"text": "3 s", "cards": ""}]
        assert row["target"]["key"] == "delay_question_seconds"
        assert row["target"]["note_type"] == "7"
        assert row["on"] is None and row["note"] == ""

    def test_cards_that_differ_have_a_line_each_and_open_on_the_first(self):
        sections = _scoped(
            "auto_flip",
            Fill_in={"delay_question_seconds": 15},
            Dictation={"delay_question_seconds": 30},
        )

        row = _rows(sections)["auto_flip.Question shown for"]

        assert row["values"] == [
            {"text": "15 s", "cards": "Fill in"},
            {"text": "30 s", "cards": "Dictation"},
        ]
        assert row["target"]["card"] == "Fill in"

    def test_only_the_cards_it_works_on_count(self):
        sections = _scoped("auto_flip", Exam={"delay_question_seconds": 90})

        assert _rows(sections)["auto_flip.Question shown for"]["values"] == [
            {"text": "3 s", "cards": ""}
        ]

    def test_a_choice_a_switch_and_a_mark_read_as_their_own_form_says_them(self):
        sections = _scoped(
            "voice_answer",
            Fill_in={"mode": "auto", "move_on_when_right": True},
            Dictation={"mode": "auto", "move_on_when_right": True},
        )
        rows = _rows(sections)

        assert rows["voice_answer.How recording starts"]["values"][0]["text"] == (
            "Auto (hands-free)"
        )
        moves = rows["voice_answer.When the answer is right: move on"]
        assert moves["values"] == [{"text": "On", "cards": ""}]
        assert rows["answer_grading.Pass mark"]["values"][0]["text"].endswith("%")

    def test_a_mark_on_a_track_leads_to_the_row_that_draws_it(self):
        assert (
            _rows()["answer_grading.Good from"]["target"]["key"] == "choice_hard_from"
        )

    def test_a_setting_whose_own_switch_is_off_is_not_listed(self):
        tries = "voice_answer.Tries at most"
        on = _scoped(
            "voice_answer",
            Fill_in={"say_again_when_wrong": True, "say_again_tries": 3},
            Dictation={"say_again_when_wrong": True, "say_again_tries": 3},
        )
        off = _scoped(
            "voice_answer",
            Fill_in={"say_again_when_wrong": False},
            Dictation={"say_again_when_wrong": False},
        )

        assert _rows(on)[tries]["values"] == [{"text": "3 tries", "cards": ""}]
        assert tries not in _rows(off)

    def test_what_does_not_matter_on_its_cards_is_left_out(self):
        assert "answer_grading.Pass mark" not in _rows(
            unused=["answer_grading.threshold"]
        )

    def test_a_feature_that_is_off_says_so_and_still_leads_there(self):
        row = _rows(enabled=False)["auto_flip.Question shown for"]
        assert row["note"] == "off" and row["target"]["pane"] == "auto_flip"

        cards = _scoped(
            "auto_flip", off=("Fill_in", "Dictation"), Fill_in={}, Dictation={}
        )
        assert _rows(cards)["auto_flip.Question shown for"]["note"] == (
            "off on this note type"
        )
