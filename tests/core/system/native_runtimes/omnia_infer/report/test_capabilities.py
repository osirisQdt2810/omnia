"""What an omnia-infer 0.8 endpoint can run (``ServerCapabilities``): its modes, its SUPPORTED
models per kind and mode, each installed ("Installed · 1.1 GB") or what installing it downloads
("Download · 1.1 GB"), loaded or not, and whether the key may install and remove. A runtime is
its engine's: every size of a family on a prepared engine is offered. Since omnia-infer 1.1
(ADR-100), a model available in a mode whose runtime is not prepared is offered to a managing
key as ``preparable``, and a text model says its speed there.
"""

from __future__ import annotations

import dataclasses
import json
import types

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

    def test_a_runtime_not_prepared_is_offered_only_to_a_key_that_may_prepare_it(self):
        models = [_whisper("tiny", 75, env="not_prepared")]

        managing = ServerCapabilities.read(samples.machine(), samples.listing(models))
        use_only = ServerCapabilities.read(
            samples.machine(), samples.listing(models, can_manage=False)
        )

        (entry,) = managing.offered("cpu", "stt")
        assert entry.preparable and not entry.installed
        assert use_only.offered("cpu", "stt") == ()


class TestPayload:
    def test_the_card_reads_models_per_kind_and_mode(self):
        payload = _caps().payload()

        assert payload["kinds"] == ["text", "stt"]
        entry = payload["models"]["text"]["gpu"][1]
        assert entry == {
            "mark": "Download · 1.1 GB",
            "title": "Runtime already installed · weights 1.1 GB",
            "sounds": False,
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
            "tokens_per_second": 0.0,
            "speed_measured": False,
            "speed": "",
            "preparable": False,
            "runtime_mib": 0,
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


def _with_speed(listing, model_id: str, mode: str, **speed):
    """``listing`` with one mode carrying omnia-infer 1.1's ``speed`` (shaped as the client's
    ``SpeedInfo``; only ``runtime`` imports the client's package)."""
    models = []
    for model in listing.models:
        modes = dict(model.modes)
        if model.id == model_id:
            modes[mode] = dataclasses.replace(
                modes[mode], speed=types.SimpleNamespace(**speed)
            )
        models.append(dataclasses.replace(model, modes=modes))
    return dataclasses.replace(listing, models=tuple(models))


class TestPreparable:
    """ADR-100: a key the server lets manage models may prepare a runtime from the card."""

    _NOT_PREPARED = [
        samples.model(
            "qwen3-1.7b",
            "text",
            "Qwen3 1.7B Instruct",
            1100,
            {
                "cpu": samples.mode(env_mib=150, weights_mib=1100),
                "gpu": samples.mode(
                    "blocked", env_mib=870, weights_mib=1100, reason_code="not_viable"
                ),
            },
        )
    ]

    def test_an_available_mode_with_no_runtime_says_both_sizes(self):
        caps = _caps(models=self._NOT_PREPARED)

        (entry,) = caps.offered("cpu", "text")
        assert entry.preparable and entry.runtime_mib == 150
        assert str(entry.mark()) == "Download · 1.2 GB"
        payload = caps.payload()["models"]["text"]["cpu"][0]
        assert payload["preparable"] is True and payload["runtime_mib"] == 150
        assert payload["mark"] == "Download · 1.2 GB"
        assert payload["title"] == "Runtime 150 MB + weights 1.1 GB"

    def test_a_blocked_mode_is_never_preparable(self):
        assert _caps(models=self._NOT_PREPARED).offered("gpu", "text") == ()

    def test_a_use_only_key_is_offered_nothing_to_prepare(self):
        assert _caps(models=self._NOT_PREPARED, can_manage=False).models == {}

    def test_weights_already_there_are_not_installed_before_their_runtime(self):
        models = [
            samples.model(
                "qwen3-1.7b",
                "text",
                "Qwen3 1.7B Instruct",
                1100,
                {"cpu": samples.mode(weights="present", weights_mib=1100)},
            )
        ]

        caps = _caps(models=models)

        assert not caps.offered("cpu", "text")[0].installed
        assert caps.installed_modes("qwen3-1.7b") == ()

    def test_the_mark_is_in_vietnamese_too(self):
        set_language("vi")

        entry = _caps(models=self._NOT_PREPARED).payload()["models"]["text"]["cpu"][0]

        assert entry["mark"] == "Tải về · 1.2 GB"


class TestSpeed:
    """omnia-infer 1.1's ``speed``: estimated, then measured; none from an older server."""

    def _listing(self, **speed):
        return _with_speed(samples.listing(_PREPARED), "qwen3-1.7b", "gpu", **speed)

    def test_an_estimate_is_said_with_about(self):
        listing = self._listing(
            tokens_per_second=31.7, prompt_tokens_per_second=0.0, source="estimated"
        )

        payload = ServerCapabilities.read(samples.machine(), listing).payload()
        entry = payload["models"]["text"]["gpu"][1]

        assert entry["speed"] == "about 32 tokens/s here"
        assert entry["tokens_per_second"] == 31.7 and entry["speed_measured"] is False

    def test_a_measurement_is_said_as_one(self):
        listing = self._listing(
            tokens_per_second=4.46, prompt_tokens_per_second=0.0, source="measured"
        )

        entry = ServerCapabilities.read(samples.machine(), listing).payload()
        entry = entry["models"]["text"]["gpu"][1]

        assert entry["speed"] == "measured 4.5 tokens/s here"
        assert entry["speed_measured"] is True

    def test_vietnamese_too(self):
        listing = self._listing(
            tokens_per_second=12.0, prompt_tokens_per_second=0.0, source="estimated"
        )
        set_language("vi")

        entry = ServerCapabilities.read(samples.machine(), listing).payload()

        assert entry["models"]["text"]["gpu"][1]["speed"] == (
            "khoảng 12 token/giây trên máy này"
        )

    def test_an_older_server_says_no_speed(self):
        entry = _caps().payload()["models"]["text"]["gpu"][1]

        assert entry["speed"] == "" and entry["tokens_per_second"] == 0.0

    def test_no_engine_name_reaches_the_card(self):
        listing = self._listing(
            tokens_per_second=31.7, prompt_tokens_per_second=0.0, source="measured"
        )

        text = json.dumps(
            ServerCapabilities.read(samples.machine(), listing).payload()
        ).lower()

        for engine in ("llamacpp", "llama.cpp", "vllm", "mlx", "faster_whisper"):
            assert engine not in text


class TestDownloadAndSounds:
    """One Download per model and mode; a sounds model is listed to be downloaded."""

    def _model(self, model_id="wav2vec2-phonemes-large", **state):
        return samples.model(
            model_id,
            "stt",
            "wav2vec2 sound recogniser",
            1400,
            {"cpu": samples.mode(env_mib=200, weights_mib=1200, **state)},
            family="Sound recogniser",
            capabilities=["phonemes"],
        )

    def test_a_sounds_model_is_listed_and_marked(self):
        payload = _caps(models=[self._model()]).payload()

        (entry,) = payload["models"]["stt"]["cpu"]
        assert entry["sounds"] is True and entry["family"] == "Sound recogniser"
        assert entry["mark"] == "Download · 1.4 GB"

    def test_the_breakdown_names_the_runtime_only_when_asked(self):
        listing = samples.listing([self._model(backend={"engine": "wav2vec2_onnx"})])

        keys = ServerCapabilities.read(samples.machine(), listing, engines=True)
        picker = ServerCapabilities.read(samples.machine(), listing)

        (entry,) = keys.payload()["models"]["stt"]["cpu"]
        assert entry["title"] == "Runtime wav2vec2_onnx 200 MB + weights 1.2 GB"
        assert "wav2vec2_onnx" not in json.dumps(picker.payload())

    def test_a_runtime_being_prepared_reads_downloading(self):
        caps = _caps(models=[self._model(env="preparing")])

        (entry,) = caps.offered("cpu", "stt")
        assert entry.downloading and not entry.installed
        assert str(entry.mark()) == "Downloading"

    def test_a_failed_runtime_is_downloaded_again(self):
        (entry,) = _caps(models=[self._model(env="failed")]).offered("cpu", "stt")

        assert entry.preparable and str(entry.mark()) == "Download · 1.4 GB"


def test_a_model_that_scores_transcripts_says_so():
    from omnia.core.system.native_runtimes.omnia_infer.report.capabilities import (
        CatalogModel,
    )

    whisper = CatalogModel(
        "whisper-base", kind="stt", capabilities=("prompt", "word_timestamps", "score")
    )
    parakeet = CatalogModel(
        "parakeet-tdt-0.6b-v2", kind="stt", capabilities=("word_timestamps",)
    )
    assert (whisper.scores, parakeet.scores) == (True, False)


def test_a_model_that_transcribes_live_says_so():
    from omnia.core.system.native_runtimes.omnia_infer.report.capabilities import (
        CatalogModel,
    )

    live = CatalogModel(
        "parakeet-tdt-0.6b-v2", kind="stt", capabilities=("word_timestamps", "stream")
    )
    whole = CatalogModel("whisper-base", kind="stt", capabilities=("prompt",))
    assert (live.streams, whole.streams) == (True, False)
