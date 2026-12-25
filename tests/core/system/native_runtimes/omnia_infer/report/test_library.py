"""The Local models catalog (``ModelLibraryView``): every page state in English and Vietnamese,
the kind tabs (no "All"), the family cards, the filters, nothing to press, and no engine name
anywhere in its payload (D6)."""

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
        **kwargs,
    )


def _rows(payload: dict) -> list[dict]:
    """Every size's row payload on the page, card by card."""
    return [
        variant["row"]
        for group in payload.get("groups", [])
        for family in group["families"]
        for variant in family["variants"]
    ]


def _every_row(**kwargs) -> list[dict]:
    """Every row of every kind: the page shows one kind at a time."""
    return [
        row
        for kind in ("text", "image", "stt", "tts", "embeddings", "ocr", "vad")
        for row in _rows(_running(filter=LibraryFilter(kind=kind), **kwargs).payload())
    ]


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
                "Every model this computer can run. Download and remove them on an "
                "omnia-infer card in 🔑 Keys.",
                "Mọi model máy tính này chạy được. Tải về và gỡ chúng trên một thẻ "
                "omnia-infer trong 🔑 Key.",
            ),
            (
                "stopped",
                "Start omnia-infer to see what this computer can run.",
                "Hãy chạy omnia-infer để xem máy tính này chạy được gì.",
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

    def test_running_lists_the_machine_disk_and_a_tab_per_kind(self):
        payload = _running().payload()

        assert payload["machine"] == (
            "This computer: macos arm64 · 10 cores · 16.0 GB RAM · GPU: Apple M4"
        )
        assert payload["disk"] == (
            "Runtimes 1.4 GB · model weights 3.1 GB · 112.0 GB free"
        )
        assert [k["label"] for k in payload["filters"]["kinds"]] == [
            "Text",
            "Image",
            "Speech",
            "Voices",
            "Sentence embedding",
            "Text in pictures",
            "Voice activity",
        ]

    def test_the_tabs_in_vietnamese(self):
        set_language("vi")

        labels = [k["label"] for k in _running().payload()["filters"]["kinds"]]

        assert labels == [
            "Văn bản",
            "Hình ảnh",
            "Giọng nói",
            "Giọng đọc",
            "Nhúng câu (sentence embedding)",
            "Chữ trong ảnh",
            "Nhận biết giọng nói",
        ]

    def test_a_model_with_no_build_here_is_hidden(self):
        ids = [row["id"] for row in _every_row()]

        assert "vision-only-cuda" not in ids
        assert "gemma-4-26b" in ids  # blocked everywhere: listed, greyed

    def test_the_catalog_has_nothing_to_press(self):
        payload = _running().payload()

        assert "busy" not in payload
        for row in _every_row():
            assert not {"prepare", "remove", "update", "retry", "job"} & set(row)
        for family in payload["groups"][0]["families"]:
            assert set(family) == {"key", "title", "variants", "default"}

    def test_each_row_says_whether_and_where_it_is_installed(self):
        listing = samples.listing(
            [
                samples.model(
                    "q",
                    "text",
                    "Q",
                    1000,
                    {
                        "cpu": samples.mode(env="prepared", weights="present"),
                        "gpu": samples.mode(env="prepared", weights="present"),
                    },
                ),
                samples.model(
                    "r", "text", "R", 900, {"cpu": samples.mode(weights_mib=900)}
                ),
            ]
        )

        rows = _rows(ModelLibraryView("running", listing=listing).payload())

        assert [(r["id"], r["installed"], r["status"]) for r in rows] == [
            ("q", True, "Installed (CPU, GPU)"),
            (
                "r",
                False,
                "Not installed · download it on an omnia-infer card in 🔑 Keys",
            ),
        ]
        assert [c["installed"] for c in rows[0]["chips"]] == [True, True]

    def test_a_model_loaded_now_says_so(self):
        statuses = [row["status"] for row in _every_row()]

        assert any(status.endswith("· Loaded now") for status in statuses)

    def test_probe_failed_says_why_and_shows_cpu_chips_only(self):
        view = ModelLibraryView(
            "probe_failed",
            listing=samples.listing(),
            reason=Text("GPU probe crashed", "GPU probe crashed"),  # i18n: keep
        )

        payload = view.payload()

        assert payload["reason"] == "GPU probe crashed"
        assert payload["gpu_note"] == "The GPU could not be read."
        chips = {c["mode"] for r in _rows(payload) for c in r["chips"]}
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
        assert [r["id"] for r in _rows(view.payload())] == ["whisper-small.en"]

    def test_there_is_no_all_tab_and_the_page_opens_on_the_first_kind(self):
        payload = _running().payload()

        assert "" not in [k["id"] for k in payload["filters"]["kinds"]]
        assert payload["filters"]["kind"] == "text"
        assert [g["kind"] for g in payload["groups"]] == ["text"]

    def test_there_is_no_prepared_only_filter(self):
        payload = _running().payload()

        assert set(payload["filters"]) == {"kinds", "kind"}
        assert set(payload["groups"][0]) == {"kind", "title", "note", "families"}

    def test_a_family_card_opens_on_its_loaded_size(self):
        (group,) = _running().payload()["groups"]

        family = group["families"][0]
        assert family["title"] == "Qwen3 Instruct"
        assert family["default"] == "qwen3-4b"

    def test_the_kind_tabs_list_only_kinds_this_computer_has(self):
        listing = samples.listing(samples.MODELS[:2])

        filters = ModelLibraryView("running", listing=listing).payload()["filters"]

        assert [k["id"] for k in filters["kinds"]] == ["text"]

    def test_a_kind_with_no_model_here_shows_the_first_kind_that_has_one(self):
        listing = samples.listing(samples.MODELS[:2])
        view = ModelLibraryView(
            "running", listing=listing, filter=LibraryFilter(kind="image")
        )

        payload = view.payload()

        assert payload["filters"]["kind"] == "text"
        assert [g["kind"] for g in payload["groups"]] == ["text"]

    def test_nothing_listed_has_no_tab_and_no_group(self):
        payload = ModelLibraryView("running", listing=samples.listing([])).payload()

        assert payload["filters"]["kinds"] == [] and payload["groups"] == []

    def test_two_sizes_of_a_family_are_one_card(self):
        (group,) = _running().payload()["groups"]

        assert [f["title"] for f in group["families"]] == [
            "Qwen3 Instruct",
            "Gemma 4 26B A4B",
        ]
        sizes = [v["size_label"] for v in group["families"][0]["variants"]]
        assert sizes == ["1.7B", "4B"]

    def test_a_page_sends_them_as_it_kept_them(self):
        assert LibraryFilter.read({"kind": "tts"}) == LibraryFilter("tts")
        assert LibraryFilter.read({"kind": "engines"}) == LibraryFilter()
        assert LibraryFilter.read(None) == LibraryFilter()

    def test_the_filters_in_vietnamese(self):
        set_language("vi")

        labels = [k["label"] for k in _running().payload()["filters"]["kinds"]]

        assert labels[0] == "Văn bản" and "Giọng đọc" in labels


class TestWhoReadsPictures:
    """The Text-in-pictures tab says what reads here: macOS itself on a Mac, else the model."""

    @staticmethod
    def _note(kind: str, **machine) -> str:
        view = ModelLibraryView(
            page="running",
            machine=samples.machine(**machine),
            listing=samples.listing(),
            filter=LibraryFilter(kind=kind),
        )
        (group,) = view.payload()["groups"]
        return group["note"]

    def test_a_mac_reads_with_macos_and_still_needs_the_model(self):
        note = self._note("ocr")

        assert "macOS" in note and "Vietnamese" in note and "Install the model" in note

    @pytest.mark.parametrize("system", ["windows", "linux"])
    def test_any_other_computer_reads_with_the_model(self, system):
        note = self._note("ocr", os=system)

        assert "macOS" not in note and "English only" in note

    def test_a_voice_activity_model_says_where_it_is_used(self):
        assert "Voice Answer" in self._note("vad")

    def test_no_other_kind_has_a_note(self):
        assert self._note("text") == ""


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
