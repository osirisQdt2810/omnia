"""The review threads read again right before a merge (:class:`ThreadRecheck`).

The gate reads the threads once; the merge job runs minutes later. A Critical/Major thread
reopened (or raised) in between must still stop the merge, so the PR pipeline's Auto-merge
runs ``python -m review_gate.recheck`` (``REPO``, ``PR``, ``HEAD_SHA``, ``GH_TOKEN``) first when the verdict
came from an entry that reads threads (``cubic``, ``coderabbit``, ``gemini``, ``groq``,
``openrouter``): it exits 1, listing them, while a CodeRabbit, Cubic or model thread labelled
Critical or Major is unresolved. People's threads are never counted, nor a Cubic or model
thread cleared by an adjudication or confirmation posted for its code and replies as they are
at the head (a stale verdict, for code that changed since, never clears).

Pure, apart from the entry point: stdlib only.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from typing import Any

from review_gate.adjudication.adjudicator import Adjudicator
from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.verdict import Adjudication
from review_gate.findings.finding import Finding
from review_gate.findings.thread import SourceThread
from review_gate.pull_request import PullRequestApi
from review_gate.sources.hosted.coderabbit.thread import ReviewThread
from review_gate.sources.threads import SourceThreads


class ThreadRecheck:
    """The PR's review threads, read for the ones that still block."""

    def __init__(
        self,
        nodes: Sequence[dict[str, Any]],
        key: Callable[[SourceThread], str] | None = None,
        fixed: Callable[[SourceThread], bool] | None = None,
    ) -> None:
        self._nodes = nodes
        #: The thread's current dispute key (its code at the head and its replies): only a
        #: verdict posted for that key clears an open thread; without it, none does.
        self._key = key
        #: Whether the thread's flagged code changed since (outdated, file gone, compare).
        self._fixed = fixed

    def blocking(self) -> list[Finding]:
        """The unresolved Critical/Major threads of CodeRabbit, Cubic and the model
        sources."""
        found = [f for f in (ReviewThread(n).blocking() for n in self._nodes) if f]
        for thread in SourceThreads.read(self._nodes):
            finding = thread.blocking()
            if finding and not self._cleared(thread):
                found.append(finding)
        return found

    def _cleared(self, thread: SourceThread) -> bool:
        """Whether its code changed since, or a verdict for the thread's current code and
        replies cleared it."""
        if self._fixed is not None and self._fixed(thread):
            return True
        if self._key is None:
            return False
        key = self._key(thread)
        return any(
            verdict is not None and verdict.clears
            for verdict in (
                Adjudication.posted(thread.replies, key),
                Adjudication.posted(thread.replies, key, confirmation=True),
            )
        )


def main() -> int:
    """Exit 1 while a blocking thread is open on the PR the environment names."""
    api = PullRequestApi(os.environ["REPO"], int(os.environ["PR"]))
    audit = ResolutionAudit(api, os.environ["HEAD_SHA"], Adjudicator([]))
    blocking = ThreadRecheck(api.review_threads(), audit.key, audit.fixed).blocking()
    if not blocking:
        print("No unresolved Critical/Major review thread: the merge may go ahead.")
        return 0
    print(f"::error::{len(blocking)} unresolved Critical/Major review thread(s):")
    for finding in blocking:
        print(finding.render())
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
