"""The rule for a resolved Critical/Major model finding (:class:`ResolutionAudit`).

Resolving a model thread clears it only when one of these holds:

1. **Fixed:** a commit after the finding changed the lines it flagged (or the hunk around
   them, :class:`FlaggedLines`), read from the compare of the finding's commit and the head.
2. **Adjudicated invalid:** an independent model (:class:`Adjudicator`, never the provider
   that raised it) says it is not a defect, from the finding, the author's reply and the
   current code around it.

Otherwise it still blocks, and the report says why: "resolved without a fix; adjudicator
groq says valid: …", or that no adjudicator was available (no key, a quota). Every verdict is
posted as a reply on the thread, which caches it for the head (:class:`Adjudication`); within
one run each thread is decided once, whichever model entries judge.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol

from review_gate.llm.adjudication.adjudicator import (
    Adjudicator,
    Dispute,
    NoAdjudicatorError,
)
from review_gate.llm.adjudication.lines import FlaggedLines
from review_gate.llm.adjudication.verdict import Adjudication
from review_gate.llm.thread import LlmThread
from review_gate.outcome import Finding
from review_gate.pull_request import ApiError

Item = dict[str, Any]


class AuditApi(Protocol):
    """What the audit reads and posts on the PR; each call may raise :class:`ApiError`."""

    def compare_files(self, base: str, head: str) -> list[Item] | None: ...

    def file_text(self, path: str, ref: str) -> str | None: ...

    def reply_to_thread(self, thread_id: str, body: str) -> None: ...


class ResolutionAudit:
    """Decides, for one head, which resolved Critical/Major model findings still block."""

    #: Lines of code shown either side of the finding's line.
    CONTEXT = 20
    REPLIES_LIMIT = 3000

    def __init__(self, api: AuditApi, head: str, adjudicator: Adjudicator) -> None:
        self._api = api
        self._head = head
        self._adjudicator = adjudicator
        #: ``thread id -> what it decided`` for this head (this run).
        self._decided: dict[str, Finding | None] = {}
        #: ``base commit -> the compare's files`` (``None`` when it cannot be compared).
        self._compares: dict[str, list[Item] | None] = {}

    def kept(self, threads: Sequence[LlmThread]) -> tuple[Finding, ...]:
        """The resolved Critical/Major model findings among ``threads`` that still block."""
        kept = []
        for thread in threads:
            if not thread.resolved_blocker:
                continue
            key = thread.node_id or thread.url
            if key not in self._decided:
                self._decided[key] = self._decide(thread)
            finding = self._decided[key]
            if finding is not None:
                kept.append(finding)
        return tuple(kept)

    def _decide(self, thread: LlmThread) -> Finding | None:
        if self.fixed(thread):
            return None
        verdict = Adjudication.posted(thread.replies, self._head)
        if verdict is None:
            try:
                verdict = self.rule(thread)
            except NoAdjudicatorError as error:
                return thread.finding(
                    f"resolved without a fix; no adjudicator available ({error})"
                )
            self.post(thread, verdict)
        return None if verdict.clears else thread.finding(verdict.status())

    def cleared(self, thread: LlmThread) -> bool:
        """Whether an adjudicator ruled the thread ``invalid`` on this head: the verdict
        stands even when the thread could not be resolved."""
        verdict = Adjudication.posted(thread.replies, self._head)
        return verdict is not None and verdict.clears

    def rule(self, thread: LlmThread) -> Adjudication:
        """A fresh verdict on ``thread`` (no cache); :class:`NoAdjudicatorError` when no
        judge could answer."""
        return self._adjudicator.adjudicate(self._dispute(thread))

    def fixed(self, thread: LlmThread) -> bool:
        """Whether a commit after the finding changed the lines it flagged."""
        base = thread.commit_oid
        if not base:
            return False
        if base not in self._compares:
            self._compares[base] = self._api.compare_files(base, self._head)
        files = self._compares[base]
        if files is None:
            return False
        first, last = thread.original_lines
        return FlaggedLines(thread.path, first, last).touched_by(files) is True

    def _dispute(self, thread: LlmThread) -> Dispute:
        replies = "\n\n".join(
            f"{login}: {body.strip()}"
            for login, body in thread.replies
            if not Adjudication.is_reply(login, body)
        )
        return Dispute(
            thread.source,
            thread.severity,
            thread.path,
            thread.current_line,
            thread.body,
            replies[: self.REPLIES_LIMIT],
            self._code(thread.path, thread.current_line),
            self._head,
        )

    def _code(self, path: str, line: int) -> str:
        """Numbered lines of ``path`` at the head around ``line``."""
        try:
            text = self._api.file_text(path, self._head)
        except ApiError as error:
            return f"(the file could not be read: {error})"
        if text is None:
            return "(the file does not exist at the head)"
        lines = text.splitlines()
        start = max(line - self.CONTEXT, 1)
        end = min(line + self.CONTEXT, len(lines))
        return "\n".join(f"{n:5} {lines[n - 1]}" for n in range(start, end + 1))

    def post(self, thread: LlmThread, verdict: Adjudication) -> None:
        """Reply ``verdict`` on the thread (a warning when the API refuses, or when the
        thread has no GraphQL id to reply to: a URL is not one)."""
        if not thread.node_id:
            print(f"::warning::no thread id to post the adjudication on {thread.url}")
            return
        try:
            self._api.reply_to_thread(thread.node_id, verdict.reply())
        except ApiError as error:
            print(
                f"::warning::could not post the adjudication on {thread.url}: {error}"
            )
