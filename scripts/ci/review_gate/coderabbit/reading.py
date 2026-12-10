"""CodeRabbit's verdict on one head commit, read from the PR's API snapshots.

CodeRabbit (``coderabbitai[bot]``) answers a review of the head in two places:

- a PR **review** (``/pulls/N/reviews``) whose ``commit_id`` is the head, with its **inline
  comments** (``/pulls/N/comments``), each opening with its severity label
  (:class:`SeverityLabel`), and in its body the findings it could not anchor to a changed line
  (:class:`ReviewBody`);
- ONE **walkthrough** issue comment, edited in place, which names the commit its last review
  covered (``"coveredCommitId":"<sha>"``) and says "No actionable comments were generated" when
  that review found nothing. No PR review is posted then.

A Critical, Major or Minor finding in a review of the head is BLOCKING; a review of the head
without one (or a clean walkthrough for it) is APPROVE. Older reviews are ignored, and so is
whether a thread was resolved: the gate asks for a FULL review of every head
(:class:`~scripts.ci.review_gate.coderabbit.request.FullReviewRequest`), which raises again
whatever is still unfixed. A rate/usage-limit notice means CodeRabbit is unavailable: the gate
falls through.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from scripts.ci.review_gate.coderabbit.review_body import ReviewBody
from scripts.ci.review_gate.coderabbit.severity import SeverityLabel
from scripts.ci.review_gate.outcome import APPROVE, BLOCKING, Finding, Outcome

Item = dict[str, Any]


class CodeRabbitReading:
    """CodeRabbit's output for one head commit, judged as APPROVE, BLOCKING or fall-through."""

    BOT = "coderabbitai[bot]"
    NOTHING_ACTIONABLE = "No actionable comments were generated"
    COVERED = re.compile(r'"coveredCommitId":"([0-9a-f]{40})"')
    #: A notice that CodeRabbit will not review (now). Matched only on callout lines (``>``),
    #: where CodeRabbit puts its notices (``> ## Rate limit exceeded``): a walkthrough's
    #: summary or a heading about a rate limiter or an upgrade must not read as one.
    LIMIT = re.compile(
        r"rate limit|review limit|usage limit|paused|upgrade", re.IGNORECASE
    )
    TITLE = re.compile(r"\*\*(.+?)\*\*")

    def __init__(
        self,
        head: str,
        reviews: list[Item],
        review_comments: list[Item],
        issue_comments: list[Item],
        since: datetime | None = None,
    ) -> None:
        self._head = head
        self._reviews = [r for r in reviews if self._by_bot(r)]
        self._inline = [c for c in review_comments if self._by_bot(c)]
        self._comments = [c for c in issue_comments if self._by_bot(c)]
        #: A limit notice counts when it names the head or was written after this.
        self._since = since

    def judge(self) -> Outcome | None:
        """Return the verdict for the head, a fall-through, or ``None`` while it is pending."""
        # A reply in a review thread is filed as a review of the current head with an empty
        # body: it reviews nothing, so only a review with a body counts.
        head_reviews = [
            r
            for r in self._reviews
            if r.get("commit_id") == self._head and (r.get("body") or "").strip()
        ]
        if head_reviews:
            findings = self._findings(head_reviews)
            if findings:
                reason = f"{len(findings)} Critical/Major/Minor finding(s) in the review of this head"
                return Outcome(BLOCKING, reason, findings)
            return Outcome(
                APPROVE, "reviewed this head: no Critical, Major or Minor finding"
            )
        if any(
            self._head in self.covered(c)
            and self.NOTHING_ACTIONABLE in c.get("body", "")
            for c in self._comments
        ):
            return Outcome(
                APPROVE, "no actionable comments were generated for this head"
            )
        notice = self._limit_notice()
        if notice:
            return Outcome.fall_through(f"CodeRabbit is not reviewing: {notice}")
        return None

    def reviewed_before(self) -> bool:
        """Whether CodeRabbit reviewed an older commit of this PR (it will not auto-review)."""
        if any(r.get("commit_id") not in (None, self._head) for r in self._reviews):
            return True
        return any(sha != self._head for c in self._comments for sha in self.covered(c))

    @classmethod
    def covered(cls, comment: Item) -> list[str]:
        """Return the commits a walkthrough comment says its review covered."""
        return cls.COVERED.findall(comment.get("body") or "")

    def _findings(self, head_reviews: list[Item]) -> tuple[Finding, ...]:
        """Return the head reviews' blocking findings: inline comments, then body-only ones."""
        ids = {r.get("id") for r in head_reviews}
        found = []
        for comment in self._inline:
            if (
                comment.get("in_reply_to_id")
                or comment.get("pull_request_review_id") not in ids
            ):
                continue
            body = comment.get("body") or ""
            severity = SeverityLabel.blocking(body)
            if severity:
                line = comment.get("line") or comment.get("original_line") or ""
                found.append(
                    Finding(
                        severity,
                        self._title(body),
                        comment.get("html_url", ""),
                        f"{comment.get('path', '')}:{line}".rstrip(":"),
                    )
                )
        for review in head_reviews:
            body = ReviewBody(review.get("body") or "", review.get("html_url", ""))
            found += body.findings()
        return tuple(found)

    @classmethod
    def _title(cls, body: str) -> str:
        """Return the comment's title: its first line that is all bold, past the label line."""
        for line in body.splitlines():
            found = cls.TITLE.fullmatch(line.strip())
            if found and "<" not in found[1]:
                return found[1].strip()[:120]
        return "(untitled comment)"

    def _limit_notice(self) -> str:
        for comment in self._comments:
            body = comment.get("body") or ""
            if not (self._head in body or self._recent(comment)):
                continue
            for line in body.splitlines():
                text = line.strip()
                if text.startswith(">") and self.LIMIT.search(text):
                    return text.lstrip("#> ").strip()[:200]
        return ""

    def _recent(self, comment: Item) -> bool:
        stamp = comment.get("updated_at") or comment.get("created_at")
        if self._since is None or not stamp:
            return False
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")) >= self._since

    @classmethod
    def _by_bot(cls, item: Item) -> bool:
        return (item.get("user") or {}).get("login") == cls.BOT
