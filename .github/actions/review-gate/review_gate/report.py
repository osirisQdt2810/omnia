"""The gate's verdict as Markdown (:class:`GateReport`): the PR comment and the job summary.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from review_gate.chain import GateResult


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
        if result.outcome.summary:
            lines += ["", f"**Open findings:** {result.outcome.summary}."]
        findings = result.outcome.findings
        if findings:
            lines += ["", "### Critical / Major findings", ""]
            if not any(f.commit and self._head.startswith(f.commit) for f in findings):
                lines += [
                    "None of these was raised on this head: they come from earlier reviews"
                    " and are still open.",
                    "",
                ]
            lines += [finding.render() for finding in findings]
        if result.outcome.notes:
            lines += [
                "",
                "### Not blocking: listed in CodeRabbit's review body with no severity",
                "",
                "These go to the Tech debt issue after the merge unless fixed here.",
                "",
            ]
            lines += [note.render() for note in result.outcome.notes]
        lines += ["", "<details><summary>Chain</summary>", ""]
        for entry, outcome in result.trail:
            answer = outcome.verdict or "fell through"
            lines.append(f"- `{entry}`: {answer} ({outcome.reason})")
        lines += ["", "</details>"]
        return "\n".join(lines) + "\n"
