"""Every item of the "Tech debt" issue, across its comments (:class:`DebtLedger`).

The items live in the comments the workflow posts on the issue, one or more per merged PR
(:class:`DebtComment`), read only from trusted authors (:meth:`DebtLedger.trusted`): the
workflow's bot (``authors``) or anyone whose ``author_association`` is OWNER, MEMBER or
COLLABORATOR (a migration run with a person's ``gh`` login posts as that person). The workflow's
``GITHUB_TOKEN`` (``issues: write``) may edit any comment in its repo, so a person's item
comment is ticked in place. The body is an index (:class:`DebtIndex`).
Before that, the body itself was the checklist: those lines are moved into per-PR comments
(grouped by their ``from #N``, ids unchanged) by :meth:`DebtLedger.migrate`, which skips any id
a comment already holds, so a migration cut short and run again adds nothing twice.

The ledger only ever appends items and ticks open ones, so a run repeated on the same PR
changes nothing:

- **add**: an id already OPEN anywhere is not added again. A finding whose item exists only
  ticked (fixed, obsolete, or ticked by hand) and that shows up again on a newer PR is added as
  a recurrence (:meth:`DebtItem.recurrence`): a new id, "recurrence of td:<old> (…)";
- **fixed**: a merged PR whose body says ``Fixes td:<id>`` ticks that item wherever it is,
  "(fixed in #N)";
- **obsolete**: an open item whose file is gone from the default branch is ticked,
  "(obsolete: file removed)".

A box ticked by hand is never unticked: a ticked line is never rewritten.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable
from typing import Any

from tech_debt.issue.comment import DebtComment
from tech_debt.issue.entry import DebtEntry
from tech_debt.issue.index import DebtIndex
from tech_debt.item import DebtItem


class DebtLedger:
    """The issue's items: its per-PR comments, and its old body checklist until migrated."""

    TITLE = "Tech debt"
    LABEL = "tech-debt"
    FIXES = re.compile(r"\bfixes\s+td:([0-9a-f]{8})\b", re.IGNORECASE)
    #: More open items than this calls for a cleanup PR.
    CLEANUP_AT = 15
    #: The ``author_association`` values whose item comments are read like the bot's.
    TRUSTED = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})

    def __init__(
        self,
        body: str = "",
        comments: Iterable[dict[str, Any]] = (),
        authors: Collection[str] = (),
    ) -> None:
        #: The old body checklist: each item with its line, until :meth:`migrate`.
        self._legacy = [
            (entry, line)
            for line in (body or "").replace("\r\n", "\n").split("\n")
            if (entry := DebtEntry.parse(line))
        ]
        self._comments = [
            parsed
            for comment in comments
            if self.trusted(comment, authors) and (parsed := DebtComment.parse(comment))
        ]

    @classmethod
    def trusted(cls, comment: dict[str, Any], authors: Collection[str]) -> bool:
        """Whether ``comment`` is by one of ``authors`` (the bot) or by the repo's owner, a
        member or a collaborator; anyone else's comment is never read."""
        login = (comment.get("user") or {}).get("login")
        return login in authors or comment.get("author_association") in cls.TRUSTED

    @classmethod
    def fixes(cls, pr_body: str) -> list[str]:
        """Return the item ids a PR body names with ``Fixes td:<id>``, each once."""
        return list(dict.fromkeys(cls.FIXES.findall(pr_body or "")))

    def comments(self) -> list[DebtComment]:
        """Return the per-PR comments, the ones not posted yet last."""
        return list(self._comments)

    def entries(self) -> list[DebtEntry]:
        """Return every item, in the comments then the old body checklist."""
        return [e for c in self._comments for e in c.entries()] + [
            entry for entry, _ in self._legacy
        ]

    def open_lines(self) -> list[tuple[str, str, str]]:
        """Return ``(id, path, text)`` of each open item, in order."""
        return [(e.id, e.path, e.text) for e in self.entries() if not e.done]

    def open_items(self) -> dict[str, str]:
        """Return ``{id: path}`` of the open items."""
        return {item_id: path for item_id, path, _ in self.open_lines()}

    def migrate(self, title: Callable[[int], str]) -> int:
        """Move the old body checklist into per-PR comments (``title(pr)`` names a PR); return
        how many lines moved (an id a comment already holds is dropped, not moved). Call it
        before ticking: only the comments' items are ticked."""
        held = {e.id for c in self._comments for e in c.entries()}
        moved = 0
        for entry, line in self._legacy:
            if entry.id not in held:
                held.add(entry.id)
                self._place(entry.pr, title, line)
                moved += 1
        self._legacy = []
        return moved

    def add(
        self, items: Iterable[DebtItem], title: Callable[[int], str]
    ) -> list[DebtItem]:
        """Append the items not open anywhere yet, each to its PR's comment; a finding
        whose item is only ticked comes back as a recurrence when its PR is newer. Return
        those added."""
        added = []
        for item in items:
            family = [e for e in self.entries() if e.family == item.id]
            if family:
                if any(not e.done for e in family):
                    continue
                last = max(family, key=lambda e: e.pr)
                if item.pr <= last.pr:
                    continue
                item = item.recurrence(last.closed_by)
                if any(e.id == item.id for e in self.entries()):
                    continue
            self._place(item.pr, title, item.render())
            added.append(item)
        return added

    def tick_fixed(self, fixes: Iterable[tuple[str, int]]) -> list[str]:
        """Tick each open item a merged PR fixed (``(id, pr)``); return the ids ticked."""
        return [
            item_id for item_id, pr in fixes if self._tick(item_id, f"(fixed in #{pr})")
        ]

    def tick_obsolete(self, exists: Callable[[str], bool]) -> list[str]:
        """Tick each open item whose file ``exists`` says is gone; return the ids ticked."""
        gone = [
            (item_id, path)
            for item_id, path, _ in self.open_lines()
            if path and not exists(path)
        ]
        for item_id, path in gone:
            # Only the copies about that file: another copy of the id may name another.
            self._tick(item_id, "(obsolete: file removed)", path)
        return list(dict.fromkeys(item_id for item_id, _ in gone))

    def body(self) -> str:
        """Return the issue body: the index of the comments."""
        return DebtIndex(self._comments).render()

    def _place(self, pr: int, title: Callable[[int], str], line: str) -> None:
        mine = [c for c in self._comments if c.pr == pr]
        if mine and mine[-1].fits(line):
            mine[-1].append(line)
            return
        comment = DebtComment(pr, mine[-1].title if mine else title(pr))
        comment.append(line)
        self._comments.append(comment)

    def _tick(self, item_id: str, note: str, path: str | None = None) -> bool:
        """Tick every open copy of ``item_id`` (two trusted authors may each hold one)."""
        ticked = [comment.tick(item_id, note, path) for comment in self._comments]
        return any(ticked)
