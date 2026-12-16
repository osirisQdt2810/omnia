"""The review chain (:class:`ReviewChain`): reviewers tried in order until one decides.

The chain is the repo variable ``REVIEW_CHAIN``, a comma list such as
``cubic,coderabbit,openrouter,groq,gemini,off`` (the default). Each id resolves to a
registered source class (``review_gate.sources``); an id none registers falls through,
loudly named in the report:

- ``cubic``: Cubic's review of this head, requested on demand (``@cubic-dev-ai review this
  pull request``) and awaited for 15 minutes; its Critical/Major findings block once
  verified and confirmed by a second provider, and keep blocking when no second provider can
  answer (fail safe); it falls through when Cubic does not answer, unless an earlier Cubic
  Critical/Major finding is still open (or cannot be checked): then it blocks;
- ``claude``: the Claude review jobs decide (DEFERRED); they run only when the chain names
  ``claude``, the only switch for them;
- ``coderabbit``: CodeRabbit's review of this head. BLOCKING when it skipped the head (a
  config problem) or when a thread it opened labelled Critical or Major is still open;
  APPROVE once it reviewed the head and none is. It falls through only when CodeRabbit is
  unavailable (a rate/usage-limit notice, an API error, no review in 8 minutes, or 12 once it
  started), never because of findings;
- ``gemini``, ``groq``, ``openrouter``: a free model reviews the head and posts ONE PR review
  with inline comments (``review_gate.sources.models``). BLOCKING while a model thread labelled Critical
  or Major is unresolved, APPROVE once none is; it falls through when the source cannot review
  (no key, a 429 or quota error, a 5xx, a timeout, malformed output after a retry), never
  because of findings. A resolved Critical/Major model thread still blocks unless a later
  commit changed its lines or another model entry, as adjudicator, says it is not a defect
  (``review_gate.adjudication``). When it stops part-way (its request cap, time budget or quota), the
  files it left go to the next model entries of the chain (the ``relay``), and their
  decisions are merged (:meth:`Outcome.merge`); files still left after the last of them make
  the result a partial review (:attr:`GateResult.partial`), reported as such but not
  blocking;
- ``off``: APPROVE, no review.

An unknown or empty entry falls through. When every entry falls through the gate is BLOCKING
(fails closed), with the source ``none``.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass

from review_gate.verdict.outcome import BLOCKING, Outcome

Reviewer = Callable[[], Outcome]


@dataclass(frozen=True)
class GateResult:
    """The gate's verdict, the entry that decided it, and what every tried entry answered."""

    verdict: str
    source: str
    outcome: Outcome
    #: ``(entry, outcome)`` for every entry tried, in order.
    trail: tuple[tuple[str, Outcome], ...]

    @property
    def partial(self) -> bool:
        """Whether the decision left files no reviewer covered."""
        return bool(self.outcome.left)


class ReviewChain:
    """An ordered list of reviewer names, run against the reviewers available."""

    DEFAULT = "cubic,coderabbit,openrouter,groq,gemini,off"

    def __init__(self, text: str) -> None:
        self.entries = [
            entry.strip().lower() for entry in (text or self.DEFAULT).split(",")
        ]

    def names(self, entry: str) -> bool:
        """Whether ``entry`` is a whole entry of the chain (``not-claude`` does not name claude)."""
        return entry.strip().lower() in self.entries

    @staticmethod
    def builtin() -> dict[str, Reviewer]:
        """Return the reviewers that need nothing from GitHub: ``claude`` and ``off``."""
        from review_gate.sources.hosted.claude import ClaudeSource
        from review_gate.sources.off import OffSource

        return {"claude": ClaudeSource(), "off": OffSource()}

    def run(
        self, reviewers: Mapping[str, Reviewer], relay: Collection[str] = ()
    ) -> GateResult:
        """Try each entry in order; return the first decision, or BLOCKING when none decided.

        A decision from a ``relay`` entry that left files (:attr:`Outcome.left`) is held: the
        next ``relay`` entries review those files and their decisions are merged in; the first
        entry outside the relay ends the handoff, and the held decision is the result.
        """
        trail: list[tuple[str, Outcome]] = []
        held: Outcome | None = None
        sources: list[str] = []
        for entry in self.entries:
            if held is not None and entry not in relay:
                break
            reviewer = reviewers.get(entry)
            if reviewer is None:
                outcome = Outcome.fall_through(f"unknown chain entry {entry!r}")
            else:
                outcome = reviewer()
            trail.append((entry or "(empty)", outcome))
            if not outcome.decided:
                continue
            held = outcome if held is None else held.merge(outcome)
            sources.append(entry)
            if not (outcome.left and entry in relay):
                break
        if held is None:
            last = Outcome(BLOCKING, "no entry of the review chain could decide")
            return GateResult(BLOCKING, "none", last, tuple(trail))
        assert held.verdict is not None
        return GateResult(held.verdict, "+".join(sources), held, tuple(trail))


def main() -> int:
    """Print ``claude=true|false`` for ``$GITHUB_OUTPUT``: whether ``REVIEW_CHAIN`` names claude."""
    import os

    chain = ReviewChain(os.environ.get("REVIEW_CHAIN", ""))
    print(f"claude={'true' if chain.names('claude') else 'false'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
