"""What the card's page is handed (:class:`StepPage`)."""

from __future__ import annotations

import json

from omnia.core.language import i18n
from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.page import (
    EVENT,
    StepPage,
)


class TestStepPage:
    def test_the_payload_waits_for_the_card_then_is_set_and_posted(self):
        js = StepPage.deliver_js({"card_id": 7, "parts": []})

        assert js.index("_queueAction") < js.index("window.omniaStep = ")
        assert '{"card_id": 7, "parts": []}' in js
        assert f"new CustomEvent({json.dumps(EVENT)}" in js

    def test_words_in_omnias_language_with_the_trigger_word_filled(self, monkeypatch):
        monkeypatch.setattr(i18n.text, "_language", "vi")

        words = StepPage.labels(word="tiếp")

        assert words["say_voice"] == "Nói phần {n}, rồi nói “tiếp”, hoặc nhấn →."
        assert words["next"] == "Phần sau ›"
