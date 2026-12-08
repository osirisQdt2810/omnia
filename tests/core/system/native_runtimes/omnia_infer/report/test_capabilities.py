"""What an omnia-infer 0.8 endpoint can run (``ServerCapabilities``): its modes, its SUPPORTED
models per kind and mode, each installed ("Installed · 1.1 GB") or what installing it downloads
("Download · 1.1 GB"), loaded or not, and whether the key may install and remove. A runtime is
its engine's: every size of a family on a prepared engine is offered.
"""

from __future__ import annotations

from omnia.core.language.i18n import set_language
from omnia.core.system.native_runtimes.omnia_infer.report import ServerCapabilities
from tests.core.system.native_runtimes.omnia_infer.report import samples

#: ``/admin/models`` as the server answers it, trimmed to what each test reads.
_PREPARED = [
    samples.model(
        "qwen3-4b",
        "text",
        "Qwen3 4B Instruct",
        2500,
        {
            "gpu": samples.mode(
                env="prepared",
                env_mib=45,
                weights="present",
                weights_mib=2500,
                loaded=True,
            )
        },
        installed_mib=2400,
    ),
    samples.model(
        "qwen3-1.7b",
        "text",
        "Qwen3 1.7B Instruct",
        1100,
        {
            "cpu": samples.mode(env="prepared", weights_mib=1100),
            "gpu": samples.mode(env="prepared", weights_mib=1100),
        },
    ),
    samples.model(
        "whisper-small.en",
        "stt",
        "Whisper small.en",
        480,
        {"cpu": samples.mode(env="update_available", weights="downloading")},
    ),
    # A listing never says "supported" for a blocked mode; if it did, the server decides.
    samples.model(
        "gemma-4-26b",
        "text",
        "Gemma",
        16000,
        {"gpu": samples.mode("blocked", env="prepared")},
    ),
]


def _caps(**changes) -> ServerCapabilities:
    return ServerCapabilities.read(
        changes.pop("machine", samples.machine()),
        samples.listing(
            changes.pop("models", _PREPARED),
            can_manage=changes.pop("can_manage", True),
        ),
    )


class TestModes:
    def test_both_modes_supported(self):
        caps = _caps()

        assert caps.mode("cpu").supported and caps.mode("gpu").supported

    def test_a_mode_the_machine_cannot_run_says_why_in_omnias_words(self):
        machine = samples.machine(
            mode_support={
                "cpu": {"supported": True},
                "gpu": {
                    "supported": False,
                    "reason_code": "no_gpu",
                    "reason": "llama.cpp found no GPU",
                },
            }
        )

        gpu = _caps(machine=machine).mode("gpu")

        assert not gpu.supported
        assert str(gpu.reason) == "No GPU was found."

    def test_an_unread_machine_offers_the_cpu_only(self):
        caps = _caps(machine=None)

        assert caps.mode("cpu").supported and not caps.mode("gpu").supported


class TestOffered:
    def test_only_supported_modes_are_offered(self):
        caps = _caps()

        assert [m.id for m in caps.offered("gpu", "text")] == ["qwen3-4b", "qwen3-1.7b"]
        assert [m.id for m in caps.offered("cpu", "text")] == ["qwen3-1.7b"]
        assert caps.entry("gemma-4-26b", "gpu", "text") is None

    def test_installed_when_the_weights_are_there_else_what_installing_downloads(self):
        caps = _caps()

        installed = caps.entry("qwen3-4b", "gpu", "text")
        assert installed.installed and installed.loaded
        missing = caps.entry("qwen3-1.7b", "gpu", "text")
        assert not missing.installed and missing.weights_mib == 1100

    def test_a_runtime_update_still_offers_the_model(self):
        stt = _caps().entry("whisper-small.en", "cpu", "stt")

        assert stt is not None and stt.downloading

    def test_only_kinds_with_a_model_are_listed(self):
        assert set(_caps().models) == {"text", "stt"}

    def test_a_use_only_key_keeps_only_what_is_installed(self):
        caps = _caps(can_manage=False)

        assert not caps.can_setup
        assert [m.id for m in caps.offered("gpu", "text")] == ["qwen3-4b"]
        assert caps.offered("cpu", "text") == ()
        assert set(caps.models) == {"text"}

    def test_the_modes_a_model_is_installed_in(self):
        caps = _caps()

        assert caps.installed_modes("qwen3-4b") == ("gpu",)
        assert caps.installed_modes("qwen3-1.7b") == ()


