"""``ModelFamily``: the sizes of one family as one card — grouping, order, the size a card opens
on, and the payload the page draws (a snapshot)."""

from __future__ import annotations

from omnia.core.system.native_runtimes.omnia_infer.report import LibraryRow, ModelFamily
from tests.core.system.native_runtimes.omnia_infer.report import samples


def _rows(*models: dict, in_use: str = "") -> list[LibraryRow]:
    listing = samples.listing(list(models))
    return [LibraryRow(model, in_use=model.id == in_use) for model in listing.models]


def _whisper(size: str, mib: int, **mode: object) -> dict:
    return samples.model(
        f"whisper-{size}",
        "stt",
        f"Whisper {size}",
        mib,
        {"cpu": samples.mode(env_mib=150, weights_mib=mib, **mode)},
        licence="MIT",
        family="Whisper",
        size_label=size,
    )


class TestGrouping:
    def test_two_sizes_of_a_family_are_one_card(self):
        (family,) = ModelFamily.group(
            _rows(_whisper("small.en", 480), _whisper("large-v3", 3100))
        )

        assert family.name == "Whisper" and len(family.rows) == 2

    def test_its_sizes_are_ordered_smallest_first(self):
        (family,) = ModelFamily.group(
            _rows(
                _whisper("large-v3", 3100),
                _whisper("small.en", 480),
                _whisper("large-v3-turbo", 1600),
            )
        )

        assert [r.model.size_label for r in family.rows] == [
            "small.en",
            "large-v3-turbo",
            "large-v3",
        ]

    def test_families_keep_the_order_they_first_appear_in(self):
        rows = _rows(
            _whisper("small.en", 480),
            samples.MODELS[2],  # Gemma: no family of its own
            _whisper("large-v3", 3100),
        )

        families = ModelFamily.group(rows)

        assert [f.title() for f in families] == ["Whisper", "Gemma 4 26B A4B"]

    def test_a_model_from_a_server_with_no_families_is_its_own_card(self):
        plain = [
            {k: v for k, v in m.items() if k not in ("family", "size_label")}
            for m in samples.MODELS[:2]
        ]

        families = ModelFamily.group(_rows(*plain))

        assert [f.key for f in families] == ["model:qwen3-4b", "model:qwen3-1.7b"]
        assert [f.title() for f in families] == [
            "Qwen3 4B Instruct",
            "Qwen3 1.7B Instruct",
        ]


class TestTheSizeACardOpensOn:
    def test_a_prepared_size(self):
        (family,) = ModelFamily.group(
            _rows(_whisper("small.en", 480), _whisper("large-v3", 3100, env="prepared"))
        )

        assert family.default().model.id == "whisper-large-v3"

    def test_the_one_in_use_among_several_prepared(self):
        (family,) = ModelFamily.group(
            _rows(
                _whisper("small.en", 480, env="prepared"),
                _whisper("large-v3", 3100, env="prepared"),
                in_use="whisper-large-v3",
            )
        )

        assert family.default().model.id == "whisper-large-v3"

    def test_else_the_recommended_one(self):
        (family,) = ModelFamily.group(
            _rows(
                _whisper("small.en", 480), _whisper("large-v3", 3100, recommended=True)
            )
        )

        assert family.default().model.id == "whisper-large-v3"

    def test_else_the_smallest(self):
        (family,) = ModelFamily.group(
            _rows(_whisper("large-v3", 3100), _whisper("small.en", 480))
        )

        assert family.default().model.id == "whisper-small.en"


class TestThePayload:
    def test_a_single_model_has_one_variant_and_no_size_label(self):
        (family,) = ModelFamily.group(_rows(_whisper("small.en", 480)))

        payload = family.payload()

        assert payload["title"] == "Whisper small.en"
        assert [v["size_label"] for v in payload["variants"]] == [""]

    def test_a_size_with_no_label_is_named_by_its_model(self):
        unlabelled = {**_whisper("large-v3", 3100), "size_label": ""}
        (family,) = ModelFamily.group(_rows(_whisper("small.en", 480), unlabelled))

        labels = [v["size_label"] for v in family.payload()["variants"]]

        assert labels == ["small.en", "Whisper large-v3"]

    def test_the_snapshot(self):
        (family,) = ModelFamily.group(
            _rows(samples.MODELS[0], samples.MODELS[1], in_use="qwen3-4b")
        )

        payload = family.payload()

        assert {k: v for k, v in payload.items() if k != "variants"} == {
            "key": "family:Qwen3 Instruct",
            "title": "Qwen3 Instruct",
            "default": "qwen3-4b",
        }
        assert [
            {k: v for k, v in variant.items() if k != "row"}
            for variant in payload["variants"]
        ] == [
            {"id": "qwen3-1.7b", "size_label": "1.7B"},
            {"id": "qwen3-4b", "size_label": "4B"},
        ]
        small, large = (variant["row"] for variant in payload["variants"])
        assert small == LibraryRow(family.rows[0].model).payload()
        assert (small["state"], small["size"], small["prepared"]) == (
            "not_prepared",
            "1.1 GB",
            False,
        )
        assert [o["label"] for o in small["prepare"]] == [
            "Prepare for GPU · 870 MB",
            "Prepare for CPU · 150 MB",
            "Prepare for CPU and GPU · 1.0 GB",
        ]
        assert (large["state"], large["size"], large["prepared"]) == (
            "prepared",
            "2.5 GB",
            True,
        )
        assert large["status"] == "Ready · GPU (runtime 45 MB) · In use"
        assert [c["label"] for c in large["chips"]] == ["CPU", "GPU"]
