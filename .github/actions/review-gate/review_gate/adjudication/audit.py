"""The rule for a resolved Critical/Major model finding (:class:`ResolutionAudit`).

Resolving a model thread clears it only when one of these holds:

1. **Fixed (changed):** a commit after the finding changed the lines it flagged: GitHub marks
   the thread outdated, or the file is gone at the head, or the compare of the finding's
   commit and the head touched them (or the hunk around them, :class:`FlaggedLines`). A
   force-pushed history needs no compare: an outdated thread or a deleted file is enough.
   The same holds for an open thread (:meth:`ResolutionAudit.cleared`): a finding whose code
   changed never blocks forever because its line can no longer be found.
2. **Adjudicated invalid:** an independent model (:class:`Adjudicator`, never the provider
   that raised it) says it is not a defect, from the finding, the author's reply and the
   current code around it.

Otherwise it still blocks, and the report says why: "resolved without a fix; still blocking:
finding stands (adjudicator groq): …", or that no adjudicator was available (no key, a quota).
Each verdict is ONE reply on the thread, keyed on a hash of the code around the finding and the
author's replies (:class:`Adjudication`): while neither changes, later runs on any head reuse
it silently (no request, no comment); a real re-adjudication edits that reply. Within one run
each thread is decided once, whichever model entries judge.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from typing import Any, Protocol

from review_gate.adjudication.adjudicator import (
    Adjudicator,
    Dispute,
    NoAdjudicatorError,
)
from review_gate.adjudication.lines import FlaggedLines
from review_gate.adjudication.verdict import Adjudication
from review_gate.findings.finding import Finding
from review_gate.findings.thread import SourceThread
from review_gate.pull_request import ApiError

Item = dict[str, Any]


class AuditApi(Protocol):
    """What the audit reads and posts on the PR; each call may raise :class:`ApiError`."""

    def compare_files(self, base: str, head: str) -> list[Item] | None: ...

    def file_text(self, path: str, ref: str) -> str | None: ...

    def reply_to_thread(self, thread_id: str, body: str) -> None: ...

    def edit_review_comment(self, comment_id: int, body: str) -> None: ...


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
        #: ``thread id -> its dispute`` and ``path -> its text at the head`` (this run).
        self._disputes: dict[str, Dispute] = {}
        self._texts: dict[str, str | None] = {}
        #: Paths whose read failed (an API error): unknown, never "gone".
        self._unreadable: set[str] = set()

    def kept(self, threads: Sequence[SourceThread]) -> tuple[Finding, ...]:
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

    def _decide(self, thread: SourceThread) -> Finding | None:
        if self.fixed(thread):
            return None
        verdict = self.cached(thread)
        if verdict is None:
            try:
                verdict = self.rule(thread)
            except NoAdjudicatorError as error:
                return thread.finding(
                    f"resolved without a fix; no adjudicator available ({error})"
                )
            self.post(thread, verdict)
        return None if verdict.clears else thread.finding(verdict.status())

    def key(self, thread: SourceThread) -> str:
        """The thread's cache key: a hash of its code at the head and its replies."""
        return self.dispute(thread).key

    def cached(
        self, thread: SourceThread, confirmation: bool = False
    ) -> Adjudication | None:
        """The verdict already posted for the thread's code and replies as they are now:
        an adjudication (which read the author's replies), or with ``confirmation`` a
        confirmation (which did not); one never stands in for the other."""
        verdict = Adjudication.posted(thread.replies, self.key(thread), confirmation)
        return verdict

    def cleared(self, thread: SourceThread) -> bool:
        """Whether an open finding no longer blocks: its code changed since (:meth:`fixed`),
        or an adjudicator ruled it not a defect for the code and replies as they are now
        (the verdict stands even when the thread could not be resolved)."""
        if self.fixed(thread):
            return True
        verdict = self.cached(thread)
        return verdict is not None and verdict.clears

    def rule(self, thread: SourceThread) -> Adjudication:
        """A fresh verdict on ``thread`` (no cache); :class:`NoAdjudicatorError` when no
        judge could answer."""
        return self._adjudicator.adjudicate(self.dispute(thread))

    def fixed(self, thread: SourceThread) -> bool:
        """Whether a commit after the finding changed the lines it flagged: the thread is
        outdated, the file is gone at the head, or the compare says so."""
        if thread.outdated or self.gone(thread.path):
            return True
        base = thread.commit_oid
        if not base:
            return False
        if base not in self._compares:
            self._compares[base] = self._api.compare_files(base, self._head)
        files = self._compares[base]
        if files is None:
            return False
        first, last = thread.original_lines
        # ``None`` (the diff cannot tell) is not a fix.
        return bool(FlaggedLines(thread.path, first, last).touched_by(files))

    def dispute(self, thread: SourceThread) -> Dispute:
        """What the adjudicator is shown, with its cache key (once per thread and run)."""
        known = self._disputes.get(thread.node_id or thread.url)
        if known is not None:
            return known
        every_reply = "\n\n".join(
            f"{login}: {body.strip()}"
            for login, body in thread.replies
            if not Adjudication.is_reply(login, body)
        )
        # The judge reads the LAST REPLIES_LIMIT characters (the newest argument, the one
        # that changed the key); the key hashes all of them, so a later argument asks again.
        replies = (
            every_reply
            if len(every_reply) <= self.REPLIES_LIMIT
            else "…" + every_reply[-(self.REPLIES_LIMIT - 1) :]
        )
        line = thread.head_line or self._relocate(thread)
        window = self._window(thread.path, line) if line else []
        code = "\n".join(f"{n:5} {text}" for n, text in window) or self._missing(
            thread.path
        )
        # Line numbers stay out of the key: code that only moved is the same code.
        plain = "\n".join(text for _, text in window)
        key = hashlib.sha256(
            "\0".join((thread.path, plain, every_reply)).encode("utf-8")
        ).hexdigest()[:16]
        dispute = Dispute(
            thread.source,
            thread.severity,
            thread.path,
            line or thread.current_line,
            thread.body,
            replies,
            code,
            self._head,
            key,
            readable=bool(window),
        )
        self._disputes[thread.node_id or thread.url] = dispute
        return dispute

    def _relocate(self, thread: SourceThread) -> int:
        """Where an outdated thread's flagged line is at the head: the head line with the
        same text as the original line in the finding's commit, nearest its old number; 0
        when it cannot be mapped (the dispute is then unreadable, and nobody rules)."""
        original = thread.original_lines[1]
        if not original or not thread.commit_oid:
            return 0
        try:
            before = self._api.file_text(thread.path, thread.commit_oid)
        except ApiError as error:
            print(
                f"::warning::could not read {thread.path} at the finding's commit: {error}"
            )
            return 0
        lines = (before or "").splitlines()
        head = (self._text(thread.path) or "").splitlines()
        if not 0 < original <= len(lines) or not lines[original - 1].strip():
            return 0
        wanted = lines[original - 1].strip()
        matches = [n for n, text in enumerate(head, 1) if text.strip() == wanted]
        return min(matches, key=lambda n: abs(n - original)) if matches else 0

    def _window(self, path: str, line: int) -> list[tuple[int, str]]:
        """``(number, text)`` of the lines of ``path`` at the head around ``line``."""
        text = self._text(path)
        if not text:
            return []
        lines = text.splitlines()
        start = max(line - self.CONTEXT, 1)
        end = min(line + self.CONTEXT, len(lines))
        return [(n, lines[n - 1]) for n in range(start, end + 1)]

    def _text(self, path: str) -> str | None:
        if path not in self._texts:
            try:
                self._texts[path] = self._api.file_text(path, self._head)
            except ApiError as error:
                print(f"::warning::could not read {path}: {error}")
                self._texts[path] = None
                self._unreadable.add(path)
        return self._texts[path]

    def gone(self, path: str) -> bool:
        """Whether ``path`` no longer exists at the head (not merely unreadable)."""
        return bool(path) and self._text(path) is None and path not in self._unreadable

    @staticmethod
    def _missing(path: str) -> str:
        return f"(the file {path} could not be read at the head)"

    def post(self, thread: SourceThread, verdict: Adjudication) -> None:
        """Record ``verdict`` on the thread: edit the gate's earlier reply of the same kind
        (adjudication or confirmation) there, or reply once when there is none (a warning
        when the API refuses, or when the thread has no GraphQL id to reply to: a URL is not
        one)."""
        earlier = []
        for comment_id, (login, body) in zip(
            thread.reply_ids, thread.replies, strict=True
        ):
            read = Adjudication.read(login, body)
            if comment_id and read and read.confirmation == verdict.confirmation:
                earlier.append(comment_id)
        try:
            if earlier:
                self._api.edit_review_comment(earlier[-1], verdict.reply())
                return
            if not thread.node_id:
                print(
                    f"::warning::no thread id to post the adjudication on {thread.url}"
                )
                return
            self._api.reply_to_thread(thread.node_id, verdict.reply())
        except ApiError as error:
            print(
                f"::warning::could not post the adjudication on {thread.url}: {error}"
            )