def _whisper(
    size: str, mib: int, weights: str = "absent", env: str = "prepared"
) -> dict:
    """One Whisper size on faster_whisper's CPU runtime (the same for every size)."""
    return samples.model(
        f"whisper-{size}",
        "stt",
        f"Whisper {size}",
        mib,
        {"cpu": samples.mode(env=env, env_mib=150, weights=weights, weights_mib=mib)},
        family="Whisper",
        size_label=size,
    )


class TestAFamilyOnAPreparedRuntime:
    """Prepared once (Whisper base, say), the engine's CPU runtime runs every size: each is
    offered, installed when its weights are here, else what installing it downloads."""

    def _caps(self) -> ServerCapabilities:
        listing = samples.listing(
            [
                _whisper("large-v3", 3100),
                _whisper("base", 145, weights="present"),
                samples.MODELS[5],  # Piper: another kind, not prepared
                _whisper("small", 480),
                _whisper("tiny", 75),
            ]
        )
        return ServerCapabilities.read(samples.machine(), listing)

    def test_every_size_is_listed_together_smallest_first(self):
        offered = self._caps().offered("cpu", "stt")

        assert [m.id for m in offered] == [
            "whisper-tiny",
            "whisper-base",
            "whisper-small",
            "whisper-large-v3",
        ]
        assert {m.family for m in offered} == {"Whisper"}

    def test_base_is_installed_and_the_others_say_what_they_download(self):
        marks = {
            m["id"]: m["mark"] for m in self._caps().payload()["models"]["stt"]["cpu"]
        }

        assert marks == {
            "whisper-tiny": "Download · 75 MB",
            "whisper-base": "Installed · 145 MB",
            "whisper-small": "Download · 480 MB",
            "whisper-large-v3": "Download · 3.1 GB",
        }

    def test_a_runtime_not_prepared_offers_none_of_them(self):
        listing = samples.listing([_whisper("tiny", 75, env="not_prepared")])

        caps = ServerCapabilities.read(samples.machine(), listing)

        assert caps.offered("cpu", "stt") == ()


class TestPayload:
    def test_the_card_reads_models_per_kind_and_mode(self):
        payload = _caps().payload()

        assert payload["kinds"] == ["text", "stt"]
        entry = payload["models"]["text"]["gpu"][1]
        assert entry == {
            "mark": "Download · 1.1 GB",
            "id": "qwen3-1.7b",
            "name": "Qwen3 1.7B Instruct",
            "size_mb": 1100,
            "size": "1.1 GB",
            "installed": False,
            "downloading": False,
            "loaded": False,
            "viable": True,
            "recommended": False,
            "default": False,
            "language": "",
            "family": "",
        }
        assert payload["control"] == {"can_setup": True}

    def test_an_installed_model_says_what_its_folder_holds(self):
        entry = _caps().payload()["models"]["text"]["gpu"][0]

        assert entry["mark"] == "Installed · 2.4 GB" and entry["size"] == "2.4 GB"

    def test_what_is_loaded_and_what_holds_the_gpu(self):
        payload = _caps().payload()

        assert payload["loaded"] == [{"model": "qwen3-4b", "mode": "gpu"}]
        assert payload["gpu_in_use"] is True
        assert payload["gpu_loaded"] == ["qwen3-4b"]

    def test_a_use_only_key_says_so(self):
        assert _caps(can_manage=False).payload()["control"] == {"can_setup": False}

    def test_a_reason_is_in_vietnamese_too(self):
        machine = samples.machine(
            mode_support={
                "cpu": {"supported": True},
                "gpu": {"supported": False, "reason_code": "driver_missing"},
            }
        )
        set_language("vi")

        reason = _caps(machine=machine).payload()["modes"]["gpu"]["reason"]

        assert reason.startswith("Chưa cài driver")

    def test_a_mark_is_in_vietnamese_too(self):
        set_language("vi")

        marks = [m["mark"] for m in _caps().payload()["models"]["text"]["gpu"]]

        assert marks == ["Đã cài · 2.4 GB", "Tải về · 1.1 GB"]
