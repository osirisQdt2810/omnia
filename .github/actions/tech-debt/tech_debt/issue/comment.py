"""One merged PR's items, as one comment on the Tech debt issue (:class:`DebtComment`).

The comment opens with its marker, ``<!-- tech-debt-pr=N -->``, and the heading ``### From #N
(title): k items`` (``k`` counted again on every write), then the item lines
(:class:`DebtEntry`). Any other line, and every ticked box (a person may tick one by hand),
is kept as it is: a run only appends items and ticks open ones. A PR whose items would pass
GitHub's comment limit (:attr:`DebtComment.LIMIT`) gets more comments with the same marker.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from typing import Any

from tech_debt.issue.entry import DebtEntry


class DebtComment:
    """One comment holding (part of) one PR's items."""

    MARKER = "<!-- tech-debt-pr={pr} -->"
    FOUND = re.compile(r"<!-- tech-debt-pr=(?P<pr>\d+) -->")
    HEADING = re.compile(r"^### From #\d+ \((?P<title>.*)\): \d+ items?$")
    #: GitHub refuses a comment body longer than 65,536 characters; this leaves room for the
    #: ``(fixed in #N)`` notes later ticks append.
    LIMIT = 60_000

    def __init__(
        self,
        pr: int,
        title: str,
        lines: list[str] | None = None,
        comment: dict[str, Any] | None = None,
    ) -> None:
        self.pr = pr
        self.title = " ".join(title.split())
        self._lines = list(lines or [])
        #: The comment as read (``None`` for one not posted yet): its id, url and body.
        self._comment = comment

    @classmethod
    def parse(cls, comment: dict[str, Any]) -> DebtComment | None:
        """Return the comment as a :class:`DebtComment`, or ``None`` without the marker."""
        body = (comment.get("body") or "").replace("\r\n", "\n")
        found = cls.FOUND.search(body)
        if not found:
            return None
        title, lines = "", []
        for line in body.rstrip("\n").split("\n"):
            heading = cls.HEADING.match(line)
            if heading and not title:
                title = heading["title"]
            elif not cls.FOUND.fullmatch(line.strip()):
                lines.append(line)
        while lines and not lines[0].strip():
            lines.pop(0)
        return cls(int(found["pr"]), title, lines, comment)

    @property
    def id(self) -> int | None:
        """The comment's id; ``None`` until it is posted."""
        return self._comment.get("id") if self._comment else None

    @property
    def url(self) -> str:
        """The comment's link; empty until it is posted."""
        return (self._comment or {}).get("html_url") or ""

    @property
    def read_body(self) -> str:
        """The body as this run read it (empty before posting)."""
        return ((self._comment or {}).get("body") or "").replace("\r\n", "\n")

    @property
    def changed(self) -> bool:
        """Whether :meth:`render` differs from the body as read (always, before posting)."""
        if self._comment is None:
            return True
        return self.render() != (self._comment.get("body") or "").replace("\r\n", "\n")

    def posted(self, comment: dict[str, Any]) -> None:
        """Remember the comment GitHub created (or the edit it accepted)."""
        self._comment = comment

    def entries(self) -> list[DebtEntry]:
        """Return the item lines, in order."""
        return [e for e in (DebtEntry.parse(line) for line in self._lines) if e]

    def fits(self, line: str) -> bool:
        """Whether ``line`` can be appended without passing :attr:`LIMIT`."""
        return len(self.render()) + len(line) + 1 <= self.LIMIT

    def append(self, line: str) -> None:
        """Append an item line."""
        self._lines.append(line)

    def tick(self, item_id: str, note: str, path: str | None = None) -> bool:
        """Tick every open copy of ``item_id`` here (only those about ``path`` when given),
        ``note`` appended; return whether one was here."""
        found = False
        for index, line in enumerate(self._lines):
            entry = DebtEntry.parse(line)
            if entry and entry.id == item_id and not entry.done:
                if path is not None and entry.path != path:
                    continue
                self._lines[index] = entry.ticked(note)
                found = True
        return found

    def render(self) -> str:
        """Return the comment body."""
        count = len(self.entries())
        heading = (
            f"### From #{self.pr} ({self.title}): {count} item{'s' * (count != 1)}"
        )
        return (
            "\n".join([self.MARKER.format(pr=self.pr), heading, "", *self._lines])
            + "\n"
        )
