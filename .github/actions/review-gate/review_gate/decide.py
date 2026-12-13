"""The shared PR review's one verdict (:class:`ReviewVerdict`), from its three jobs' results.

``python -m review_gate.decide`` (the "Review verdict" job of ``reusable-pr-review.yml``) reads
``BODY`` (the PR-description job's result), ``GATE`` and ``SOURCE`` (the review gate's
outputs) and ``CLAUDE`` (the Claude review's verdict), and writes ``verdict`` and ``source`` to
``$GITHUB_OUTPUT``: APPROVE only when the PR description is complete AND the chain approved,
the Claude review's own APPROVE counting when the chain reached ``claude``.

Pure, apart from the entry point: stdlib only.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

from review_gate.outcome import APPROVE, BLOCKING


@dataclass(frozen=True)
class ReviewVerdict:
    """The results the verdict is made of."""

    body: str
    gate: str
    source: str
    claude: str

    def decide(self) -> tuple[str, str]:
        """Return ``(verdict, source)``."""
        if self.body != "success":
            return BLOCKING, "pr-body"
        if self.gate == APPROVE:
            return APPROVE, self.source
        if self.source == "claude" and self.claude == APPROVE:
            return APPROVE, "claude"
        return BLOCKING, self.source or "none"

    @classmethod
    def from_environment(cls, environ: Mapping[str, str]) -> ReviewVerdict:
        """Read the results the job passes in."""
        return cls(
            *(environ.get(name, "") for name in ("BODY", "GATE", "SOURCE", "CLAUDE"))
        )


def main() -> int:
    """Write the verdict and its source as the job's outputs."""
    verdict, source = ReviewVerdict.from_environment(os.environ).decide()
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"verdict={verdict}\nsource={source}\n")
    print(f"Review verdict: {verdict} ({source})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
