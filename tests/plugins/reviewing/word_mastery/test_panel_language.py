"""Memory Stages speaks Omnia's interface language: the panel and the quiz's status."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    LABELS,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm
from omnia.plugins.reviewing.word_mastery.stages.grading import (
    ScoreGrader,
    TemplateScore,
)


class TestTheAnswerPanel:
    @staticmethod
    def _labels() -> dict[str, str]:
        question = OverlayQuestion(AnswerForm.CUE, 7, AnswerText("give up"), cue="g___")
        return question.payload()["labels"]

    def test_the_panel_reads_english_by_default(self):
        assert self._labels() == {key: str(text) for key, text in LABELS.items()}

    def test_the_panel_reads_vietnamese_once_omnia_does(self):
        i18n.set_language("vi")
        labels = self._labels()
        assert labels["show_answer"] == "Xem đáp án"
        assert labels["hint"] == "Gợi ý"
        assert labels == {key: text.vi for key, text in LABELS.items()}


class TestTheQuizStatus:
    def test_a_measured_quiz_is_described_in_vietnamese(self):
        i18n.set_language("vi")
        status = ScoreGrader(slow_ms=12000).status(
            "word_mastery",
            "Memory Stages",
            TemplateScore(4, 4, 15000),
            reports_scores=True,
        )
        assert status is not None
        assert status.state == "đã đo: Hard"
        assert "chậm hơn 12 giây" in status.reason
