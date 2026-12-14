"""One job of the PR pipeline's run on the head, re-run (:class:`GateRerun`).

The newest ``pull_request`` run of the caller's pipeline on the head is found; while it is
still running it is waited for (up to ``wait`` seconds), then the job is re-run, which re-runs
the jobs that need it. After a comment it is the review gate (then the verdict and
Auto-merge): the gate reads the threads and the verdicts afresh, so a cleared finding lets the
merge go ahead without a new push. After the ``automerge`` label it is Auto-merge alone, and a
run still going is left to read the label itself at merge time. The PR's head is read again
right before the re-run: a run of a head the PR has moved on from is never re-run (its new
attempt would cancel the new head's run in the pipeline's concurrency group).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, Protocol

Item = dict[str, Any]


class RunApi(Protocol):
    """The Actions endpoints the re-run needs; each may raise ``ApiError``."""

    def pipeline_runs(self, workflow: str, head: str) -> list[Item]: ...

    def run_jobs(self, run_id: int) -> list[Item]: ...

    def rerun_job(self, job_id: int) -> None: ...

    def pull(self) -> Item: ...


class GateRerun:
    """Re-runs the review gate job of the pipeline run on one head."""

    #: The gate job's name ends with this (``Review / Review gate`` in a caller).
    JOB = "Review gate"
    MERGE_JOB = "Auto-merge"
    WAIT = 25 * 60
    POLL = 30

    def __init__(
        self,
        api: RunApi,
        workflow: str,
        job: str = JOB,
        wait: float = WAIT,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._api = api
        self._workflow = workflow
        self._job = job
        self._wait = wait
        self._sleep = sleep
        self._clock = clock

    def rerun(self, head: str) -> str:
        """Re-run the job on ``head``; return what was done (or why not)."""
        deadline = self._clock() + self._wait
        while True:
            runs = self._api.pipeline_runs(self._workflow, head)
            if not runs:
                return f"no {self._workflow} run on {head[:7]}: push to start one"
            run = runs[0]
            if run.get("status") == "completed":
                break
            if self._clock() >= deadline:
                return f"run {run.get('id')} is still running: it is left to finish"
            self._sleep(self.POLL)
        run_id = run.get("id")
        if not run_id:
            return f"the newest {self._workflow} run on {head[:7]} has no id"
        for job in self._api.run_jobs(run_id):
            name = job.get("name") or ""
            if name.endswith(self._job) and job.get("id"):
                # A re-run attempt rejoins the pipeline's concurrency group as its original
                # event (a push), so re-running an older head's run would cancel the newer
                # head's run: the head is read again as the very last step before it.
                current = (self._api.pull().get("head") or {}).get("sha") or ""
                if current != head:
                    return f"the PR moved on to {current[:7]}: {head[:7]}'s run is left alone"
                self._api.rerun_job(job["id"])
                return f"re-ran {name} of run {run_id}"
        return f"run {run_id} has no {self._job!r} job"
