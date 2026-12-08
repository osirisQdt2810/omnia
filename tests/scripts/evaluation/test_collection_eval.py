"""The collection eval's synthetic grading order (``scripts/evaluation/collection_eval.py``)."""

from __future__ import annotations

from scripts.evaluation.collection_eval import SyntheticCollection


class TestTheSyntheticGradingOrder:
    def test_it_builds_on_the_ease_pipeline_it_runs_against(self):
        # Built with the real EasePipeline: a registration the pipeline no longer accepts
        # would stop the whole collection eval before its first question.
        read_order = SyntheticCollection._grader_order()  # the callable the eval stores
        order = read_order()

        assert [(slot.plugin_id, slot.priority) for slot in order] == [
            ("typed_accuracy", 100),
            ("overdue_guard", 200),
        ]
