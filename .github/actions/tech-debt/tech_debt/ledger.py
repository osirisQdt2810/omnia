"""The "Tech debt" issue's body (:class:`DebtLedger`): a checklist, one line per finding.

Each item line ends in its id marker, ``<!-- td:<id> -->`` (:class:`DebtItem`); every other
line (the header, anything a person adds) is kept as it is. The ledger only ever appends new
items and ticks open ones, so a run repeated on the same PR changes nothing:

- **add**: an item whose id is already listed, open or ticked, is not added again;
- **fixed**: a merged PR whose body says ``Fixes td:<id>`` ticks that item, "(fixed in #N)";
- **obsolete**: an open item whose file is gone from the default branch is ticked,
  "(obsolete: file removed)".

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable

from tech_debt.item import DebtItem


class DebtLedger:
    """The checklist in the issue body."""

    TITLE = "Tech debt"
    LABEL = "tech-debt"
    MARKER = "<!-- omnia-tech-debt -->"
    HEADER = (
        f"{MARKER}\n"
        "Non-blocking review findings left open at merge (CodeRabbit Minor, Trivial and"
        " Nitpick, the findings its review bodies list with no severity, and the Claude"
        " review's non-blocking notes), collected by the Tech debt workflow after every merged PR. The"
        " review gate blocks only Critical and Major findings; these wait here.\n"
        "\n"
        "Each PR fixes the open items in the files it touches (plus at most about 3 small"
        " others) and lists them in its body as `Fixes td:<id>`; the workflow ticks them when"
        " it merges. Open a cleanup PR when more than 15 items are open.\n"
    )
    ITEM = re.compile(
        r"^- \[(?P<done>[ xX])\] (?P<text>.*?)\s*<!-- td:(?P<id>[0-9a-f]+) -->\s*$"
    )
    WHERE = re.compile(r" — `(?P<where>[^`]+)` · ")
    FIXES = re.compile(r"\bfixes\s+td:([0-9a-f]{8})\b", re.IGNORECASE)
    #: More open items than this calls for a cleanup PR.
    CLEANUP_AT = 15

    def __init__(self, body: str) -> None:
        self._lines = (body or "").replace("\r\n", "\n").rstrip("\n").split("\n")

    @classmethod
    def fixes(cls, pr_body: str) -> list[str]:
        """Return the item ids a PR body names with ``Fixes td:<id>``, each once."""
        return list(dict.fromkeys(cls.FIXES.findall(pr_body or "")))

    def ids(self) -> set[str]:
        """Return every listed item's id, open or ticked."""
        return {found["id"] for found in self._items()}

    def open_items(self) -> dict[str, str]:
        """Return ``{id: path}`` of the open items."""
        return {item_id: path for item_id, path, _ in self.open_lines()}

    def open_lines(self) -> list[tuple[str, str, str]]:
        """Return ``(id, path, text)`` of each open item, in order (``text`` is its line
        without the checkbox and the id marker)."""
        return [
            (found["id"], self._path(found["text"]), found["text"])
            for found in self._items()
            if found["done"] == " "
        ]

    def add(self, items: Iterable[DebtItem]) -> list[DebtItem]:
        """Append the items not listed yet (by id); return those added."""
        known = self.ids()
        added = []
        for item in items:
            if item.id in known:
                continue
            known.add(item.id)
            added.append(item)
        if added:
            last = max(
                (i for i, line in enumerate(self._lines) if self.ITEM.match(line)),
                default=None,
            )
            at = len(self._lines) if last is None else last + 1
            if last is None and self._lines[-1].strip():
                self._lines.append("")
                at += 1
            self._lines[at:at] = [item.render() for item in added]
        return added

    def tick_fixed(self, fixes: Iterable[tuple[str, int]]) -> list[str]:
        """Tick each open item a merged PR fixed (``(id, pr)``); return the ids ticked."""
        ticked = []
        for item_id, pr in fixes:
            if self._tick(item_id, f"(fixed in #{pr})"):
                ticked.append(item_id)
        return ticked

    def tick_obsolete(self, exists: Callable[[str], bool]) -> list[str]:
        """Tick each open item whose file ``exists`` says is gone; return the ids ticked."""
        gone = [i for i, path in self.open_items().items() if path and not exists(path)]
        for item_id in gone:
            self._tick(item_id, "(obsolete: file removed)")
        return gone

    def render(self) -> str:
        """Return the issue body."""
        return "\n".join(self._lines) + "\n"

    def _tick(self, item_id: str, note: str) -> bool:
        for index, line in enumerate(self._lines):
            found = self.ITEM.match(line)
            if found and found["id"] == item_id and found["done"] == " ":
                self._lines[index] = (
                    f"- [x] {found['text']} {note} <!-- td:{item_id} -->"
                )
                return True
        return False

    def _items(self) -> list[re.Match[str]]:
        return [m for m in (self.ITEM.match(line) for line in self._lines) if m]

    @classmethod
    def _path(cls, text: str) -> str:
        found = cls.WHERE.search(text)
        if not found:
            return ""
        return re.sub(r":\d+$", "", found["where"])
