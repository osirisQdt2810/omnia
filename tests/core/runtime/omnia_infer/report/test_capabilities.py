"""Reading omnia-infer's capability report (``capabilities --json`` and ``GET /capabilities``)."""

from __future__ import annotations

import pytest

from omnia.core import i18n
from omnia.core.i18n import tr
from omnia.core.runtime.omnia_infer.report import ServerCapabilities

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

    def test_a_03_report_has_its_text_models_and_no_control(self):
        caps = ServerCapabilities.parse(_REPORT)

        first = caps.recommended("cpu")[0]
        assert (first.kind, first.present, first.default) == ("text", True, True)
        assert caps.control is None and not caps.can_setup
        assert caps.recommended("cpu", "stt") == ()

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


def _entry(model_id: str, kind: str = "text", **overrides) -> dict:
    entry = {
        "id": model_id,
        "kind": kind,
        "engine": "llamacpp" if kind == "text" else "faster_whisper",
        "size_mb": 1107,
        "needs_mib": 1700,
        "runs_on": "cpu",
        "fits": True,
        "viable": True,
        "recommended": True,
        "default": False,
        "present": False,
        "licence": "Apache-2.0",
        "language": "",
    }
    entry.update(overrides)
    return entry


#: A 0.4 report, as GET /capabilities answers it on an Apple Silicon Mac (Metal GPU).
_REPORT_04 = {
    **_REPORT,
    "version": "0.4.0",
    "os": "darwin",
    "arch": "arm64",
    "modes": {
        "cpu": {"supported": True, "backend": "cpu", "engine_ready": True},
        "gpu": {"supported": True, "backend": "metal", "engine_ready": False},
    },
    "kinds": ["text", "stt"],
    "models": {
        "text": {
            "cpu": [
                _entry("qwen3-1.7b-q4_k_m", default=True, present=True),
                _entry(
                    "gemma-4-26b-a4b-it",
                    viable=False,
                    recommended=False,
                    size_mb=16900,
                    needs_mib=18500,
                ),
            ],
            "gpu": [_entry("qwen3-1.7b-q4_k_m", runs_on="gpu", default=True)],
        },
        "stt": {
            "cpu": [
                _entry("whisper-small.en", "stt", default=True, language="en"),
                _entry(
                    "whisper-large-v3-turbo",
                    "stt",
                    viable=False,
                    recommended=False,
                    language="multilingual",
                ),
            ],
            "gpu": [_entry("whisper-small.en", "stt", runs_on="cpu", fits=None)],
        },
    },
    "engines": {
        "llamacpp": {"installed": True},
        "faster_whisper": {"installed": True, "gpu": "", "gpu_libs_ready": False},
    },
    "selection": {"mode": "cpu", "text": "qwen3-1.7b-q4_k_m", "stt": []},
    "control": {"can_setup": True, "admin": True, "reason_code": "", "reason": ""},
    "mode_error": None,
    "disk": {"free_mib": 12000},
}


class TestTheReportOf04:
    def test_models_per_kind_and_mode(self):
        caps = ServerCapabilities.parse(_REPORT_04)

        assert [m.id for m in caps.recommended("cpu", "stt")] == [
            "whisper-small.en",
            "whisper-large-v3-turbo",
        ]
        turbo = caps.entry("whisper-large-v3-turbo", "cpu", "stt")
        assert turbo is not None and not turbo.viable and not turbo.recommended
        assert caps.entry("whisper-small.en", "gpu", "stt").runs_on == "cpu"
        assert caps.entry("whisper-small.en", "gpu", "stt").fits is None

    def test_selection_control_engines_and_disk(self):
        caps = ServerCapabilities.parse(_REPORT_04)

        assert caps.selection.payload() == {
            "mode": "cpu",
            "text": "qwen3-1.7b-q4_k_m",
            "image": "",
            "stt": [],
            "models": {
                "text": [{"model": "qwen3-1.7b-q4_k_m", "mode": "cpu"}],
                "image": [],
                "stt": [],
            },
            "per_model": False,
        }
        assert not caps.per_model and not caps.gpu_in_use
        assert caps.can_setup
        assert caps.speech_installed
        assert caps.disk_free_mib == 12000
        assert caps.mode_error is None

    @pytest.mark.parametrize("code", ["not_admin", "not_managed"])
    def test_a_refused_control_has_its_reason_in_both_languages(self, code, vietnamese):
        report = {
            **_REPORT_04,
            "control": {"can_setup": False, "reason_code": code, "reason": "x"},
        }

        control = ServerCapabilities.parse(report).control

        assert control is not None and not control.can_setup
        assert control.reason_code == code
        assert tr(control.reason) != str(control.reason)  # a Vietnamese sentence

    def test_not_admin_asks_for_an_admin_key(self):
        report = {
            **_REPORT_04,
            "control": {"can_setup": False, "reason_code": "not_admin", "reason": "x"},
        }

        assert "admin key" in str(ServerCapabilities.parse(report).control.reason)

    def test_a_gpu_that_fell_back_to_the_cpu_says_why(self):
        report = {
            **_REPORT_04,
            "mode_error": {
                "mode": "gpu",
                "reason_code": "probe_failed",
                "reason": "nvidia-smi failed",
            },
        }

        error = ServerCapabilities.parse(report).mode_error

        assert error is not None and "nvidia-smi failed" in str(error)


