"""Voice Answer's panel, button and messages speak the interface language."""

from __future__ import annotations

import json

from omnia.core.language import i18n
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.domain.check.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.domain.check.coverage import (
    CoverageReport,
    PhraseResult,
)
from omnia.plugins.reviewing.voice_answer.domain.grading import CoverageGrader
from omnia.plugins.reviewing.voice_answer.services.check_tiers import (
    MEANING_ENGLISH_ONLY,
)
from omnia.plugins.reviewing.voice_answer.services.controller import VoiceController
from omnia.plugins.reviewing.voice_answer.services.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.ui.view import VoiceView
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    FakeBridge,
    FakeCard,
    FakeRecorder,
    FakeSTT,
)


def _controller(bridge: FakeBridge) -> VoiceController:
    settings = VoiceAnswerSettings()
    return VoiceController(
        settings,
        bridge=bridge,
        recorder=FakeRecorder(),
        transcriber=lambda: FakeSTT(),
        checker=AnswerChecker(settings, embedder=lambda: None, llm=lambda: None),
    )


class TestInVietnamese:
    def setup_method(self):
        i18n.set_language("vi")

    def test_the_panel_gets_its_headings_resolved(self):
        js = VoiceView.render_js({"transcript": "x"})
        assert json.dumps("Bạn đã nói:") in js
        assert json.dumps("Nhận xét của AI:") in js

    def test_a_note_is_resolved_in_the_payload(self):
        result = VoiceResult(1, "x", notes=[MEANING_ENGLISH_ONLY])
        assert result.payload()["notes"] == [MEANING_ENGLISH_ONLY.vi]

    def test_the_button_says_it_is_recording(self):
        bridge = FakeBridge(card=FakeCard())
        _controller(bridge).toggle()
        assert any(json.dumps("Đang ghi âm…") in js for js in bridge.evals)
        assert any(json.dumps("Nhấn Ctrl+Shift+R để dừng") in js for js in bridge.evals)

    def test_the_grade_reason(self):
        report = CoverageReport(
            phrases=(
                PhraseResult("pay off", True, 1.0),
                PhraseResult("in the long run", False, 0.0),
            )
        )
        status = CoverageGrader().status("voice_answer", "Voice Answer", report)
        assert status.label == "Nói"
        assert status.reason == "1/2 cụm từ khóa (50%); điểm này thay cho nút bạn nhấn."
