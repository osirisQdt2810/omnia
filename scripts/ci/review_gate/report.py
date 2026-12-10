"""The gate's verdict as Markdown (:class:`GateReport`): the PR comment and the job summary.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from scripts.ci.review_gate.chain import GateResult


class GateReport:
    """One run's result, rendered for the PR comment and ``$GITHUB_STEP_SUMMARY``."""

    def __init__(self, result: GateResult, head: str, chain: list[str]) -> None:
        self._result = result
        self._head = head
        self._chain = chain

    def markdown(self) -> str:
        """Return the report: verdict, source, why, the findings and the chain's trail."""
        result = self._result
        lines = [
            "## Review gate",
            "",
            f"**Verdict:** {result.verdict} · **Source:** `{result.source}`"
            f" · head `{self._head[:7]}` · chain `{','.join(self._chain)}`",
            "",
            result.outcome.reason,
        ]
        if result.outcome.findings:
            lines += ["", "### Critical / Major / Minor findings", ""]
            lines += [finding.render() for finding in result.outcome.findings]
        lines += ["", "<details><summary>Chain</summary>", ""]
        for entry, outcome in result.trail:
            answer = outcome.verdict or "fell through"
            lines.append(f"- `{entry}`: {answer} ({outcome.reason})")
        lines += ["", "</details>"]
        return "\n".join(lines) + "\n"
