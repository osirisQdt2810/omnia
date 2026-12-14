"""Run the review gate for one PR head (``python -m review_gate``, from the action's folder).

Reads its inputs from the environment the action sets: ``REPO``, ``PR``, ``HEAD_SHA``,
``REVIEW_CHAIN`` (empty: :attr:`ReviewChain.DEFAULT`), ``GH_TOKEN`` (for ``gh``) and the
timings ``GATE_IDLE_MINUTES``, ``GATE_BUSY_MINUTES``, ``GATE_CAP_MINUTES``,
``GATE_POLL_SECONDS``, and for the model review sources the ``*_API_KEY`` secrets,
``REVIEW_MODELS``, ``REVIEW_HOUSE_RULES``, ``LLM_MAX_REQUESTS`` and ``LLM_MAX_MINUTES``
(:class:`LlmSettings`). Writes ``verdict`` and ``source`` to ``$GITHUB_OUTPUT`` and the report
to ``$GITHUB_STEP_SUMMARY``, and posts the report as the head's gate comment. Exits 0 even on
BLOCKING: the caller fails its job on the ``verdict`` output, so the outputs always reach it.
A partial model review (files no model entry could cover) still sets ``verdict=APPROVE``, so a
spent quota never freezes merges; the report names it ``APPROVE (partial review)`` and lists
the files.
"""

from __future__ import annotations

import dataclasses
import os
import sys
from collections.abc import Mapping

from review_gate.chain import ReviewChain
from review_gate.coderabbit.poller import CodeRabbitPoller
from review_gate.llm.adjudication.adjudicator import Adjudicator
from review_gate.llm.adjudication.audit import ResolutionAudit
from review_gate.llm.coverage import ReviewCoverage
from review_gate.llm.precision.confirm import Confirmer
from review_gate.llm.providers import SOURCES
from review_gate.llm.source import LlmReviewSource, LlmSettings
from review_gate.outcome import BLOCKING
from review_gate.pull_request import ApiError, PullRequestApi
from review_gate.report import GateReport
from review_gate.rounds.route import REVIEW, RoundRouter


class GateRun:
    """One run of the gate, configured from the environment."""

    def __init__(self, environ: Mapping[str, str]) -> None:
        self._env = environ
        self.head = environ["HEAD_SHA"]
        self.api = PullRequestApi(environ["REPO"], int(environ["PR"]))
        self.chain = ReviewChain(environ.get("REVIEW_CHAIN", ""))

    def poller(self) -> CodeRabbitPoller:
        """Return the ``coderabbit`` entry, with the configured timings."""
        return CodeRabbitPoller(
            self.api,
            self.head,
            idle=self._minutes("GATE_IDLE_MINUTES", 8),
            busy=self._minutes("GATE_BUSY_MINUTES", 20),
            cap=self._minutes("GATE_CAP_MINUTES", 21),
            interval=float(self._env.get("GATE_POLL_SECONDS") or 20),
        )

    def run(self) -> int:
        """Run the chain, publish the verdict; return the exit code (always 0)."""
        reviewers = ReviewChain.builtin()
        reviewers["coderabbit"] = self.poller()
        sources, _ = self.models(self._fresh_since())
        reviewers.update(sources)
        result = self.chain.run(reviewers, relay=SOURCES.keys())
        report = GateReport(result, self.head, self.chain.entries).markdown()
        print(report)
        self._append(
            "GITHUB_OUTPUT", f"verdict={result.verdict}\nsource={result.source}\n"
        )
        self._append("GITHUB_STEP_SUMMARY", report)
        self.api.publish_report(report, self.head)
        if result.verdict == BLOCKING:
            reason = result.outcome.reason
            print(f"::error::Review gate: BLOCKING ({result.source}): {reason}")
        elif result.partial:
            left = len(result.outcome.left)
            print(
                f"::warning::Review gate: partial review, {left} file(s) not reviewed"
            )
        return 0

    def models(
        self, fresh_since: str = ""
    ) -> tuple[dict[str, LlmReviewSource], ResolutionAudit]:
        """The model entries (sharing one coverage), the audit of resolved findings and the
        cross-check of new ones, whose judges are the chain's model entries in chain
        order."""
        settings = LlmSettings.from_environment(self._env)
        settings = dataclasses.replace(settings, fresh_since=fresh_since)
        coverage = ReviewCoverage()
        sources = {
            name: source(self.api, self.head, settings, coverage=coverage)
            for name, source in SOURCES.items()
        }
        judges = [sources[entry] for entry in self.chain.entries if entry in sources]
        audit = ResolutionAudit(self.api, self.head, Adjudicator(judges))
        confirmer = Confirmer(judges)
        for source in sources.values():
            source.audit = audit
            source.confirmer = confirmer
        return sources, audit

    def _fresh_since(self) -> str:
        """When a trusted ``/review`` comment last asked for a fresh model review."""
        try:
            return RoundRouter.latest(self.api.issue_comments(), REVIEW)
        except ApiError as error:
            print(f"::warning::could not read the PR's comments: {error}")
            return ""

    def _minutes(self, variable: str, default: float) -> float:
        return float(self._env.get(variable) or default) * 60

    def _append(self, variable: str, text: str) -> None:
        path = self._env.get(variable)
        if path:
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(text)


def main() -> int:
    """Run the gate for the PR the environment names."""
    # A non-UTF-8 console must not crash the report's "·" and "—".
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
    return GateRun(os.environ).run()


if __name__ == "__main__":
    raise SystemExit(main())