class TestPayload:
    def test_the_page_sees_each_mode_and_each_model(self):
        payload = ServerCapabilities.parse(_REPORT).payload()

        assert payload["modes"]["gpu"]["supported"] is False
        assert payload["modes"]["gpu"]["reason"]
        assert payload["kinds"] == ["text"]
        assert payload["models"]["text"]["cpu"][0] == {
            "id": "qwen3-1.7b-q4_k_m",
            "size_mb": 1100,
            "needs_mib": 0,
            "fits": True,
            "viable": True,
            "recommended": True,
            "default": True,
            "present": True,
            "runs_on": "",
            "language": "",
        }
        assert payload["models"]["text"]["cpu"][1]["present"] is False
        assert payload["control"] is None

    def test_a_04_report_carries_both_kinds_and_its_control(self):
        payload = ServerCapabilities.parse(_REPORT_04).payload()

        assert payload["kinds"] == ["text", "stt"]
        assert payload["control"] == {
            "can_setup": True,
            "reason_code": "",
            "reason": "",
        }
        assert payload["models"]["stt"]["cpu"][1]["viable"] is False
        assert payload["selection"]["text"] == "qwen3-1.7b-q4_k_m"


class TestOmniaInfer041Reasons:
    @pytest.mark.parametrize("code", ["glibc_too_old", "engine_unusable"])
    def test_an_unsupported_gpu_says_why_in_both_languages(self, code, vietnamese):
        report = {
            "modes": {
                "gpu": {
                    "supported": False,
                    "reason_code": code,
                    "reason": "needs glibc 2.38, this system has 2.35",
                }
            }
        }

        reason = ServerCapabilities.parse(report).mode("gpu").reason

        assert "glibc 2.38" in tr(reason)
        assert tr(reason) != str(reason)

    def test_its_own_llama_cpp_is_read_without_complaint(self):
        report = {
            **_REPORT_04,
            "engines": {
                "llamacpp": {
                    "installed": True,
                    "source": "local",
                    "path": "~/bin/llama-server",
                    "backend": "cuda",
                },
                "faster_whisper": {"installed": True},
            },
        }

        assert ServerCapabilities.parse(report).speech_installed


#: omnia-infer 0.5: each model in its own mode (ADR-067), an image engine listed too.
_REPORT_05 = {
    **_REPORT_04,
    "version": "0.5.0",
    "os": "linux",
    "arch": "x86_64",
    "models": {
        **_REPORT_04["models"],
        "image": {
            "cpu": [],
            "gpu": [_entry("sdxl-turbo", "image", runs_on="gpu", default=True)],
        },
    },
    "selection": {
        "mode": "gpu",
        "text": "qwen3-1.7b-q4_k_m",
        "stt": ["whisper-small.en"],
        "choices": {
            "text": {"model": "qwen3-1.7b-q4_k_m", "mode": "gpu"},
            "stt": [{"model": "whisper-small.en", "mode": "cpu"}],
        },
    },
}


class TestTheReportOf05:
    def test_the_servers_own_word_on_the_gpu_wins(self):
        # 0.5 lists what computes on a GPU: a speech model in GPU mode off CUDA is not there.
        report = {
            **_REPORT_05,
            "selection": {**_REPORT_05["selection"], "on_gpu": []},
        }

        assert not ServerCapabilities.parse(report).gpu_in_use
        assert ServerCapabilities.parse(
            {**report, "selection": {**report["selection"], "on_gpu": ["q"]}}
        ).gpu_in_use

    def test_each_model_runs_in_its_own_mode(self):
        caps = ServerCapabilities.parse(_REPORT_05)

        assert caps.per_model
        assert caps.served_mode("text", "qwen3-1.7b-q4_k_m") == "gpu"
        assert caps.served_mode("stt", "whisper-small.en") == "cpu"
        assert caps.served_mode("stt", "whisper-large-v3-turbo") == ""

    def test_an_image_engine_adds_its_kind(self):
        payload = ServerCapabilities.parse(_REPORT_05).payload()

        assert payload["kinds"] == ["text", "image", "stt"]
        assert [m["id"] for m in payload["models"]["image"]["gpu"]] == ["sdxl-turbo"]
        assert "image" not in ServerCapabilities.parse(_REPORT_04).payload()["kinds"]

    def test_the_gpu_is_in_use_while_a_served_model_runs_there(self):
        caps = ServerCapabilities.parse(_REPORT_05)

        assert caps.gpu_in_use
        assert caps.payload()["gpu_in_use"] is True
        assert caps.payload()["per_model"] is True

    def test_nothing_on_the_gpu_leaves_it_unused(self):
        report = {
            **_REPORT_05,
            "selection": {
                "choices": {
                    "text": {"model": "qwen3-1.7b-q4_k_m", "mode": "cpu"},
                    "stt": [],
                }
            },
        }

        assert not ServerCapabilities.parse(report).gpu_in_use

    def test_speech_in_gpu_mode_on_a_mac_runs_on_the_cpu(self):
        # A speech model's GPU listing says it runs on the CPU (no CUDA): no GPU to free.
        report = {
            **_REPORT_04,
            "selection": {
                "choices": {"stt": [{"model": "whisper-small.en", "mode": "gpu"}]}
            },
        }

        assert not ServerCapabilities.parse(report).gpu_in_use

    @pytest.mark.parametrize(
        ("version", "per_model"),
        [
            ("0.5.0", True),
            ("0.5", True),
            ("0.5.2", True),
            ("1.0", True),
            ("0.4.2", False),
            ("", False),
        ],
    )
    def test_a_05_server_is_per_model_by_its_version(self, version, per_model):
        report = {**_REPORT_04, "version": version}

        assert ServerCapabilities.parse(report).per_model is per_model
