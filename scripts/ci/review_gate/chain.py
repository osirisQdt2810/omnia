"""The review chain (:class:`ReviewChain`): reviewers tried in order until one decides.

The chain is the repo variable ``REVIEW_CHAIN``, a comma list such as ``coderabbit,off``:

- ``claude``: the Claude review jobs decide (DEFERRED), when ``CLAUDE_REVIEW`` is not ``off``;
  when it is, the entry is unavailable and falls through;
- ``coderabbit``: CodeRabbit's review of this head. BLOCKING when it skipped the head (a
  config problem) or when a thread it opened labelled Critical, Major or Minor is still open;
  APPROVE once it reviewed the head and none is. It falls through only when CodeRabbit is
  unavailable (a rate/usage-limit notice, an API error, no review in 8 minutes, or 12 once it
  started), never because of findings;
- ``gemini``: not wired yet, always falls through;
- ``off``: APPROVE, no review.

An unknown or empty entry falls through. When every entry falls through the gate is BLOCKING
(fails closed), with the source ``none``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from scripts.ci.review_gate.outcome import APPROVE, BLOCKING, DEFERRED, Outcome

Reviewer = Callable[[], Outcome]


@dataclass(frozen=True)
class GateResult:
    """The gate's verdict, the entry that decided it, and what every tried entry answered."""

    verdict: str
    source: str
    outcome: Outcome
    #: ``(entry, outcome)`` for every entry tried, in order.
    trail: tuple[tuple[str, Outcome], ...]


class ReviewChain:
    """An ordered list of reviewer names, run against the reviewers available."""

    DEFAULT = "coderabbit,off"

    def __init__(self, text: str) -> None:
        self.entries = [
            entry.strip().lower() for entry in (text or self.DEFAULT).split(",")
        ]

    @staticmethod
    def builtin(claude_enabled: bool) -> dict[str, Reviewer]:
        """Return the reviewers that need nothing from GitHub: ``claude``, ``gemini``, ``off``."""

        def claude() -> Outcome:
            if not claude_enabled:
                return Outcome.fall_through("CLAUDE_REVIEW is off")
            return Outcome(DEFERRED, "the Claude review jobs decide")

        return {
            "claude": claude,
            "gemini": lambda: Outcome.fall_through(
                "Gemini review is not available yet"
            ),
            "off": lambda: Outcome(APPROVE, "review switched off"),
        }

    def run(self, reviewers: Mapping[str, Reviewer]) -> GateResult:
        """Try each entry in order; return the first decision, or BLOCKING when none decided."""
        trail: list[tuple[str, Outcome]] = []
        for entry in self.entries:
            reviewer = reviewers.get(entry)
            if reviewer is None:
                outcome = Outcome.fall_through(f"unknown chain entry {entry!r}")
            else:
                outcome = reviewer()
            trail.append((entry or "(empty)", outcome))
            if outcome.decided:
                assert outcome.verdict is not None
                return GateResult(outcome.verdict, entry, outcome, tuple(trail))
        last = Outcome(BLOCKING, "no entry of the review chain could decide")
        return GateResult(BLOCKING, "none", last, tuple(trail))
