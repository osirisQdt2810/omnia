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
