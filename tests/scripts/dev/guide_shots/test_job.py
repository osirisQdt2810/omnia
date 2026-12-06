"""Tests for ``RunJob`` / ``RunReport``: the two files the host and the driver exchange."""

from __future__ import annotations

from scripts.dev.guide_shots.job import RunJob, RunReport, ShotResult


class TestTheJob:
    def test_it_survives_the_trip_through_its_file(self, tmp_path):
        job = RunJob(
            guides=("voice-answer", "samples/learning-quiz"),
            langs=("en",),
            themes=("light", "dark"),
            out="/scratch/out",
            report="/scratch/report.json",
        )
        job.write(tmp_path / "job.json")

        assert RunJob.read(tmp_path / "job.json") == job

    def test_a_job_names_the_folder_its_lists_come_from(self, tmp_path):
        job = RunJob(("sync",), ("en",), ("light",), "/o", "/r", lists="/repo/examples")
        job.write(tmp_path / "job.json")

        assert RunJob.read(tmp_path / "job.json").lists == "/repo/examples"

    def test_a_job_file_from_before_the_lists_folder_reads_the_shipped_lists(
        self, tmp_path
    ):
        (tmp_path / "job.json").write_text(
            '{"guides": [], "langs": ["en"], "themes": ["light"], "out": "/o", '
            '"report": "/r"}',
            encoding="utf-8",
        )

        assert RunJob.read(tmp_path / "job.json").lists == ""


class TestTheReport:
    def test_it_survives_the_trip_through_its_file(self, tmp_path):
        report = RunReport(
            results=[
                ShotResult("auto-flip", "docs/a.png", 1200, 960, 700),
                ShotResult("auto-flip", "docs/b.png", error="TimeoutError()"),
            ],
            fatal="",
        )
        report.write(tmp_path / "report.json")

        assert RunReport.read(tmp_path / "report.json") == report

    def test_failed_lists_only_the_pictures_with_an_error(self):
        ok = ShotResult("g", "a.png", 1, 1, 1)
        bad = ShotResult("g", "b.png", error="over budget")

        assert RunReport(results=[ok, bad]).failed == [bad]
