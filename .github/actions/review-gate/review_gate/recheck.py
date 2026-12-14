"""The review threads read again right before a merge (:class:`ThreadRecheck`).

The gate reads the threads once; the merge job runs minutes later. A Critical/Major thread
reopened (or raised) in between must still stop the merge, so the PR pipeline's Auto-merge
runs ``python -m review_gate.recheck`` (``REPO``, ``PR``, ``GH_TOKEN``) first when the verdict
came from an entry that reads threads (``cubic``, ``coderabbit``, ``gemini``, ``groq``,
``openrouter``): it exits 1, listing them, while a CodeRabbit, Cubic or model thread labelled
Critical or Major is unresolved. People's threads are never counted, nor a Cubic or model
thread whose newest adjudication or confirmation (the gate keeps it current) cleared it.

Pure, apart from the entry point: stdlib only.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from typing import Any

from review_gate.adjudication.verdict import Adjudication
from review_gate.findings.finding import Finding
from review_gate.pull_request import PullRequestApi
from review_gate.sources.hosted.coderabbit.thread import ReviewThread
from review_gate.sources.threads import SourceThreads


class ThreadRecheck:
    """The PR's review threads, read for the ones that still block."""

    def __init__(self, nodes: Sequence[dict[str, Any]]) -> None:
        self._nodes = nodes

    def blocking(self) -> list[Finding]:
        """The unresolved Critical/Major threads of CodeRabbit, Cubic and the model
        sources."""
        found = [f for f in (ReviewThread(n).blocking() for n in self._nodes) if f]
        for thread in SourceThreads.read(self._nodes):
            finding = thread.blocking()
            verdict = Adjudication.latest(thread.replies)
            if finding and not (verdict is not None and verdict.clears):
                found.append(finding)
        return found


def main() -> int:
    """Exit 1 while a blocking thread is open on the PR the environment names."""
    api = PullRequestApi(os.environ["REPO"], int(os.environ["PR"]))
    blocking = ThreadRecheck(api.review_threads()).blocking()
    if not blocking:
        print("No unresolved Critical/Major review thread: the merge may go ahead.")
        return 0
    print(f"::error::{len(blocking)} unresolved Critical/Major review thread(s):")
    for finding in blocking:
        print(finding.render())
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
