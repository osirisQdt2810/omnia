"""A job on an omnia-infer 0.8 server, as a page follows it (``JobStatus``)."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import set_language
from omnia.core.system.native_runtimes.omnia_infer.report import (
    DownloadShare,
    JobStatus,
)
from tests.core.system.native_runtimes.omnia_infer.report import samples


def _job(**fields):
    base = {"id": "j1", "kind": "fetch", "target": "qwen3-4b", "state": "running"}
    return samples.jobs([{**base, **fields}])[0]


class TestReading:
    def test_no_job_is_idle(self):
        status = JobStatus.read(None)

        assert status.state == "idle" and not status.running

    @pytest.mark.parametrize(
        ("state", "running"),
        [
            ("queued", True),
            ("running", True),
            ("done", False),
            ("failed", False),
            ("cancelled", False),
        ],
    )
    def test_it_runs_while_queued_or_running(self, state, running):
        assert JobStatus.read(_job(state=state)).running is running

    def test_a_running_job_has_its_percent_and_cancel(self):
        payload = JobStatus.read(_job(percent=37.4)).payload()

        assert payload["percent"] == 37
        assert payload["cancellable"] is True
        assert payload["job_id"] == "j1"
        assert payload["step_label"] == "Downloading"
        assert payload["freed"] == ""

    def test_a_removal_says_what_it_freed(self):
        payload = JobStatus.read(
            _job(kind="remove", state="done", freed_mib=1500)
        ).payload()

        assert payload["step_label"] == "Removing" and payload["freed"] == "1.5 GB"

    def test_a_queued_job_says_it_waits(self):
        payload = JobStatus.read(_job(state="queued")).payload()

        assert payload["step_label"] == "Waiting for an earlier job"
        assert payload["percent"] == -1


class TestAFailure:
    def test_a_known_code_is_said_in_omnias_words(self):
        status = JobStatus.read(
            _job(state="failed", error_code="fetch_failed", message="HTTP 502")
        )

        assert str(status.error).startswith("A download failed")
        assert status.payload()["error_code"] == "fetch_failed"

    def test_a_full_disk_never_shows_the_servers_sentence(self):
        status = JobStatus.read(
            _job(
                state="failed", error_code="disk_full", message="needs 2 GB, 1 GB free"
            )
        )

        assert "needs 2 GB" not in str(status.error)
        assert str(status.error).startswith("Not enough free disk space")

    def test_an_unknown_code_never_shows_the_servers_sentence(self):
        status = JobStatus.read(
            _job(state="failed", error_code="engine_error", message="vllm crashed")
        )

        assert "vllm" not in str(status.error).lower()
        assert "log" in str(status.error)

    def test_vietnamese(self):
        status = JobStatus.read(_job(state="failed", error_code="busy"))
        set_language("vi")
        try:
            assert status.payload()["error"].startswith("Server đang bận")
        finally:
            set_language("en")


class TestDownloadShare:
    """A prepare and its fetch drawn as ONE Download, each by its size."""

    def test_the_prepare_fills_the_runtimes_part(self):
        share = DownloadShare(runtime_mib=100, weights_mib=300)

        status = share.overall(
            JobStatus.read(_job(kind="prepare", percent=50)), "prepare"
        )

        assert status.percent == 12 and status.kind == "fetch"
        assert status.payload()["step_label"] == "Downloading"

    def test_the_fetch_starts_where_the_runtime_ended(self):
        share = DownloadShare(runtime_mib=100, weights_mib=300)

        assert share.overall(JobStatus.read(_job(percent=0)), "fetch").percent == 25
        assert share.overall(JobStatus.read(_job(percent=100)), "fetch").percent == 100

    def test_a_download_with_its_runtime_ready_is_its_own_percent(self):
        status = DownloadShare(0, 300).overall(
            JobStatus.read(_job(percent=40)), "fetch"
        )

        assert status.percent == 40

    def test_no_percent_yet_stays_unknown(self):
        queued = JobStatus.read(_job(state="queued"))

        assert DownloadShare(100, 300).overall(queued, "prepare").percent == -1
