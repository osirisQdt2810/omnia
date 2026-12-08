"""``ModelFamily``: the sizes of one family as one card — grouping, order, the size a card opens
on, the runtime the family shares (or each size keeps, in a mode on different engines), and the
payload the page draws (a snapshot)."""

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

        assert {
            k: v for k, v in payload.items() if k not in ("variants", "runtime")
        } == {
            "key": "family:Qwen3 Instruct",
            "title": "Qwen3 Instruct",
            "default": "qwen3-4b",
        }
        # The two sample sizes report different runtimes (two engines): each keeps its own.
        assert payload["runtime"] is None
        assert [
            {k: v for k, v in variant.items() if k not in ("row", "runtime")}
            for variant in payload["variants"]
        ] == [
            {"id": "qwen3-1.7b", "size_label": "1.7B"},
            {"id": "qwen3-4b", "size_label": "4B"},
        ]
        small, large = payload["variants"]
        assert small["row"] == family.rows[0].size_payload()
        assert (small["row"]["size"], small["runtime"]["state"]) == (
            "1.1 GB",
            "not_prepared",
        )
        assert [o["label"] for o in small["runtime"]["prepare"]] == [
            "Prepare for GPU · 870 MB",
            "Prepare for CPU · 150 MB",
            "Prepare for CPU and GPU · 1.0 GB",
        ]
        assert (large["row"]["size"], large["runtime"]["state"]) == (
            "2.5 GB",
            "prepared",
        )
        assert large["runtime"]["status"] == "Ready · GPU (runtime 45 MB) · Loaded now"
        assert [c["label"] for c in large["row"]["chips"]] == ["CPU", "GPU"]


def _whisper2(size: str, mib: int, gpu_env_mib: int = 900, **cpu: object) -> dict:
    """A Whisper size with a CPU and a GPU mode; the CPU one prepared unless ``cpu`` says."""
    return samples.model(
        f"whisper-{size}",
        "stt",
        f"Whisper {size}",
        mib,
        {
            "cpu": samples.mode(
                **{"env": "prepared", "env_mib": 150, "weights_mib": mib, **cpu}
            ),
            "gpu": samples.mode(env_mib=gpu_env_mib, weights_mib=mib),
        },
        family="Whisper",
        size_label=size,
    )


class TestTheSharedRuntime:
    def test_sizes_on_one_engine_share_every_mode(self):
        (family,) = ModelFamily.group(
            _rows(_whisper2("base", 145), _whisper2("large-v3", 3100))
        )

        assert family.shared_modes() == ("cpu", "gpu")
        assert [family.size_runtime(row) for row in family.rows] == [None, None]

    def test_the_family_prepares_and_removes_once_per_mode(self):
        (family,) = ModelFamily.group(
            _rows(_whisper2("base", 145), _whisper2("large-v3", 3100))
        )

        runtime = family.payload()["runtime"]

        assert runtime["status"] == "Ready · CPU (runtime 150 MB)"
        assert [o["label"] for o in runtime["prepare"]] == ["Prepare for GPU · 900 MB"]
        assert [(o["mode"], o["part"]) for o in runtime["remove"]] == [("cpu", "env")]

    def test_a_prepare_of_any_size_is_the_familys_job(self):
        running = samples.jobs(
            [
                {
                    "id": "p",
                    "kind": "prepare",
                    "target": "whisper-large-v3",
                    "state": "running",
                    "percent": 30.0,
                }
            ]
        )
        listing = samples.listing([_whisper2("base", 145), _whisper2("large-v3", 3100)])
        (family,) = ModelFamily.group(
            LibraryRow(model, jobs=running) for model in listing.models
        )

        runtime = family.payload()["runtime"]

        assert runtime["state"] == "preparing" and runtime["job"]["job_id"] == "p"
        assert runtime["prepare"] == []

    def test_a_mode_the_sizes_run_on_different_engines_falls_back_to_each_size(self):
        # [backends] put large-v3's GPU on another engine: its GPU runtime differs.
        (family,) = ModelFamily.group(
            _rows(
                _whisper2("base", 145),
                _whisper2("large-v3", 3100, gpu_env_mib=2400),
            )
        )

        payload = family.payload()

        assert family.shared_modes() == ("cpu",)
        # The CPU runtime stays the family's; each size has its own GPU Prepare.
        assert payload["runtime"]["modes"] == ["cpu"]
        assert payload["runtime"]["prepare"] == []
        base, large = (v["runtime"] for v in payload["variants"])
        assert base["modes"] == large["modes"] == ["gpu"]
        assert [o["label"] for o in base["prepare"]] == ["Prepare for GPU · 900 MB"]
        assert [o["label"] for o in large["prepare"]] == ["Prepare for GPU · 2.4 GB"]

    def test_the_family_runtime_reads_through_a_size_that_can_run_it(self):
        # large-v3's GPU is blocked here, base's is not: the family still offers the GPU.
        blocked = _whisper2("large-v3", 3100)
        blocked["modes"]["gpu"] = samples.mode(
            "blocked", env_mib=900, reason_code="insufficient_memory", needs_mib=9000
        )
        (family,) = ModelFamily.group(_rows(blocked, _whisper2("base", 145)))

        runtime = family.payload()["runtime"]

        assert [o["label"] for o in runtime["prepare"]] == ["Prepare for GPU · 900 MB"]
