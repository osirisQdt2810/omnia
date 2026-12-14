"""Run one comment- or label-started review round (``python -m review_gate.rounds``).

Reads the event (``GITHUB_EVENT_NAME``, ``GITHUB_EVENT_PATH``), ``REPO``, ``GH_TOKEN``,
``REVIEW_CHAIN``, ``REVIEW_MODELS``, the ``*_API_KEY`` secrets and ``PIPELINE_WORKFLOW`` (the
caller's pipeline file, ``pr-pipeline.yml`` by default). A routed event (:class:`RoundRouter`)
on an open, non-draft PR is acted on for the PR's current head: the threads it asks about are
adjudicated and resolved or reopened (:class:`ThreadRuling`), and the pipeline's review gate is
re-run (:class:`GateRerun`) when that changed something, or always for a command. The
``automerge`` label re-runs only the pipeline's Auto-merge job, and only once that run has
finished. Exits 0: a round that cannot run only warns.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Mapping

from review_gate.__main__ import GateRun
from review_gate.llm.thread import LlmThread
from review_gate.pull_request import ApiError, PullRequestApi
from review_gate.rounds.rerun import GateRerun
from review_gate.rounds.route import ADJUDICATE, IGNORE, MERGE, REPLIES, RoundRouter
from review_gate.rounds.ruling import ThreadRuling


class RoundRun:
    """One comment event, routed and acted on."""

    def __init__(self, environ: Mapping[str, str]) -> None:
        self._env = environ

    def run(self) -> int:
        """Route the event and act on it; return the exit code (always 0)."""
        with open(self._env["GITHUB_EVENT_PATH"], encoding="utf-8") as handle:
            payload = json.load(handle)
        route = RoundRouter.route(self._env.get("GITHUB_EVENT_NAME", ""), payload)
        if route.action == IGNORE:
            print(f"Nothing to do: {route.why}.")
            return 0
        api = PullRequestApi(self._env["REPO"], route.pr)
        try:
            self.act(api, route.action, route.comment_id)
        except ApiError as error:
            print(f"::warning::the review round stopped: {error}")
        return 0

    def act(self, api: PullRequestApi, action: str, comment_id: int) -> None:
        """Adjudicate what ``action`` asks about on the PR's head, then re-run the gate."""
        pull = api.pull()
        if pull.get("state") != "open" or pull.get("draft"):
            print("The PR is closed or a draft: nothing to do.")
            return
        head = pull["head"]["sha"]
        workflow = self._env.get("PIPELINE_WORKFLOW") or "pr-pipeline.yml"
        if action == MERGE:
            rerun = GateRerun(api, workflow, GateRerun.MERGE_JOB, wait=0)
            print(rerun.rerun(head))
            return
        if action != REPLIES:
            try:
                api.react(comment_id, "eyes")
            except ApiError as error:
                print(f"::warning::could not acknowledge the command: {error}")
        gate = GateRun({**self._env, "HEAD_SHA": head, "PR": str(api.number)})
        _, audit = gate.models()
        ruling = ThreadRuling(api, audit)
        threads = [LlmThread(node) for node in api.review_threads()]
        if action == REPLIES:
            targets = ruling.pending(threads)
        elif action == ADJUDICATE:
            targets = ruling.unfixed(threads)
        else:
            targets = []
        ruled = ruling.apply(targets)
        for line in ruled:
            print(line)
        if action == REPLIES and not ruled:
            print("No model thread was judged: the gate is not re-run.")
            return
        print(GateRerun(api, workflow).rerun(head))


def main() -> int:
    """Run the round for the event the environment names."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            # Line-buffered: the log shows when each step ran (a re-run waits minutes).
            reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    return RoundRun(os.environ).run()


if __name__ == "__main__":
    raise SystemExit(main())
