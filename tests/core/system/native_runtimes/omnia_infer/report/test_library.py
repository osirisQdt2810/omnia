"""The Native runtimes model list (``ModelLibraryView``): every page state in English and
Vietnamese, the groups, the filters, and no engine name anywhere in its payload (D6)."""

from __future__ import annotations

import json

import pytest

from omnia.core.language.i18n import Text, set_language
from omnia.core.system.native_runtimes.omnia_infer.report import (
    PAGES,
    LibraryFilter,
    ModelLibraryView,
)
from tests.core.system.native_runtimes.omnia_infer.report import samples

#: Engine and backend names the learner never sees, in the UI or its payload (D6).
_ENGINES = (
    "llama.cpp",
    "llamacpp",
    "llama-server",
    "vllm",
    "mlx",
    "faster-whisper",
    "faster_whisper",
    "diffusers",
    "onnxruntime",
    "sentence_onnx",
    "viet_tts",
    "ctranslate",
)


def _running(**kwargs) -> ModelLibraryView:
    return ModelLibraryView(
        "running",
        machine=samples.machine(),
        listing=samples.listing(),
        jobs=samples.jobs(),
        selection=samples.selection(),
        **kwargs,
    )


def _strings(value) -> list[str]:
    """Every string in a payload: its keys and its values."""
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in (k, *_strings(v))]
    if isinstance(value, list):
        return [s for item in value for s in _strings(item)]
    return [value] if isinstance(value, str) else []


class TestPageStates:
    @pytest.mark.parametrize(
        ("page", "en", "vi"),
        [
            (
                "not_installed",
                "Run AI models on this computer",
                "Chạy model AI ngay trên máy tính này",
            ),
            (
                "installing",
                "The models this computer can run appear here once omnia-infer is installed.",
                "Các model máy tính này chạy được sẽ hiện ở đây khi cài xong omnia-infer.",
            ),
            ("probing", "Looking at this computer…", "Đang xem máy tính này…"),
            (
                "running",
                "Prepare what you will use; its weights download when you pick it in 🔑 Keys.",
                "Hãy chuẩn bị model bạn sẽ dùng; trọng số của nó được tải khi bạn chọn nó "
                "trong 🔑 Key.",
            ),
            (
                "stopped",
                "Start omnia-infer to prepare or remove models.",
                "Hãy chạy omnia-infer để chuẩn bị hoặc gỡ model.",
            ),
            (
                "probe_failed",
                "omnia-infer could not read this computer.",
                "omnia-infer không đọc được máy tính này.",
            ),
        ],
    )
    def test_each_page_says_where_it_is(self, page, en, vi):
        assert ModelLibraryView(page).payload()["headline"] == en
        set_language("vi")
        assert ModelLibraryView(page).payload()["headline"] == vi

    def test_every_page_is_covered(self):
        assert PAGES == (
            "not_installed",
            "installing",
            "probing",
            "running",
            "stopped",
            "probe_failed",
        )

    def test_not_installed_is_an_install_card_that_says_how(self):
        payload = ModelLibraryView("not_installed", platform="macOS arm64").payload()

        install = payload["install"]
        assert len(install["bullets"]) == 3
        assert install["bullets"][0].startswith("Offline")
        assert install["size"].startswith("~200 MB")
        assert "Install omnia-infer" in install["how"]
        assert install["platform"] == "macOS arm64"
        assert "groups" not in payload

    def test_the_install_card_in_vietnamese(self):
        set_language("vi")

        install = ModelLibraryView("not_installed").payload()["install"]

        assert install["bullets"][1].startswith("Riêng tư")
        assert install["how"].startswith("Bấm Cài omnia-infer")

    def test_running_lists_the_machine_disk_and_groups(self):
        payload = _running().payload()

        assert payload["machine"] == (
            "This computer: macos arm64 · 10 cores · 16.0 GB RAM · GPU: Apple M4"
        )
        assert payload["disk"] == (
            "Runtimes 1.4 GB · model weights 3.1 GB · 112.0 GB free"
        )
        assert [g["title"] for g in payload["groups"]] == [
            "Text",
            "Image",
            "Speech recognition",
            "Voices",
            "Sentence vectors",
        ]

    def test_the_groups_in_vietnamese(self):
        set_language("vi")

        titles = [g["title"] for g in _running().payload()["groups"]]

        assert titles == [
            "Văn bản",
            "Hình ảnh",
            "Nhận dạng giọng nói",
            "Giọng đọc",
            "Vector câu",
        ]

    def test_a_model_with_no_build_here_is_hidden(self):
        ids = [r["id"] for g in _running().payload()["groups"] for r in g["rows"]]

        assert "vision-only-cuda" not in ids
        assert "gemma-4-26b" in ids  # blocked everywhere: listed, greyed

    def test_a_running_job_makes_the_page_ask_again(self):
        assert _running().payload()["busy"] is True
        settled = ModelLibraryView(
            "running", listing=samples.listing(), jobs=samples.jobs([])
        )
        assert settled.payload()["busy"] is False

    def test_a_pick_downloading_weights_shows_its_percent_on_the_row(self):
        listing = samples.listing(
            [
                samples.model(
                    "q",
                    "text",
                    "Q",
                    1000,
                    {
                        "cpu": samples.mode(
                            env="prepared", weights="downloading", weights_mib=1000
                        )
                    },
                )
            ]
        )
        jobs = samples.jobs(
            [
                {
                    "id": "p",
                    "kind": "selection",
                    "target": "",
                    "state": "running",
                    "percent": 37,
                }
            ]
        )

        row = ModelLibraryView("running", listing=listing, jobs=jobs).payload()[
            "groups"
        ][0]["rows"][0]

        assert row["weights_line"] == "Downloading weights 37% (picked in 🔑 Keys)"

    def test_probe_failed_says_why_and_shows_cpu_chips_only(self):
        view = ModelLibraryView(
            "probe_failed",
            listing=samples.listing(),
            reason=Text("GPU probe crashed", "GPU probe crashed"),  # i18n: keep
        )

        payload = view.payload()

        assert payload["reason"] == "GPU probe crashed"
        assert payload["gpu_note"] == "The GPU could not be read."
        chips = {
            c["mode"] for g in payload["groups"] for r in g["rows"] for c in r["chips"]
        }
        assert chips == {"cpu"}

    def test_probe_failed_in_vietnamese(self):
        set_language("vi")

        payload = ModelLibraryView("probe_failed", listing=samples.listing()).payload()

        assert payload["gpu_note"] == "Không đọc được GPU."

    def test_stopped_has_no_list_of_its_own(self):
        # The page keeps its last list, greyed: the server cannot be asked.
        payload = ModelLibraryView("stopped").payload()

        assert "groups" not in payload


