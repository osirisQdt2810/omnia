"""CodeRabbit's verdict on one head commit, read from the PR's API snapshots.

Three questions, in order:

1. **Did CodeRabbit skip the head?** Its ``CodeRabbit`` check run on the head concluded
   ``skipped`` (unless it found "No files to review": then the head counts as reviewed), or its walkthrough says "Review skipped" or "Reviews paused" for the head: a
   configuration problem, BLOCKING at once (never a reason to merge unreviewed).
2. **Has CodeRabbit finished reviewing the head?** Its check run on the head concluded
   ``success``; where it has no check run, a review of the head (``commit_id``) with a body, or
   a walkthrough naming the head as the commit its review covered (``"coveredCommitId"``). A
   reply in a review thread is filed as an EMPTY review of the head: it reviews nothing.
3. **Is every Critical and Major finding fixed?** Each finding is a review thread
   (:class:`ReviewThread`); one still open, outdated or not, is BLOCKING; none is APPROVE.
   A finding CodeRabbit lists only in a review's body (a line outside the diff,
   :class:`ReviewBody`) has no thread to resolve: the newest review with a body decides, so
   one labelled Critical or Major blocks until a review of a later commit no longer lists it.
   A review with many comments keeps only its Critical findings inline and lists the rest in
   the body under "Major comments: N" and the like: those Majors block the same way. A body
   entry a CodeRabbit thread holds (same path and title) is that thread's, except that only
   an open Critical/Major thread stands for a Critical/Major the newest review still lists.
   CodeRabbit's current body format gives most other entries no severity at all (an "Outside
   diff" entry, or one listed as actionable with no thread): those can never block, so the
   gate shows them on the verdict as non-blocking notes (:attr:`Outcome.notes`) and the Tech
   debt issue collects them after the merge.

Until the head is reviewed there is no verdict, unless CodeRabbit is unavailable: a rate/usage
limit notice, or its check run ending in failure, cancelled or timed out. Then the gate falls
through to the chain's next entry, unless threads from an earlier review are still open: those
block, reviewed head or not.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from review_gate.findings.finding import Finding
from review_gate.sources.hosted.coderabbit.review_body import BodyFinding, ReviewBody
from review_gate.sources.hosted.coderabbit.severity import SeverityLabel
from review_gate.sources.hosted.coderabbit.tally import FindingTally
from review_gate.sources.hosted.coderabbit.thread import ReviewThread
from review_gate.verdict.outcome import APPROVE, BLOCKING, Outcome

Item = dict[str, Any]


class CodeRabbitReading:
    """CodeRabbit's output for one head commit, judged as APPROVE, BLOCKING or fall-through."""

    BOT = "coderabbitai[bot]"
    CHECK = "CodeRabbit"
    COVERED = re.compile(r'"coveredCommitId":"([0-9a-f]{40})"')
    #: Notices are callouts (``> ## Rate limit exceeded``): only ``>`` lines are read, so a
    #: walkthrough's summary or a heading about a rate limiter or an upgrade is not one.
    LIMIT = re.compile(r"rate limit|review limit|usage limit|upgrade", re.IGNORECASE)
    #: Skipped or paused by configuration: CodeRabbit will not review the head until told.
    SKIPPED = re.compile(
        r"^>\s*#+\s*(?:Review skipped|Reviews? paused)", re.IGNORECASE | re.MULTILINE
    )
    PROCESSING = "Currently processing new changes"
    NOTHING_NEW = "no files to review"
    CONFIG = (
        "config: CodeRabbit skipped this commit (or paused its reviews); fix"
        " .coderabbit.yaml or comment `@coderabbitai review`"
    )

    def __init__(
        self,
        head: str,
        check_runs: list[Item],
        reviews: list[Item],
        issue_comments: list[Item],
        threads: list[Item],
        since: datetime | None = None,
    ) -> None:
        self._head = head
        self._checks = [
            run
            for run in check_runs
            if run.get("name") == self.CHECK and run.get("head_sha", head) == head
        ]
        self._reviews = [r for r in reviews if self._by_bot(r)]
        self._comments = [c for c in issue_comments if self._by_bot(c)]
        self._threads = [ReviewThread(node) for node in threads]
        #: A limit notice counts when it names the head or was written after this.
        self._since = since

    def judge(self) -> Outcome | None:
        """Return the verdict for the head, a fall-through, or ``None`` while it is pending."""
        if self._skipped():
            return Outcome(BLOCKING, self.CONFIG)
        findings = self.open_findings()
        if self._reviewed():
            notes = self.noted_findings()
            tally = self.tally()
            if findings:
                reason = (
                    f"{len(findings)} unresolved Critical/Major CodeRabbit finding(s)"
                )
                return Outcome(BLOCKING, reason, findings, notes, tally.text())
            return Outcome(
                APPROVE,
                "reviewed this head; no unresolved Critical/Major finding",
                notes=notes,
                summary=tally.text(),
            )
        outage = self._outage()
        if outage:
            return self.unavailable(outage)
        return None

    def open_findings(self) -> tuple[Finding, ...]:
        """Return the open Critical/Major findings CodeRabbit raised, on any commit: its
        threads, then those listed only in the newest review body."""
        threads = tuple(f for f in (t.blocking() for t in self._threads) if f)
        return threads + self._body_findings(blocking=True)

    def noted_findings(self) -> tuple[Finding, ...]:
        """Return the findings the newest review body lists with no severity: never blocking,
        shown on the verdict so they are not missed."""
        return self._body_findings(blocking=False)

    def tally(self) -> FindingTally:
        """Count what is open: the threads and the newest review body, each finding once."""
        body = [finding for finding, _ in self._body_entries()]
        return FindingTally.count(self._threads, body)

    def _body_findings(self, blocking: bool) -> tuple[Finding, ...]:
        """Return the Critical/Major findings (``blocking``), else the ones with no severity,
        of the newest review body."""
        found = []
        for item, review in self._body_entries():
            wanted = (
                item.severity in SeverityLabel.BLOCKING
                if blocking
                else not item.severity
            )
            if not wanted:
                continue
            where = f"{item.path}:{item.line}".rstrip(":")
            if blocking and item.section != item.severity.lower():
                where = f"{where} ({item.section})".strip()
            found.append(
                Finding(
                    item.label,
                    item.title,
                    review.get("html_url") or "",
                    where,
                    (review.get("commit_id") or "")[:7] if blocking else "",
                )
            )
        return tuple(found)

    def _body_entries(self) -> list[tuple[BodyFinding, Item]]:
        """Return the newest review body's findings no CodeRabbit thread already counts.

        A Critical/Major entry is dropped only when an open Critical/Major thread holds it
        (same path and title), so it is counted once, as that thread; a resolved or
        non-blocking thread never clears it while the newest review still lists it. Any
        other entry a thread holds, resolved or not, is that thread's.
        """
        held: dict[tuple[str, str], bool] = {}
        for thread in self._threads:
            if thread.by_coderabbit:
                key = ReviewBody.key(thread.path, thread.title)
                held[key] = held.get(key, False) or bool(thread.blocking())
        entries = []
        for item, review in self._newest_body():
            key = ReviewBody.key(item.path, item.title)
            if key in held and (
                held[key] or item.severity not in SeverityLabel.BLOCKING
            ):
                continue
            entries.append((item, review))
        return entries

    def _newest_body(self) -> list[tuple[BodyFinding, Item]]:
        """Return the findings listed outside any thread in the newest review body (with
        every other review of that commit), each once, with the review that lists it; a
        later review that no longer lists one is what clears it. One listed twice keeps
        its most severe label."""
        bodied = [r for r in self._reviews if (r.get("body") or "").strip()]
        if not bodied:
            return []
        commit = bodied[-1].get("commit_id") or ""
        found: dict[tuple[str, str], tuple[BodyFinding, Item]] = {}
        for review in bodied:
            if review.get("commit_id") != commit:
                continue
            for item in ReviewBody(review["body"]).findings():
                key = ReviewBody.key(item.path, item.title)
                # Listed twice: the more severe entry wins, so a Major is never hidden.
                if key not in found or self._rank(item) < self._rank(found[key][0]):
                    found[key] = (item, review)
        return list(found.values())

    @staticmethod
    def _rank(item: BodyFinding) -> int:
        """Critical first, then Major … Nitpick, then no severity."""
        order = ("Critical", "Major", "Minor", "Trivial", "Nitpick")
        return order.index(item.severity) if item.severity in order else len(order)

    def unavailable(self, why: str) -> Outcome:
        """Return the answer when CodeRabbit cannot review the head.

        Unavailable is a fall-through, unless findings from an earlier review are still open:
        those block whether or not the head was reviewed.
        """
        findings = self.open_findings()
        if findings:
            tally = self.tally()
            reason = (
                f"CodeRabbit has not reviewed this head ({why}), and {len(findings)}"
                " Critical/Major finding(s) from earlier reviews are still open"
            )
            return Outcome(BLOCKING, reason, findings, summary=tally.text())
        return Outcome.fall_through(f"no review: {why}")

    def in_progress(self) -> bool:
        """Whether CodeRabbit is reviewing the head right now."""
        if any(run.get("status") in ("queued", "in_progress") for run in self._checks):
            return True
        return any(
            self.PROCESSING in c.get("body", "") and self._about_head(c)
            for c in self._comments
        )

    def _skipped(self) -> bool:
        if any(
            self._concluded(run, "skipped") and not self._nothing_new(run)
            for run in self._checks
        ):
            return True
        return any(
            self.SKIPPED.search(c.get("body") or "") and self._about_head(c)
            for c in self._comments
        )

    def _reviewed(self) -> bool:
        if self._checks:
            return any(
                self._concluded(run, "success") or self._nothing_new(run)
                for run in self._checks
            )
        if any(
            r.get("commit_id") == self._head and (r.get("body") or "").strip()
            for r in self._reviews
        ):
            return True
        return any(self._head in self.COVERED.findall(body) for body in self._bodies())

    def _outage(self) -> str:
        for run in self._checks:
            if run.get("status") == "completed" and run.get("conclusion") in (
                "failure",
                "cancelled",
                "timed_out",
                "action_required",
            ):
                return f"the CodeRabbit check ended {run['conclusion']}"
        for comment in self._comments:
            body = comment.get("body") or ""
            if not self._about_head(comment):
                continue
            for line in body.splitlines():
                text = line.strip()
                if text.startswith(">") and self.LIMIT.search(text):
                    return (
                        "CodeRabbit is not reviewing: "
                        + text.lstrip("#> ").strip()[:200]
                    )
        return ""

    def _about_head(self, comment: Item) -> bool:
        """Whether a notice is about the head: it names the head (full or short SHA) or was
        written after the gate started (a notice edited in place may name no commit)."""
        body = comment.get("body") or ""
        short = re.compile(rf"\b{self._head[:7]}[0-9a-f]*\b")
        return self._head in body or bool(short.search(body)) or self._recent(comment)

    def _bodies(self) -> list[str]:
        return [c.get("body") or "" for c in self._comments]

    @classmethod
    def _nothing_new(cls, run: Item) -> bool:
        """A check SKIPPED because the push changed no reviewable file ("No files to review",
        e.g. a merge of main): the head is as reviewed as before, not skipped by config.
        """
        title = ((run.get("output") or {}).get("title") or "").lower()
        return cls._concluded(run, "skipped") and cls.NOTHING_NEW in title

    @staticmethod
    def _concluded(run: Item, conclusion: str) -> bool:
        return run.get("status") == "completed" and run.get("conclusion") == conclusion

    def _recent(self, comment: Item) -> bool:
        stamp = comment.get("updated_at") or comment.get("created_at")
        if self._since is None or not stamp:
            return False
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")) >= self._since

    @classmethod
    def _by_bot(cls, item: Item) -> bool:
        return (item.get("user") or {}).get("login") == cls.BOT
