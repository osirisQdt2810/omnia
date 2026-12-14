"""The threads a comment asks about, adjudicated and acted on (:class:`ThreadRuling`).

For a reply, the model threads with a trusted reply and no verdict yet for their code and
replies as they are now (:meth:`ResolutionAudit.cached`: a new push that left the code there
alone is not a new argument, and overlapping replies or a re-run never judge the same one
twice); for
``/adjudicate``, every resolved Critical/Major model thread no later commit fixed. Each is
judged by another provider (:meth:`ResolutionAudit.rule`), the verdict is posted on the
thread, and then:

- ``invalid``: the thread is resolved (the finding is cleared);
- ``valid``: the thread is kept open, or reopened when someone resolved it, so it blocks.

A thread no judge could answer is left as it is, with the reason printed.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from review_gate.adjudication.adjudicator import NoAdjudicatorError
from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.verdict import Adjudication
from review_gate.findings.thread import SourceThread
from review_gate.pull_request import ApiError
from review_gate.rounds.route import RoundRouter


class ThreadApi(Protocol):
    """What a ruling changes on a thread; may raise :class:`ApiError`."""

    def set_resolved(self, thread_id: str, resolved: bool) -> None: ...


class ThreadRuling:
    """Adjudicates threads (for the audit's head) and resolves or reopens them."""

    def __init__(self, api: ThreadApi, audit: ResolutionAudit) -> None:
        self._api = api
        self._audit = audit

    def pending(self, threads: Sequence[SourceThread]) -> list[SourceThread]:
        """The model threads a trusted author replied on, with no verdict yet for their code
        and replies as they are now."""
        found = []
        for thread in threads:
            if not thread.ours:
                continue
            asked = any(
                association in RoundRouter.TRUSTED
                and not RoundRouter.is_bot({"login": login})
                and not Adjudication.is_reply(login, body)
                for login, association, body in thread.answers
            )
            if asked and self._audit.cached(thread) is None:
                found.append(thread)
        return found

    def _clear_changed(self, thread: SourceThread) -> str:
        """Resolve a thread whose flagged code changed since (no model needed)."""
        if not thread.resolved:
            try:
                self._api.set_resolved(thread.node_id, True)
            except ApiError as error:
                print(f"::warning::could not resolve {thread.url}: {error}")
        return f"{thread.url}: cleared by change (the flagged code changed since)"

    def unfixed(self, threads: Sequence[SourceThread]) -> list[SourceThread]:
        """The resolved Critical/Major model threads no later commit fixed."""
        return [t for t in threads if t.resolved_blocker and not self._audit.fixed(t)]

    def apply(self, threads: Sequence[SourceThread]) -> list[str]:
        """Judge each thread, post the verdict, resolve or reopen it; return one line per
        thread judged."""
        lines = []
        for thread in threads:
            if self._audit.fixed(thread):
                lines.append(self._clear_changed(thread))
                continue
            try:
                verdict = self._audit.rule(thread)
            except NoAdjudicatorError as error:
                print(f"::warning::{thread.url}: no adjudicator available ({error})")
                continue
            self._audit.post(thread, verdict)
            if thread.resolved != verdict.clears:
                try:
                    self._api.set_resolved(thread.node_id, verdict.clears)
                except ApiError as error:
                    print(f"::warning::could not change {thread.url}: {error}")
            lines.append(f"{thread.url}: {verdict.outcome} ({verdict.provider})")
        return lines
