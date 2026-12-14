"""The gate's verdict as Markdown (:class:`GateReport`): the PR comment and the job summary.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from review_gate.chain import GateResult
from review_gate.verdict.outcome import APPROVE


class GateReport:
    """One run's result, rendered for the PR comment and ``$GITHUB_STEP_SUMMARY``."""

    #: The most unreviewed files listed by name.
    LISTED = 50

    def __init__(self, result: GateResult, head: str, chain: list[str]) -> None:
        self._result = result
        self._head = head
        self._chain = chain

    def sources(self) -> str:
        """The entries that decided and every model source whose findings are on the PR,
        ``+``-joined (``openrouter+groq``): a finding one source raised on an earlier head
        names it even when another entry decided this run."""
        names = [*self._result.source.split("+"), *self._result.outcome.sources]
        return "+".join(dict.fromkeys(name for name in names if name))

    def markdown(self) -> str:
        """Return the report: verdict, source, why, the findings and the chain's trail."""
        result = self._result
        verdict = result.verdict
        if result.partial and verdict == APPROVE:
            verdict = f"{APPROVE} (partial review)"
        lines = [
            "## Review gate",
            "",
            f"**Verdict:** {verdict} · **Source:** `{self.sources()}`"
            f" · head `{self._head[:7]}` · chain `{','.join(self._chain)}`",
            "",
            result.outcome.reason,
        ]
        if result.outcome.coverage:
            lines += ["", f"**Coverage:** {result.outcome.coverage}."]
        if result.outcome.summary:
            lines += ["", f"**Open findings:** {result.outcome.summary}."]
        findings = result.outcome.findings
        if findings:
            lines += ["", "### Critical / Major findings", ""]
            if not any(f.commit and self._head.startswith(f.commit) for f in findings):
                lines += [
                    "None of these was raised on this head: they come from earlier reviews"
                    " and still block.",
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
        if result.partial:
            left = result.outcome.left
            lines += [
                "",
                f"### Not reviewed ({len(left)} file(s))",
                "",
                "No model reviewer of the chain could cover these files (request caps, time"
                " budgets or quotas ran out), so nobody has reviewed them. The verdict does"
                " not block on them; review them by hand, or push again: the next head's"
                " review includes them.",
                "",
            ]
            lines += [f"- `{path}`" for path in left[: self.LISTED]]
            if len(left) > self.LISTED:
                lines.append(f"- … and {len(left) - self.LISTED} more")
        if result.outcome.precision:
            lines += ["", f"**Precision (this PR):** {result.outcome.precision}."]
        lines += ["", "<details><summary>Chain</summary>", ""]
        for entry, outcome in result.trail:
            answer = outcome.verdict or "fell through"
            lines.append(f"- `{entry}`: {answer} ({outcome.reason})")
        lines += ["", "</details>"]
        return "\n".join(lines) + "\n"
