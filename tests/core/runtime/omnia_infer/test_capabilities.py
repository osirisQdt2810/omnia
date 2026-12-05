"""Reading omnia-infer's capability report (``capabilities --json`` and ``GET /capabilities``)."""

from __future__ import annotations

import pytest

from omnia.core import i18n
from omnia.core.i18n import tr
from omnia.core.runtime.omnia_infer.capabilities import ServerCapabilities

_REPORT = {
    "version": "0.3.0",
    "managed": True,
    "os": "windows",
    "arch": "x86_64",
    "current_mode": "cpu",
    "modes": {
        "cpu": {
            "supported": True,
            "backend": "cpu",
            "engine_ready": True,
            "reason_code": "",
            "reason": "",
        },
        "gpu": {
            "supported": False,
            "backend": "",
            "engine_ready": False,
            "reason_code": "driver_too_old",
            "reason": "NVIDIA driver supports CUDA 11.8; 12.4 or newer is needed",
        },
    },
    "recommended_models": {
        "cpu": [
            {"id": "qwen3-1.7b-q4_k_m", "size_mb": 1100, "recommended": True},
            {"id": "qwen3-4b-instruct-2507-q4_k_m", "size_mb": 2500},
        ],
        "gpu": [],
    },
    "models_present": ["qwen3-1.7b-q4_k_m"],
}


@pytest.fixture
def vietnamese():
    previous = i18n.language()
    i18n.set_language("vi")
    yield
    i18n.set_language(previous)


class TestParsing:
    def test_the_modes_and_their_backends_are_read(self):
        caps = ServerCapabilities.parse(_REPORT)

        assert caps.mode("cpu").supported and caps.mode("cpu").backend == "cpu"
        assert not caps.mode("gpu").supported
        assert caps.mode("gpu").reason_code == "driver_too_old"
        assert (caps.version, caps.os, caps.current_mode) == ("0.3.0", "windows", "cpu")

    def test_the_model_list_follows_the_mode(self):
        caps = ServerCapabilities.parse(_REPORT)

        assert [m.id for m in caps.recommended("cpu")] == [
            "qwen3-1.7b-q4_k_m",
            "qwen3-4b-instruct-2507-q4_k_m",
        ]
        assert caps.recommended("gpu") == ()

    def test_the_first_choice_is_the_recommended_model(self):
        caps = ServerCapabilities.parse(_REPORT)

        assert caps.first_choice("cpu") == "qwen3-1.7b-q4_k_m"
        assert caps.first_choice("gpu") == ""

    def test_without_a_recommended_flag_the_first_model_is_chosen(self):
        report = {"recommended_models": {"cpu": [{"id": "a"}, {"id": "b"}]}}

        assert ServerCapabilities.parse(report).first_choice("cpu") == "a"

    @pytest.mark.parametrize(
        "report",
        [{}, {"modes": "x", "recommended_models": [1]}, {"modes": {"cpu": 3}}],
    )
    def test_a_malformed_report_reads_as_nothing_supported(self, report):
        caps = ServerCapabilities.parse(report)

        assert not caps.mode("cpu").supported
        assert caps.recommended("cpu") == ()

    def test_an_unknown_mode_is_unsupported(self):
        assert not ServerCapabilities.parse(_REPORT).mode("tpu").supported


class TestReasons:
    def test_a_known_code_keeps_omnia_infers_detail_in_both_languages(self, vietnamese):
        reason = ServerCapabilities.parse(_REPORT).mode("gpu").reason

        assert "12.4 or newer" in str(reason)
        assert tr(reason).startswith("Driver của GPU đã cũ")
        assert "12.4 or newer" in tr(reason)

    def test_an_unknown_code_shows_omnia_infers_english(self, vietnamese):
        report = {
            "modes": {
                "gpu": {
                    "supported": False,
                    "reason_code": "something_new",
                    "reason": "A reason from the future",
                }
            }
        }

        reason = ServerCapabilities.parse(report).mode("gpu").reason

        assert tr(reason) == "A reason from the future"

    def test_no_gpu_has_a_vietnamese_sentence(self, vietnamese):
        report = {"modes": {"gpu": {"reason_code": "no_gpu", "reason": "no GPU"}}}

        assert tr(ServerCapabilities.parse(report).mode("gpu").reason) == (
            "Không tìm thấy GPU."
        )


class TestPayload:
    def test_the_page_sees_each_mode_and_whether_each_model_is_present(self):
        payload = ServerCapabilities.parse(_REPORT).payload()

        assert payload["modes"]["gpu"]["supported"] is False
        assert payload["modes"]["gpu"]["reason"]
        assert payload["models"]["cpu"][0] == {
            "id": "qwen3-1.7b-q4_k_m",
            "size_mb": 1100,
            "fits": True,
            "recommended": True,
            "present": True,
        }
        assert payload["models"]["cpu"][1]["present"] is False
