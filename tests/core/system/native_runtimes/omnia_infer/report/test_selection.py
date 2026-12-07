"""What an omnia-infer 0.6 serves now, each model with its mode (``ServedSelection``, ADR-067)."""

from __future__ import annotations

from omnia.core.system.native_runtimes.omnia_infer.report import (
    ServedModel,
    ServedSelection,
)
from tests.core.system.native_runtimes.omnia_infer.report import samples


class TestReading:
    def test_each_kind_has_its_models_and_their_modes(self):
        selection = ServedSelection.read(
            samples.selection(
                {
                    "text": {"model": "q", "mode": "gpu"},
                    "stt": [{"model": "whisper-small.en", "mode": "cpu"}],
                    "tts": [
                        {"model": "kokoro-82m", "mode": "cpu"},
                        {"model": "piper-vi", "mode": "cpu"},
                    ],
                    "embeddings": {"model": "all-minilm-l6-v2", "mode": "cpu"},
                }
            )
        )

        assert selection.first("text") == ServedModel("q", "gpu")
        assert selection.mode_of("stt", "whisper-small.en") == "cpu"
        assert [m.model for m in selection.served("tts")] == ["kokoro-82m", "piper-vi"]
        assert selection.is_served("embeddings", "all-minilm-l6-v2")
        assert selection.first("image") is None

    def test_nothing_served_reads_empty(self):
        assert ServedSelection.read(None).models == {}
        assert ServedSelection.read(samples.selection({})).models == {}

    def test_uses_finds_a_model_served_as_any_kind(self):
        selection = ServedSelection.read(samples.selection())

        assert selection.uses("qwen3-4b")
        assert not selection.uses("qwen3-1.7b")

    def test_the_gpu_is_in_use_only_while_a_model_runs_there(self):
        on_gpu = ServedSelection.read(samples.selection())
        on_cpu = ServedSelection.read(
            samples.selection({"stt": [{"model": "w", "mode": "cpu"}]})
        )

        assert on_gpu.gpu_in_use
        assert not on_cpu.gpu_in_use


class TestPayload:
    def test_every_kind_is_listed_with_its_models(self):
        payload = ServedSelection.read(samples.selection()).payload()

        assert payload["models"]["text"] == [{"model": "qwen3-4b", "mode": "gpu"}]
        assert payload["models"]["stt"] == []
        assert set(payload["models"]) == {"text", "image", "stt", "tts", "embeddings"}
