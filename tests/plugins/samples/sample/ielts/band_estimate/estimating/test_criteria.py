"""Which criteria an exam answer is judged on."""

from __future__ import annotations

from omnia.plugins.samples.sample.ielts.band_estimate.estimating.criteria import (
    CriteriaSet,
)


def _keys(criteria) -> list[str]:
    return [criterion.key for criterion in criteria]


class TestWriting:
    def test_task_2_is_judged_on_all_four(self):
        found = CriteriaSet.writing(2, has_reference=False)
        assert found.skill == "Writing Task 2"
        assert str(found.criteria[0].name) == "Task Response"
        assert _keys(found.judged()) == ["task", "cc", "lr", "gra"]

    def test_task_1_beside_a_model_answer_is_judged_and_says_the_figure_was_not_seen(
        self,
    ):
        found = CriteriaSet.writing(1, has_reference=True)
        assert str(found.criteria[0].name) == "Task Achievement"
        assert _keys(found.judged()) == ["task", "cc", "lr", "gra"]
        assert "figure" in str(found.criteria[0].note)

    def test_task_1_without_a_model_answer_leaves_its_content_unjudged(self):
        found = CriteriaSet.writing(1, has_reference=False)
        assert _keys(found.judged()) == ["cc", "lr", "gra"]
        assert len(found.criteria) == 4
        assert found.criteria[0].unjudged and found.criteria[0].note is None


class TestSpeaking:
    def test_pronunciation_is_listed_but_not_judged(self):
        found = CriteriaSet.speaking()
        assert _keys(found.criteria) == ["fc", "lr", "gra", "pron"]
        assert _keys(found.judged()) == ["fc", "lr", "gra"]
        assert "sound" in str(found.criteria[-1].unjudged)
