"""``EasePipeline.grader_order``: which graders run, and in what order, without a card.

The Assistant's facts sheet states the grading order from this, so it must agree with the order
the fold itself uses, list describer-only graders where they would be described, and never
expose a callable or change what is registered.
"""

from __future__ import annotations

import dataclasses

import pytest

from omnia.core.reviewer.ease_pipeline import EasePipeline, GraderSlot


def _pipeline() -> EasePipeline:
    pipe = EasePipeline()
    pipe.add_transformer("overdue_guard", lambda c, e: 2, 200, yields_to_measured=True)
    pipe.add_transformer("typed_accuracy", lambda c, e: 4, 100)
    pipe.add_describer("typed_accuracy", lambda c: None, 100)
    pipe.add_describer("auto_flip", lambda c: None, 150)
    return pipe


class TestGraderOrder:
    def test_an_empty_pipeline_has_no_graders(self):
        assert EasePipeline().grader_order() == ()

    def test_graders_are_listed_in_the_order_the_grade_is_decided(self):
        assert _pipeline().grader_order() == (
            GraderSlot("typed_accuracy", 100, True, False),
            GraderSlot("auto_flip", 150, False, False),
            GraderSlot("overdue_guard", 200, True, True),
        )

    def test_a_tie_breaks_on_the_plugin_id_like_the_fold(self):
        pipe = EasePipeline()
        pipe.add_transformer("b", lambda c, e: None, 100)
        pipe.add_transformer("a", lambda c, e: None, 100)

        assert [slot.plugin_id for slot in pipe.grader_order()] == ["a", "b"]

    def test_a_transformer_wins_over_its_own_describers_priority(self):
        pipe = EasePipeline()
        pipe.add_describer("guard", lambda c: None, 10)
        pipe.add_transformer("guard", lambda c, e: None, 300)

        assert pipe.grader_order() == (GraderSlot("guard", 300, True, False),)

    def test_a_removed_grader_is_gone(self):
        pipe = _pipeline()
        pipe.remove_transformer("overdue_guard")
        pipe.remove_describer("auto_flip")

        assert [slot.plugin_id for slot in pipe.grader_order()] == ["typed_accuracy"]

    def test_reading_the_order_changes_nothing(self):
        pipe = _pipeline()
        before = pipe.grader_order()

        pipe.grader_order()

        assert pipe.grader_order() == before
        assert pipe.decide(object(), 3, apply=False).final == 2

    def test_a_slot_is_immutable(self):
        slot = GraderSlot("x", 1, True, False)
        with pytest.raises(dataclasses.FrozenInstanceError):
            slot.priority = 2  # type: ignore[misc]


class TestTheManagerReportsTheLivePipeline:
    def test_the_manager_answers_its_pipelines_order(self, tmp_path, config_dir):
        from omnia.core.components.config import ConfigLoader, ConfigRepository
        from omnia.core.manager import PluginManager
        from omnia.core.plugin import AddonPaths

        pipe = _pipeline()
        mgr = PluginManager(
            ConfigRepository(ConfigLoader(config_dir)),
            AddonPaths(tmp_path, tmp_path / "web", tmp_path / "uf"),
            ease=pipe,
        )

        assert mgr.grader_order() == pipe.grader_order()
