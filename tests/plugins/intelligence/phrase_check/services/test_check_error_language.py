"""Phrase Check's errors log English and read in Omnia's language where they are shown."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.language.i18n import Text, message_of
from omnia.plugins.intelligence.phrase_check.services.phrase_checker import (
    PhraseCheckError,
    _provider_failure,
)


class TestErrorsCarryTheirVietnamese:
    def test_an_error_logs_english_and_shows_vietnamese(self):
        i18n.set_language("vi")
        exc = PhraseCheckError(
            Text("Phrase Check is not running.", "Phrase Check chưa chạy.")
        )
        assert str(exc) == "Phrase Check is not running."
        assert message_of(exc) == "Phrase Check chưa chạy."

    def test_a_provider_failure_is_one_sentence_in_one_language(self):
        i18n.set_language("vi")
        detail = Text("HTTP 401: invalid api key", "HTTP 401: API key không hợp lệ")
        failure = _provider_failure(RuntimeError(detail))
        assert message_of(PhraseCheckError(failure)) == (
            "Không kiểm tra được cụm từ đó — HTTP 401: API key không hợp lệ"
        )
        # The clipper's loopback reply reads the English half, which stays all English.
        assert str(failure) == "Could not check that phrase — HTTP 401: invalid api key"

    def test_a_plain_detail_is_kept_as_it_is(self):
        failure = _provider_failure(RuntimeError("HTTP 429: quota"))
        assert failure == "Could not check that phrase — HTTP 429: quota"

    def test_no_detail_points_at_the_ai_settings(self):
        failure = _provider_failure(RuntimeError(""))
        assert failure.endswith("Tools → Omnia → AI → Settings.")
        i18n.set_language("vi")
        assert message_of(PhraseCheckError(failure)).endswith(
            "Tools → Omnia → AI → Cài đặt."
        )
