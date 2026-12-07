"""Memory Stages speaks Omnia's interface language: the dialog's roles, the panel, the quiz."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.gui.word_mastery.help import HelpBook
from omnia.plugins.reviewing.word_mastery.config import TemplateRole
from omnia.plugins.reviewing.word_mastery.domain.formats import RecallFormat
from omnia.plugins.reviewing.word_mastery.domain.grading import (
    ScoreGrader,
    TemplateScore,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.builder import (
    LABELS,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.quiz import AnswerText


class TestTheRoleDropdown:
    def test_every_role_has_a_label_in_every_language(self):
        book = HelpBook.shipped()
        for code in i18n.LANGUAGE_CODES:
            ui = book.text(code).ui
            for role in TemplateRole:
                assert ui[f"role_{role.key}"].strip(), (code, role)

    def test_the_vietnamese_labels_keep_the_role_terms(self):
        ui = HelpBook.shipped().text("vi").ui
        assert ui["role_core"] == "Core"
        assert ui["role_truth"].startswith("Truth")
        assert ui["role_relation"] == "Relation"
        assert ui["role_unused"] == "Không dùng"


class TestTheAnswerPanel:
    @staticmethod
    def _labels() -> dict[str, str]:
        question = OverlayQuestion(
            RecallFormat.CUED, 7, AnswerText("give up"), cue="g___"
        )
        return question.payload()["labels"]

    def test_the_panel_reads_english_by_default(self):
        assert self._labels() == {key: str(text) for key, text in LABELS.items()}

    def test_the_panel_reads_vietnamese_once_omnia_does(self):
        i18n.set_language("vi")
        labels = self._labels()
        assert labels["check"] == "Kiểm tra"
        assert labels["show_answer"] == "Xem đáp án"
        assert all(isinstance(value, str) and value for value in labels.values())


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
