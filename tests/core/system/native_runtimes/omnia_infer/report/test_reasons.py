"""Omnia's words for every omnia-infer code (``reason_text``, ``refusal_text``)."""

from __future__ import annotations

import pytest

from omnia.core.system.native_runtimes.omnia_infer.report import (
    reason_text,
    refusal_text,
)
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import (
    _REASONS,
    _REFUSALS,
)

#: Engine names the learner never sees (D6).
_ENGINES = ("llama", "vllm", "mlx", "whisper", "piper", "kokoro", "diffusers", "onnx")


class TestReasons:
    def test_a_known_code_has_its_own_words(self):
        assert str(reason_text("no_gpu")) == "No GPU was found."

    def test_memory_says_how_much_it_needs(self):
        assert "19000 MB" in str(reason_text("insufficient_memory", needs_mib=19000))

    def test_an_unknown_code_is_not_available(self):
        assert (
            str(reason_text("from_a_newer_server")) == "Not available on this computer."
        )


class TestRefusals:
    def test_a_known_code_has_its_own_words(self):
        assert str(refusal_text("busy")).startswith("The server is already busy")

    def test_a_full_disk_is_said_in_omnias_words(self):
        assert str(refusal_text("disk_full")).startswith("Not enough free disk space")

    def test_a_tenant_over_its_limit_is_told_to_wait(self):
        words = refusal_text("rate_limited")

        assert "try again" in str(words) and "thử lại" in words.vi

    def test_an_unknown_code_points_at_the_log(self):
        assert "log" in str(refusal_text("from_a_newer_server"))

    def test_every_code_the_server_answers_has_its_own_words(self):
        from omnia.core.intelligence.providers.infer.contract import ErrorCode

        fallback = refusal_text("from_a_newer_server")
        codes = [v for k, v in vars(ErrorCode).items() if k.isupper()]
        missing = [code for code in codes if refusal_text(code) == fallback]

        assert codes

        assert missing == []

    def test_an_engine_error_says_what_to_do_next(self):
        words = refusal_text("engine_error")

        assert "Try again" in str(words) and "log" in str(words)
        assert "thử lại" in words.vi


@pytest.mark.parametrize("words", [*_REASONS.values(), *_REFUSALS.values()])
def test_no_word_names_an_engine(words):
    for half in (str(words), words.vi):
        assert not any(engine in half.lower() for engine in _ENGINES)


class TestTheWeightsMark:
    """One wording for the card and every picker: Installed, never "served"."""

    @pytest.mark.parametrize(
        ("state", "en", "vi"),
        [
            ("present", "Installed · 1.1 GB", "Đã cài · 1.1 GB"),
            ("downloading", "Downloading", "Đang tải"),
            ("absent", "Download · 1.1 GB", "Tải về · 1.1 GB"),
        ],
    )
    def test_each_state(self, state, en, vi):
        from omnia.core.system.native_runtimes.omnia_infer.report import weights_text

        mark = weights_text(state, 1100)

        assert (str(mark), mark.vi) == (en, vi)


class TestNotInstalled:
    def test_the_refusal_and_a_models_own_words(self):
        from omnia.core.system.native_runtimes.omnia_infer.report import (
            not_installed_text,
            refusal_text,
        )

        assert str(refusal_text("model_not_installed")).startswith(
            "This endpoint has not installed this model"
        )
        words = not_installed_text("kokoro-82m")
        assert str(words) == (
            "This endpoint has not installed kokoro-82m: install it in AI settings → "
            "🔑 Keys."
        )
        assert words.vi.startswith("Endpoint này chưa cài kokoro-82m")
