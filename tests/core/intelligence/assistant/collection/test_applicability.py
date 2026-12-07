"""Which switched-on features act on a deck or note type, and with which settings."""

from __future__ import annotations

from types import SimpleNamespace

from omnia.core.intelligence.assistant.collection import (
    FeatureApplicability,
    FeatureFact,
)
from omnia.core.plugin import FeatureTarget
from tests.core.intelligence.assistant.collection.stub_view import REGISTRY, StubRepo

_DECK = FeatureTarget(deck_id=10, deck="Longman Picture")
_TYPED = FeatureTarget(note_type="Longman Picture", typing_templates=("Spell",))


def _applicability(enabled=("per_deck", "typing", "plain"), sections=None, graders=()):
    repo = StubRepo(enabled, sections)
    return FeatureApplicability(repo, REGISTRY, lambda: graders)


class TestForTarget:
    def test_switched_off_features_are_left_out(self):
        facts = _applicability(enabled=("plain",)).for_target(_DECK)

        assert [f.plugin_id for f in facts] == ["plain"]

    def test_a_per_deck_row_beats_the_global_settings(self):
        sections = {"per_deck": {"per_deck": {"10": {"on": False}}}}

        facts = _applicability(sections=sections).for_target(_DECK)

        assert FeatureFact("per_deck", "per-deck row: off here") in facts

    def test_no_row_reads_as_the_global_settings(self):
        facts = _applicability().for_target(FeatureTarget(deck_id=20, deck="Spanish"))

        assert FeatureFact("per_deck", "no per-deck row: global settings") in facts

    def test_a_grader_says_which_templates_it_grades(self):
        facts = _applicability().for_target(_TYPED)

        assert FeatureFact("typing", "grades Spell") in facts
        assert FeatureFact("plain", "") in facts

    def test_always_on_features_speak_only_when_they_have_something_to_say(self):
        app = _applicability()

        on_picture = [f.plugin_id for f in app.for_target(_TYPED)]
        on_deck = [f.plugin_id for f in app.for_target(_DECK)]

        assert "library" in on_picture and "library" not in on_deck
        assert "setting" not in on_picture

    def test_a_feature_that_fails_costs_only_its_detail(self):
        class _Broken(REGISTRY["plain"]):
            def describe_target(self, repo, target):
                raise ValueError("bad settings")

        app = FeatureApplicability(StubRepo(("broken",)), {"broken": _Broken})

        assert app.for_target(_DECK) == [FeatureFact("broken", "")]


class TestGradingOrder:
    def test_only_graders_that_rewrite_the_grade_in_order(self):
        graders = (
            SimpleNamespace(plugin_id="typing", transforms=True),
            SimpleNamespace(plugin_id="auto_flip", transforms=False),
            SimpleNamespace(plugin_id="overdue", transforms=True),
        )

        assert _applicability(graders=graders).grading_order() == ["typing", "overdue"]
