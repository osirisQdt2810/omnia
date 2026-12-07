"""Omnia's words for every omnia-infer code (``reason_text``, ``refusal_text``)."""

from __future__ import annotations

import pytest

from omnia.core.runtime.omnia_infer.report import reason_text, refusal_text
from omnia.core.runtime.omnia_infer.report.reasons import _REASONS, _REFUSALS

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

    def test_only_a_full_disk_keeps_the_servers_sentence(self):
        assert "need 2 GB" in str(refusal_text("disk_full", "need 2 GB"))
        assert "llama" not in str(refusal_text("fetch_failed", "llama-server 502"))

    def test_an_unknown_code_points_at_the_log(self):
        assert "log" in str(refusal_text("engine_error", "vllm died"))


@pytest.mark.parametrize("words", [*_REASONS.values(), *_REFUSALS.values()])
def test_no_word_names_an_engine(words):
    for half in (str(words), words.vi):
        assert not any(engine in half.lower() for engine in _ENGINES)
