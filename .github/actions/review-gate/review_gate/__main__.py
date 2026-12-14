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

from review_gate.adjudication.adjudicator import Adjudicator
from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.confirm import Confirmer
from review_gate.chain import ReviewChain, Reviewer
from review_gate.pull_request import ApiError, PullRequestApi
from review_gate.rounds.route import REVIEW, RoundRouter
from review_gate.sources.base import ReviewSource, SourceContext
from review_gate.sources.models.base import LlmSettings, ModelSource
from review_gate.sources.models.coverage import ReviewCoverage
from review_gate.sources.registry import REGISTRY
from review_gate.verdict.outcome import BLOCKING, Outcome
from review_gate.verdict.report import GateReport


class GateRun:
    """One run of the gate, configured from the environment."""

    def __init__(self, environ: Mapping[str, str]) -> None:
        self._env = environ
        self.head = environ["HEAD_SHA"]
        self.api = PullRequestApi(environ["REPO"], int(environ["PR"]))
        self.chain = ReviewChain(environ.get("REVIEW_CHAIN", ""))

    def source(self, name: str, context: SourceContext | None = None) -> ReviewSource:
        """The registered source ``name``, built for this run (``KeyError`` when unknown)."""
        built = REGISTRY.build(name, context or self.context()[0])
        if built is None:
            raise KeyError(name)
        return built

    def poller(self) -> ReviewSource:
        """Return the ``coderabbit`` entry, with the configured timings."""
        return self.source("coderabbit")

    def run(self) -> int:
        """Run the chain, publish the verdict; return the exit code (always 0)."""
        context, models = self.context(self._fresh_since())
        reviewers: dict[str, Reviewer] = {}
        for entry in self.chain.entries:
            if entry in models:
                reviewers[entry] = models[entry]
            elif REGISTRY.get(entry) is not None:
                reviewers[entry] = self.source(entry, context)
            elif entry:
                reviewers[entry] = self._unknown(entry)
        result = self.chain.run(reviewers, relay=REGISTRY.relay())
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

    def context(
        self, fresh_since: str = ""
    ) -> tuple[SourceContext, dict[str, ModelSource]]:
        """What every source of this run is built with, and the model entries (sharing one
        coverage), whose judges (the audit of resolved findings, the cross-check of new
        ones) are the chain's model entries in chain order."""
        settings = LlmSettings.from_environment(self._env)
        settings = dataclasses.replace(settings, fresh_since=fresh_since)
        context = SourceContext(
            self.api, self.head, self._env, settings, ReviewCoverage()
        )
        models: dict[str, ModelSource] = {
            name: cls.build(context) for name, cls in REGISTRY.kind(ModelSource).items()
        }
        judges = [models[entry] for entry in self.chain.entries if entry in models]
        context.audit = ResolutionAudit(self.api, self.head, Adjudicator(judges))
        context.confirmer = Confirmer(judges)
        for model in models.values():
            model.audit = context.audit
            model.confirmer = context.confirmer
        return context, models

    def models(
        self, fresh_since: str = ""
    ) -> tuple[dict[str, ModelSource], ResolutionAudit]:
        """The model entries and the audit of resolved findings (the comment rounds')."""
        context, models = self.context(fresh_since)
        return models, context.audit

    @staticmethod
    def _unknown(entry: str) -> Reviewer:
        """A loud fall-through for an id no source registers."""
        known = ", ".join(REGISTRY.ids())
        why = (
            f"**unknown reviewer** {entry!r}: no source registers this id"
            f" (registered: {known})"
        )
        print(f"::error::REVIEW_CHAIN: {why}")
        return lambda: Outcome.fall_through(why)

    def _fresh_since(self) -> str:
        """When a trusted ``/review`` comment last asked for a fresh model review."""
        try:
            return RoundRouter.latest(self.api.issue_comments(), REVIEW)
        except ApiError as error:
            print(f"::warning::could not read the PR's comments: {error}")
            return ""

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
