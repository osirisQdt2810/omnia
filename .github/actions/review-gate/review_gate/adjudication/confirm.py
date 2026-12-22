"""A Critical/Major finding confirmed by a second provider before it blocks (:class:`CrossCheck`).

Each Critical/Major finding that passed the evidence check is shown to another provider of the
chain (never the one that raised it) with the same question an adjudication asks: is this a
real defect in the current code (:class:`Confirmer`)? Confirmed, it keeps its severity. Not
confirmed, it is posted as Minor (so it goes to the Tech debt issue, not the merge gate) with a
note naming the provider and its reason. When no second provider can answer (no key, a quota),
it keeps its severity: the check fails safe.

Each dispute carries a key (a hash of the file, the code around the finding and its words,
never its line number), so a caller that persists the verdict, as Cubic does for a summary-only
finding with no thread to reply on, reads it back on a rerun instead of asking again.
"""

from __future__ import annotations

import dataclasses
import hashlib
from collections.abc import Sequence

from review_gate.adjudication.adjudicator import (
    Adjudicator,
    Dispute,
    NoAdjudicatorError,
)
from review_gate.findings.files import HeadFiles
from review_gate.findings.finding import RawFinding

BLOCKING = ("Critical", "Major")


class Confirmer(Adjudicator):
    """The adjudicator's question, asked before a finding is posted (no reply yet)."""

    SYSTEM = (
        "You are an independent senior code reviewer double-checking another automated"
        " reviewer, which flagged a Critical or Major defect in a pull request. Free"
        " reviewers often report false positives: code they misread, problems already"
        " handled nearby, versions or symbols they wrongly call missing. Read the finding"
        " and the current code, and decide whether it describes a real defect in the"
        ' current code. Answer "valid" only when you are confident it is a real defect;'
        ' otherwise answer "invalid". Reply with strict JSON only, no prose:'
        ' {"verdict": "valid" or "invalid", "reason": "one or two sentences"}.'
    )
    ASKS_REPLY = False
    CONFIRMS = True


class CrossCheck:
    """Confirms the blocking findings of one review with another provider."""

    #: Lines of code shown either side of the finding.
    AROUND = 20

    def __init__(self, confirmer: Confirmer, files: HeadFiles, head: str) -> None:
        self._confirmer = confirmer
        self._files = files
        self._head = head

    def screen(
        self, findings: Sequence[RawFinding], raiser: str
    ) -> tuple[list[RawFinding], int]:
        """The findings, those a second provider did not confirm downgraded to Minor;
        and how many were downgraded."""
        kept: list[RawFinding] = []
        unconfirmed = 0
        for finding in findings:
            if finding.severity not in BLOCKING:
                kept.append(finding)
                continue
            try:
                verdict = self._confirmer.adjudicate(self.dispute(finding, raiser))
            except NoAdjudicatorError as error:
                print(
                    f"::notice::{finding.path}:{finding.line} not cross-checked: {error}"
                )
                kept.append(finding)
                continue
            if verdict.clears:
                unconfirmed += 1
                note = (
                    f"\n\n_Posted as Minor: raised as {finding.severity}, but"
                    f" `{verdict.provider}` did not confirm it: {verdict.reason}_"
                )
                finding = dataclasses.replace(
                    finding, severity="Minor", body=finding.body + note
                )
            kept.append(finding)
        return kept, unconfirmed

    def dispute(self, finding: RawFinding, raiser: str) -> Dispute:
        """What the confirmer is shown about ``finding``, keyed on its file, the code around
        it and its words (line numbers stay out: code that only moved is the same code).
        """
        window = self._files.window(finding.path, finding.line, self.AROUND)
        code = "\n".join(f"{n:5} {text}" for n, text in window) or "(not readable)"
        text = f"**{finding.title}**\n\n{finding.body}\n\nQuoted code:\n{finding.quote}"
        plain = "\n".join(line for _, line in window)
        key = hashlib.sha256(
            "\0".join((finding.path, plain, text)).encode("utf-8")
        ).hexdigest()[:16]
        return Dispute(
            raiser,
            finding.severity,
            finding.path,
            finding.line,
            text,
            "",
            code,
            self._head,
            key,
            readable=bool(window),
        )
