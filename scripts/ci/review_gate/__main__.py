"""Run the review gate for one PR (``python -m scripts.ci.review_gate``).

Reads its inputs from the environment the workflow sets: ``REPO``, ``PR``, ``HEAD_SHA``,
``REVIEW_CHAIN`` (empty: :attr:`ReviewChain.DEFAULT`), ``CLAUDE_REVIEW`` and ``GH_TOKEN``.
Writes ``verdict`` and ``source`` to ``$GITHUB_OUTPUT``, the report to
``$GITHUB_STEP_SUMMARY``, and posts it as the PR's one gate comment. Exits 1 on BLOCKING.
"""

from __future__ import annotations

import os

from scripts.ci.review_gate.chain import ReviewChain
from scripts.ci.review_gate.coderabbit.poller import CodeRabbitPoller
from scripts.ci.review_gate.outcome import BLOCKING
from scripts.ci.review_gate.pull_request import ApiError, PullRequestApi
from scripts.ci.review_gate.report import GateReport
from scripts.console import Utf8Console


def _append(variable: str, text: str) -> None:
    path = os.environ.get(variable)
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text)


def main() -> int:
    """Run the chain, publish the verdict; return the exit code."""
    Utf8Console.enable()
    head = os.environ["HEAD_SHA"]
    api = PullRequestApi(os.environ["REPO"], int(os.environ["PR"]))
    chain = ReviewChain(os.environ.get("REVIEW_CHAIN", ""))
    # Case-insensitive, like the workflow's own `vars.CLAUDE_REVIEW != 'off'` job guards.
    claude_review = os.environ.get("CLAUDE_REVIEW", "").strip().lower()
    reviewers = ReviewChain.builtin(claude_review != "off")
    reviewers["coderabbit"] = CodeRabbitPoller(api, head)
    result = chain.run(reviewers)
    report = GateReport(result, head, chain.entries).markdown()
    print(report)
    _append("GITHUB_OUTPUT", f"verdict={result.verdict}\nsource={result.source}\n")
    _append("GITHUB_STEP_SUMMARY", report)
    try:
        api.upsert_report(report)
    except ApiError as error:
        print(f"::warning::could not post the gate comment: {error}")
    if result.verdict == BLOCKING:
        print(
            f"::error::Review gate: BLOCKING ({result.source}): {result.outcome.reason}"
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
