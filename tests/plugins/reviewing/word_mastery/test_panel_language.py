"""Memory Stages speaks Omnia's interface language: the answer panel."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    LABELS,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm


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
