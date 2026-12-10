"""``EasePipeline.grader_order``: which features grade, and in what order, without a card.

The Assistant's facts sheet and Grading Status' order page read it, so it must agree with the
order the fold itself uses, list describer-only features where they would be described, say
what each grader measures, and never expose a callable or change what is registered.
"""

from __future__ import annotations

import dataclasses

import pytest

from omnia.core.reviewer.ease_pipeline import EasePipeline, GraderSlot, GradeSource

TYPED = frozenset({GradeSource.TYPED, GradeSource.CHOICE})


def _pipeline() -> EasePipeline:
    pipe = EasePipeline()
    pipe.add_transformer("overdue_guard", lambda c, e, **_: 2, 200, rule=True)
    pipe.add_transformer("answer_grading", lambda c, e, **_: None, 100, measures=TYPED)
    pipe.add_describer("auto_flip", lambda c: None)
    return pipe


class TestGraderOrder:
    def test_an_empty_pipeline_has_no_graders(self):
        assert EasePipeline().grader_order() == ()

    def test_graders_are_listed_in_the_order_the_grade_is_decided(self):
        assert _pipeline().grader_order() == (
            GraderSlot("auto_flip", 0, 0, False),
            GraderSlot("answer_grading", 100, 100, True, measures=TYPED),
            GraderSlot("overdue_guard", 200, 200, True, rule=True),
        )

    def test_an_override_moves_a_slot_and_keeps_its_default(self):
        pipe = _pipeline()
        pipe.set_order_overrides({"overdue_guard": 50})

        assert [
            (s.plugin_id, s.priority, s.default_priority) for s in pipe.grader_order()
        ] == [
            ("auto_flip", 0, 0),
            ("overdue_guard", 50, 200),
            ("answer_grading", 100, 100),
        ]

    def test_a_tie_breaks_on_the_plugin_id_like_the_fold(self):
        pipe = EasePipeline()
        pipe.add_transformer("b", lambda c, e, **_: None, 100)
        pipe.add_transformer("a", lambda c, e, **_: None, 100)

        assert [slot.plugin_id for slot in pipe.grader_order()] == ["a", "b"]

    def test_a_transformers_describer_is_listed_at_the_transformers_place(self):
        pipe = EasePipeline()
        pipe.add_transformer(
            "guard", lambda c, e, **_: None, 300, describer=lambda c: None
        )

        assert pipe.grader_order() == (GraderSlot("guard", 300, 300, True),)

    def test_a_removed_grader_is_gone_with_its_describer(self):
        pipe = _pipeline()
        pipe.remove_transformer("overdue_guard")
        pipe.remove_describer("auto_flip")

        assert [slot.plugin_id for slot in pipe.grader_order()] == ["answer_grading"]

    def test_reading_the_order_changes_nothing(self):
        pipe = _pipeline()
        before = pipe.grader_order()

        pipe.grader_order()

        assert pipe.grader_order() == before
        assert pipe.decide(object(), 3, apply=False, ease_max=4).final == 2

    def test_a_slot_is_immutable(self):
        slot = GraderSlot("x", 1, 1, True)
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
