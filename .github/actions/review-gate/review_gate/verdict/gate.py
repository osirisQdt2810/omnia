"""The shared PR review's one verdict (:class:`GateVerdict`), from its three jobs' results.

APPROVE only when the PR description is complete AND the chain approved, the Claude review's
own APPROVE counting when the chain reached ``claude``.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from review_gate.verdict.outcome import APPROVE, BLOCKING


@dataclass(frozen=True)
class GateVerdict:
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
    def from_environment(cls, environ: Mapping[str, str]) -> GateVerdict:
        """Read the results the job passes in."""
        return cls(
            *(environ.get(name, "") for name in ("BODY", "GATE", "SOURCE", "CLAUDE"))
        )