class TestFilters:
    def test_one_kind(self):
        view = _running(filter=LibraryFilter(kind="stt"))

        groups = view.payload()["groups"]

        assert [g["kind"] for g in groups] == ["stt"]
        assert [r["id"] for r in groups[0]["rows"]] == ["whisper-small.en"]

    def test_prepared_only(self):
        view = _running(filter=LibraryFilter(prepared_only=True))

        rows = [r["id"] for g in view.payload()["groups"] for r in g["rows"]]

        assert rows == ["qwen3-4b", "kokoro-82m"]

    def test_a_group_with_nothing_prepared_says_how_to_see_it_all(self):
        view = _running(filter=LibraryFilter(kind="stt", prepared_only=True))

        (group,) = view.payload()["groups"]

        assert group["rows"] == []
        assert group["empty"].startswith("Nothing prepared yet")

    def test_the_kind_chips_list_only_kinds_this_computer_has(self):
        listing = samples.listing(samples.MODELS[:2])

        filters = ModelLibraryView("running", listing=listing).payload()["filters"]

        assert [k["id"] for k in filters["kinds"]] == ["", "text"]

    def test_a_kind_with_no_model_here_says_so(self):
        listing = samples.listing(samples.MODELS[:2])
        view = ModelLibraryView(
            "running", listing=listing, filter=LibraryFilter(kind="image")
        )

        (group,) = view.payload()["groups"]

        assert group["empty"] == "No model of this kind runs on this computer."

    def test_a_page_sends_them_as_it_kept_them(self):
        assert LibraryFilter.read({"kind": "tts", "prepared_only": 1}) == LibraryFilter(
            "tts", True
        )
        assert LibraryFilter.read({"kind": "engines"}) == LibraryFilter()
        assert LibraryFilter.read(None) == LibraryFilter()

    def test_the_filters_in_vietnamese(self):
        set_language("vi")

        labels = [k["label"] for k in _running().payload()["filters"]["kinds"]]

        assert labels[0] == "Tất cả" and "Giọng đọc" in labels


class TestNoEngineNames:
    """D6: no engine or backend name in the page's payload, in either language."""

    @pytest.mark.parametrize("language", ["en", "vi"])
    @pytest.mark.parametrize("page", PAGES)
    def test_no_payload_string_names_an_engine(self, page, language):
        set_language(language)
        listing = samples.listing()
        view = ModelLibraryView(
            page,
            machine=samples.machine(),
            listing=listing if page in ("running", "probe_failed") else None,
            jobs=samples.jobs(),
            selection=samples.selection(),
        )

        text = json.dumps(_strings(view.payload()), ensure_ascii=False).lower()

        assert not [engine for engine in _ENGINES if engine in text]

    def test_even_a_listing_with_diagnostics_names_none(self):
        # An admin's ``?diagnostics=true`` listing names a backend: it is never read.
        raw = [
            samples.model(
                "q",
                "text",
                "Q",
                1000,
                {"cpu": samples.mode(backend={"engine": "llamacpp", "variant": "cpu"})},
            )
        ]

        payload = ModelLibraryView("running", listing=samples.listing(raw)).payload()

        assert "llamacpp" not in json.dumps(payload)
