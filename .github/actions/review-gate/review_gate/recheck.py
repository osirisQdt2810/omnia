"""The review threads read again right before a merge (:class:`ThreadRecheck`).

The gate reads the threads once; the merge job runs minutes later. A Critical/Major thread
reopened (or raised) in between must still stop the merge, so the PR pipeline's Auto-merge
runs ``python -m review_gate.recheck`` (``REPO``, ``PR``, ``GH_TOKEN``) first when the verdict
came from an entry that reads threads (``coderabbit``, ``gemini``, ``groq``, ``openrouter``):
it exits 1, listing them, while a CodeRabbit or model thread labelled Critical or Major is
unresolved. Cubic's and people's threads are never counted, nor a model thread an adjudicator
ruled ``invalid`` on the head (``HEAD_SHA``) when the bot could not resolve it.

Pure, apart from the entry point: stdlib only.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from typing import Any

from review_gate.coderabbit.thread import ReviewThread
from review_gate.llm.adjudication.verdict import Adjudication
from review_gate.llm.thread import LlmThread
from review_gate.outcome import Finding
from review_gate.pull_request import PullRequestApi


class ThreadRecheck:
    """The PR's review threads, read for the ones that still block."""

    def __init__(self, nodes: Sequence[dict[str, Any]], head: str = "") -> None:
        self._nodes = nodes
        self._head = head

    def blocking(self) -> list[Finding]:
        """The unresolved Critical/Major threads of CodeRabbit and the model sources."""
        found = []
        for node in self._nodes:
            model = LlmThread(node)
            finding = ReviewThread(node).blocking() or model.blocking()
            verdict = Adjudication.posted(model.replies, self._head)
            if verdict is not None and verdict.clears:
                continue
            if finding:
                found.append(finding)
        return found


def main() -> int:
    """Exit 1 while a blocking thread is open on the PR the environment names."""
    api = PullRequestApi(os.environ["REPO"], int(os.environ["PR"]))
    head = os.environ.get("HEAD_SHA", "")
    blocking = ThreadRecheck(api.review_threads(), head).blocking()
    if not blocking:
        print("No unresolved Critical/Major review thread: the merge may go ahead.")
        return 0
    print(f"::error::{len(blocking)} unresolved Critical/Major review thread(s):")
    for finding in blocking:
        print(finding.render())
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
