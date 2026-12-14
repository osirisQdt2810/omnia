"""The threads a comment asks about, adjudicated and acted on (:class:`ThreadRuling`).

For a reply, the model threads whose newest trusted reply is newer than their newest verdict
on the head (so overlapping replies, or a re-run, never judge the same argument twice); for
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

from review_gate.llm.adjudication.adjudicator import NoAdjudicatorError
from review_gate.llm.adjudication.audit import ResolutionAudit
from review_gate.llm.adjudication.verdict import Adjudication
from review_gate.llm.thread import LlmThread
from review_gate.pull_request import ApiError
from review_gate.rounds.route import RoundRouter


class ThreadApi(Protocol):
    """What a ruling changes on a thread; may raise :class:`ApiError`."""

    def set_resolved(self, thread_id: str, resolved: bool) -> None: ...


class ThreadRuling:
    """Adjudicates threads for one head and resolves or reopens them."""

    def __init__(self, api: ThreadApi, audit: ResolutionAudit, head: str) -> None:
        self._api = api
        self._audit = audit
        self._head = head

    def pending(self, threads: Sequence[LlmThread]) -> list[LlmThread]:
        """The model threads with a trusted reply newer than their newest verdict on the
        head."""
        found = []
        for thread in threads:
            if not thread.ours:
                continue
            asked = judged = -1
            for index, (login, association, body) in enumerate(thread.answers):
                marker = Adjudication.FOUND.search(body)
                if Adjudication.is_reply(login, body):
                    if marker and marker["head"] == self._head:
                        judged = index
                elif association in RoundRouter.TRUSTED and not RoundRouter.is_bot(
                    {"login": login}
                ):
                    asked = index
            if asked > judged:
                found.append(thread)
        return found

    def unfixed(self, threads: Sequence[LlmThread]) -> list[LlmThread]:
        """The resolved Critical/Major model threads no later commit fixed."""
        return [t for t in threads if t.resolved_blocker and not self._audit.fixed(t)]

    def apply(self, threads: Sequence[LlmThread]) -> list[str]:
        """Judge each thread, post the verdict, resolve or reopen it; return one line per
        thread judged."""
        lines = []
        for thread in threads:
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
            lines.append(f"{thread.url}: {verdict.provider} says {verdict.verdict}")
        return lines
