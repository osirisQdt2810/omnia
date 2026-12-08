"""One model of the Native runtimes model list (``LibraryRow``): its chips, its runtime's and
its weights' states, and what may be done now, in English and Vietnamese."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import set_language
from omnia.core.system.native_runtimes.omnia_infer.report import LibraryRow, size_text
from tests.core.system.native_runtimes.omnia_infer.report import samples


def _row(model_id: str, **kwargs) -> LibraryRow:
    model = next(m for m in samples.listing().models if m.id == model_id)
    return LibraryRow(model, **{"jobs": samples.jobs(), **kwargs})


def _payload(row: LibraryRow) -> dict:
    """The row as one model's card draws it: its size part and its runtime part, Remove
    offering its runtime and its weights."""
    size, runtime = row.size_payload(), row.runtime_payload()
    weights = [size["remove_weights"]] if size["remove_weights"] else []
    return {**size, **runtime, "remove": runtime["remove"] + weights}


def _model(modes: dict, **extra) -> LibraryRow:
    raw = samples.model("m", "text", "Model", 1000, modes, **extra)
    return LibraryRow(samples.listing([raw]).models[0])


class TestChips:
    def test_one_chip_per_mode_with_a_build_here(self):
        assert [c["mode"] for c in _payload(_row("whisper-small.en"))["chips"]] == [
            "cpu"
        ]

    def test_a_blocked_mode_is_greyed_with_its_reason(self):
        chips = _payload(_row("gemma-4-26b"))["chips"]

        assert [c["available"] for c in chips] == [False, False]
        assert chips[1]["reason"] == (
            "Needs 19000 MB of memory, more than this computer can give it."
        )

    def test_a_model_with_no_build_here_is_not_listed(self):
        assert not _row("vision-only-cuda").visible

    def test_an_unread_gpu_shows_the_cpu_chip_only(self):
        chips = _payload(_row("qwen3-1.7b", gpu_unread=True))["chips"]

        assert [c["mode"] for c in chips] == ["cpu"]


class TestTheRuntimesState:
    @pytest.mark.parametrize(
        ("model_id", "state", "status"),
        [
            ("qwen3-1.7b", "not_prepared", "Not prepared · runtime 870 MB"),
            ("all-minilm-l6-v2", "preparing", "Preparing the runtime · 42%"),
            ("qwen3-4b", "prepared", "Ready · GPU (runtime 45 MB)"),
            ("kokoro-82m", "update_available", "Update available: a newer runtime"),
            ("piper-vi", "failed", "Not enough free disk space for it."),
        ],
    )
    def test_each_state_in_english(self, model_id, state, status):
        payload = _payload(_row(model_id))

        assert payload["state"] == state
        assert payload["status"].startswith(status)

    @pytest.mark.parametrize(
        ("model_id", "status"),
        [
            ("qwen3-1.7b", "Chưa chuẩn bị · runtime 870 MB"),
            ("all-minilm-l6-v2", "Đang chuẩn bị runtime · 42%"),
            ("qwen3-4b", "Sẵn sàng · GPU (runtime 45 MB)"),
            ("kokoro-82m", "Có bản cập nhật"),
            ("piper-vi", "Không đủ dung lượng trống"),
        ],
    )
    def test_each_state_in_vietnamese(self, model_id, status):
        set_language("vi")

        assert _payload(_row(model_id))["status"].startswith(status)

    def test_queued_waits_for_an_earlier_job(self):
        jobs = samples.jobs(
            [{"id": "q", "kind": "prepare", "target": "qwen3-1.7b", "state": "queued"}]
        )

        payload = _payload(_row("qwen3-1.7b", jobs=jobs))

        assert payload["state"] == "queued"
        assert payload["status"] == "Waiting for an earlier job"
        assert payload["job"]["cancellable"] is True
        assert payload["prepare"] == []  # one job at a time

    def test_a_model_in_use_says_so(self):
        assert _payload(_row("qwen3-4b", in_use=True))["status"].endswith("· In use")

    def test_blocked_everywhere_says_why_per_mode(self):
        status = _payload(_row("gemma-4-26b"))["status"]

        assert status.startswith(
            "CPU: Too slow on this computer. · GPU: Needs 19000 MB"
        )

    def test_a_preparing_row_has_its_bar_and_cancel(self):
        job = _payload(_row("all-minilm-l6-v2"))["job"]

        assert job["percent"] == 42 and job["cancellable"] and job["job_id"] == "j-mini"

    def test_a_failed_prepare_offers_retry(self):
        retry = _payload(_row("piper-vi"))["retry"]

        assert retry["label"] == "Retry" and retry["modes"] == ["cpu"]


class TestTheWeightsState:
    @pytest.mark.parametrize(
        ("weights", "en", "vi"),
        [
            (
                "present",
                "Weights on this computer (1.0 GB)",
                "Trọng số đã có trên máy (1.0 GB)",
            ),
            (
                "absent",
                "Downloads 1.0 GB when you pick it in 🔑 Keys",
                "Tải 1.0 GB khi bạn chọn nó trong 🔑 Key",
            ),
            (
                "downloading",
                "Downloading weights (picked in 🔑 Keys)",
                "Đang tải trọng số (đã chọn trong 🔑 Key)",
            ),
        ],
    )
    def test_each_weights_state(self, weights, en, vi):
        row = _model({"cpu": samples.mode(weights=weights, weights_mib=1000)})

        assert str(row.weights_line()) == en
        assert row.weights_line().vi == vi

    def test_a_pick_downloading_shows_its_percent(self):
        row = _model({"cpu": samples.mode(weights="downloading", weights_mib=1000)})

        assert (
            str(row.weights_line(37)) == "Downloading weights 37% (picked in 🔑 Keys)"
        )

    def test_a_model_this_computer_cannot_run_has_no_weights_line(self):
        assert _payload(_row("gemma-4-26b"))["weights_line"] == ""


class TestPrepareSizesPerMode:
    def test_each_mode_says_what_it_downloads_then_both(self):
        options = _payload(_row("qwen3-1.7b"))["prepare"]

        assert [(o["modes"], o["label"]) for o in options] == [
            (["gpu"], "Prepare for GPU · 870 MB"),
            (["cpu"], "Prepare for CPU · 150 MB"),
            (["cpu", "gpu"], "Prepare for CPU and GPU · 1.0 GB"),
        ]

    def test_a_prepared_mode_is_not_offered_again(self):
        options = _payload(_row("qwen3-4b"))["prepare"]

        assert [o["modes"] for o in options] == [["cpu"]]

    def test_a_recommended_mode_comes_first(self):
        row = _model(
            {
                "cpu": samples.mode(env_mib=10, recommended=True),
                "gpu": samples.mode(env_mib=900),
            }
        )

        assert row.prepare_options()[0]["modes"] == ["cpu"]

    def test_in_vietnamese(self):
        set_language("vi")

        labels = [o["label"] for o in _payload(_row("qwen3-1.7b"))["prepare"]]

        assert labels[0] == "Chuẩn bị cho GPU · 870 MB"

    def test_a_blocked_model_offers_no_prepare(self):
        assert _payload(_row("gemma-4-26b"))["prepare"] == []

    def test_an_update_prepares_the_stale_mode_again(self):
        update = _payload(_row("kokoro-82m"))["update"]

        assert update["modes"] == ["cpu"] and update["label"] == "Update · 200 MB"


class TestRemove:
    def test_the_weights_or_each_prepared_runtime(self):
        parts = [(o["mode"], o["part"]) for o in _payload(_row("qwen3-4b"))["remove"]]

        assert parts == [("gpu", "env"), ("", "weights")]

    def test_a_runtime_remove_says_it_is_shared(self):
        (option,) = _row("qwen3-4b").remove_runtime_options()

        assert option["label"] == "Remove the GPU runtime"
        assert option["note"] == (
            "Every model that uses this runtime will need preparing again."
        )

    def test_a_runtime_remove_in_vietnamese(self):
        set_language("vi")

        (option,) = _row("qwen3-4b").remove_runtime_options()

        assert option["label"] == "Gỡ runtime GPU"
        assert option["note"] == "Mọi model dùng runtime này sẽ cần được chuẩn bị lại."

    def test_a_model_prepared_in_both_modes_removes_one_mode(self):
        row = _model(
            {
                "cpu": samples.mode(env="prepared", env_mib=10),
                "gpu": samples.mode(env="prepared", env_mib=20),
            }
        )

        parts = [(o["mode"], o["part"]) for o in row.remove_runtime_options()]

        assert parts == [("cpu", "env"), ("gpu", "env")]

    def test_nothing_on_disk_nothing_to_remove(self):
        assert _payload(_row("qwen3-1.7b"))["remove"] == []


class TestSizes:
    @pytest.mark.parametrize(
        ("mib", "text"), [(63, "63 MB"), (999, "999 MB"), (1100, "1.1 GB")]
    )
    def test_size_text(self, mib, text):
        assert size_text(mib) == text


class TestWhichJobCounts:
    """The server lists running and queued jobs first, then the finished ones newest first:
    a running job is chosen by its state, and the newest finished one says what came last.
    """

    def _row(self, jobs, env="not_prepared"):
        model = _model({"cpu": samples.mode(env=env)}).model
        return LibraryRow(model, jobs=samples.jobs(jobs))

    def _job(self, job_id, state, kind="prepare", **extra):
        return {"id": job_id, "kind": kind, "target": "m", "state": state, **extra}

    def test_a_retry_that_succeeded_supersedes_the_failure_in_any_order(self):
        failed = self._job("a", "failed", error_code="fetch_failed")
        done = self._job("b", "done")

        for jobs in ([failed, done], [done, failed]):
            row = self._row(jobs, env="prepared")
            assert row.state() == "prepared"

    def test_a_running_retry_shows_whatever_order_the_server_lists(self):
        failed = self._job("a", "failed", error_code="fetch_failed")
        running = self._job("b", "running", percent=30.0)

        for jobs in ([running, failed], [failed, running]):
            row = self._row(jobs)
            assert row.state() == "preparing"
            assert row.job().id == "b"

    def test_a_failure_with_nothing_since_is_still_said(self):
        row = self._row([self._job("a", "failed", error_code="disk_full")])

        assert row.state() == "failed"
        assert str(row.status()).startswith("Not enough free disk space")

    def test_a_removal_since_supersedes_an_old_failure(self):
        jobs = [
            self._job("b", "done", kind="remove"),
            self._job("a", "failed", error_code="fetch_failed"),
        ]

        assert self._row(jobs).state() == "not_prepared"

    def test_a_prepare_that_failed_after_a_removal_is_said_with_retry(self):
        jobs = [
            self._job("c", "failed", error_code="disk_full"),
            self._job("b", "done", kind="remove"),
            self._job("a", "done"),
        ]
        row = self._row(jobs)

        assert row.state() == "failed"
        assert str(row.status()).startswith("Not enough free disk space")
        assert _payload(row)["retry"] is not None

    def test_a_failed_removal_is_said_beside_what_it_left(self):
        jobs = [
            self._job("b", "failed", kind="remove", error_code="disk_full"),
            self._job("a", "done"),
        ]
        row = self._row(jobs, env="prepared")

        assert row.state() == "prepared"
        status = str(row.status())
        assert status.startswith("Ready") and "Remove failed" in status
        assert "Not enough free disk space" in status
        assert _payload(row)["remove"]  # Remove is offered again

    def test_a_prepare_since_a_failed_removal_says_nothing_of_it(self):
        jobs = [
            self._job("c", "done"),
            self._job("b", "failed", kind="remove", error_code="disk_full"),
        ]

        assert "Remove failed" not in str(self._row(jobs, env="prepared").status())

    def test_the_servers_own_failed_state_is_said(self):
        row = self._row([], env="failed")

        assert row.state() == "failed"
        assert "Try again" in str(row.status())


class TestAModeFailureWhileAnotherIsAlreadyPrepared:
    """CPU prepared, GPU not: a failure or a cancel on the still-missing GPU must not be
    swallowed just because the row, as a whole, has something ready (§1 of the review).
    """

    def _row(self, gpu_mode: dict, jobs: list[dict] | None = None) -> LibraryRow:
        model = _model({"cpu": samples.mode(env="prepared"), "gpu": gpu_mode}).model
        return LibraryRow(model, jobs=samples.jobs(jobs or []))

    def _job(self, job_id, state, kind="prepare", **extra):
        return {"id": job_id, "kind": kind, "target": "m", "state": state, **extra}

    def test_a_failed_gpu_prepare_is_said_with_retry_for_gpu(self):
        row = self._row(
            samples.mode(), jobs=[self._job("a", "failed", error_code="disk_full")]
        )

        assert row.state() == "prepared"  # the row stays Ready, not "failed" whole-row
        status = str(row.status())
        assert "GPU failed" in status and "Not enough free disk space" in status
        assert _payload(row)["retry"] == {"modes": ["gpu"], "label": "Retry", "mib": 0}
        assert _payload(row)["prepare"] == []  # Retry replaces it, not a second Prepare

    def test_the_servers_own_gpu_failed_env_is_said_with_no_jobs(self):
        row = self._row(samples.mode(env="failed"))

        assert row.state() == "prepared"
        status = str(row.status())
        assert "GPU failed" in status and "Try again" in status
        assert _payload(row)["retry"]["modes"] == ["gpu"]

    def test_a_cancelled_gpu_prepare_is_said_but_does_not_block_a_new_one(self):
        row = self._row(samples.mode(), jobs=[self._job("a", "cancelled")])

        assert row.state() == "prepared"
        assert "GPU cancelled" in str(row.status())
        # Cancelling is said until the next action; it never gates Prepare behind Retry.
        assert _payload(row)["retry"] is None
        assert [o["modes"] for o in _payload(row)["prepare"]] == [["gpu"]]

    def test_a_retry_that_succeeded_supersedes_the_gpu_failure(self):
        jobs = [
            self._job("b", "done"),
            self._job("a", "failed", error_code="disk_full"),
        ]
        row = self._row(samples.mode(env="prepared"), jobs=jobs)

        assert "failed" not in str(row.status())
        assert _payload(row)["retry"] is None


class TestRetryRetriesWhatWasSubmitted:
    """Nothing prepared, two modes missing (``qwen3-1.7b``, neither recommended: the main
    mode defaults to GPU): Retry must retry the mode the learner actually chose, not that
    guess (§3 of the review)."""

    def _job(self, job_id, state, **extra):
        return {
            "id": job_id,
            "kind": "prepare",
            "target": "qwen3-1.7b",
            "state": state,
            **extra,
        }

    def test_retry_targets_the_mode_the_controller_remembers(self):
        failed = self._job("a", "failed", error_code="disk_full")
        row = _row("qwen3-1.7b", jobs=samples.jobs([failed]), job_modes={"a": ("cpu",)})

        payload = _payload(row)

        assert payload["retry"]["modes"] == ["cpu"]
        assert payload["prepare"] == []  # Retry replaces it, not a second Prepare

    def test_an_unknown_mode_offers_the_full_menu_instead_of_a_guess(self):
        failed = self._job("a", "failed", error_code="disk_full")
        row = _row("qwen3-1.7b", jobs=samples.jobs([failed]))  # job_modes: forgotten

        payload = _payload(row)

        assert payload["retry"] is None
        assert [o["modes"] for o in payload["prepare"]] == [
            ["gpu"],
            ["cpu"],
            ["cpu", "gpu"],
        ]


class TestCancel:
    def _row(self, jobs, cancelling=frozenset()):
        model = _model({"cpu": samples.mode()}).model
        return LibraryRow(model, jobs=samples.jobs(jobs), cancelling=cancelling)

    def _job(self, job_id, state, kind="prepare", **extra):
        return {"id": job_id, "kind": kind, "target": "m", "state": state, **extra}

    def test_a_cancel_in_flight_says_cancelling_and_offers_no_second_cancel(self):
        row = self._row([self._job("a", "running", percent=40.0)], frozenset({"a"}))

        payload = _payload(row)
        assert row.state() == "cancelling"
        assert payload["status"] == "Cancelling…"
        assert payload["job"]["cancellable"] is False

    def test_a_cancelled_prepare_is_said_until_the_next_action(self):
        row = self._row([self._job("a", "cancelled")])

        assert row.state() == "cancelled"
        assert _payload(row)["status"] == "Cancelled"
        assert row.status().vi == "Đã hủy"
        assert _payload(row)["prepare"]  # Prepare is offered again

    def test_the_next_action_replaces_it(self):
        row = self._row([self._job("b", "running"), self._job("a", "cancelled")])

        assert row.state() == "preparing"


class TestADownload:
    def test_a_running_fetch_is_downloading_weights_not_preparing(self):
        model = _model({"cpu": samples.mode(env="prepared")}).model
        jobs = samples.jobs(
            [
                {
                    "id": "f",
                    "kind": "fetch",
                    "target": "m",
                    "state": "running",
                    "percent": 25,
                }
            ]
        )
        row = LibraryRow(model, jobs=jobs)

        assert row.state() == "downloading"
        assert str(row.status()) == "Downloading weights · 25%"
