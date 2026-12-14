"""Tests for re-running the pipeline's review gate on the head (:class:`GateRerun`)."""

from __future__ import annotations

from review_gate.rounds.rerun import GateRerun

HEAD = "a" * 40


class FakeRuns:
    def __init__(self, *statuses: str, jobs=None) -> None:
        self.statuses = list(statuses)
        self.jobs = (
            jobs
            if jobs is not None
            else [
                {"id": 1, "name": "Tests / Tests (ubuntu-latest, py3.13)"},
                {"id": 2, "name": "Review / Review gate"},
            ]
        )
        self.reran: list[int] = []
        self.head = HEAD

    def pipeline_runs(self, workflow, head):
        if not self.statuses:
            return []
        status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        return [{"id": 99, "status": status}]

    def run_jobs(self, run_id):
        return self.jobs

    def rerun_job(self, job_id):
        self.reran.append(job_id)

    def pull(self):
        return {"head": {"sha": self.head}}


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


class TestGateRerun:
    def test_the_gate_job_of_a_finished_run_is_rerun(self):
        runs = FakeRuns("completed")
        assert GateRerun(runs, "pr-pipeline.yml").rerun(HEAD) == (
            "re-ran Review / Review gate of run 99"
        )
        assert runs.reran == [2]

    def test_a_running_pipeline_is_waited_for(self):
        runs, clock = FakeRuns("in_progress", "in_progress", "completed"), FakeClock()
        GateRerun(runs, "pr-pipeline.yml", sleep=clock.sleep, clock=clock).rerun(HEAD)
        assert runs.reran == [2] and clock.now == 2 * GateRerun.POLL

    def test_a_pipeline_that_never_finishes_is_left_alone(self):
        runs, clock = FakeRuns("in_progress"), FakeClock()
        text = GateRerun(runs, "pr-pipeline.yml", sleep=clock.sleep, clock=clock).rerun(
            HEAD
        )
        assert "still running" in text and runs.reran == []

    def test_no_run_on_the_head_is_said(self):
        assert "no pr-pipeline.yml run" in GateRerun(
            FakeRuns(), "pr-pipeline.yml"
        ).rerun(HEAD)

    def test_the_label_reruns_only_auto_merge_of_a_finished_run(self):
        jobs = [
            {"id": 2, "name": "Review / Review gate"},
            {"id": 3, "name": "Auto-merge"},
        ]
        runs = FakeRuns("completed", jobs=jobs)
        GateRerun(runs, "pr-pipeline.yml", GateRerun.MERGE_JOB, wait=0).rerun(HEAD)
        assert runs.reran == [3]

    def test_the_label_leaves_a_running_pipeline_to_read_it(self):
        runs, clock = FakeRuns("in_progress"), FakeClock()
        rerun = GateRerun(
            runs, "pr-pipeline.yml", GateRerun.MERGE_JOB, wait=0, sleep=clock.sleep
        )
        assert "left to finish" in rerun.rerun(HEAD)
        assert runs.reran == [] and clock.now == 0

    def test_a_job_without_an_id_is_not_rerun(self):
        runs = FakeRuns("completed", jobs=[{"name": "Review / Review gate"}])
        text = GateRerun(runs, "pr-pipeline.yml").rerun(HEAD)
        assert runs.reran == [] and "has no 'Review gate' job" in text


class TestAMovedHead:
    def test_an_older_heads_run_is_never_rerun(self):
        runs = FakeRuns("completed")
        runs.head = "b" * 40
        text = GateRerun(runs, "pr-pipeline.yml").rerun(HEAD)
        assert runs.reran == [] and "moved on to bbbbbbb" in text
