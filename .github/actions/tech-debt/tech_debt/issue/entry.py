"""One checklist line of the Tech debt issue, read back (:class:`DebtEntry`).

A line is ``- [ ] <text> <!-- td:<id> -->`` (written by :meth:`DebtItem.render`); ticked, its
box says ``x`` and its text ends in why: ``(fixed in #N)``, ``(obsolete: file removed)``, or
nothing when a person ticked it by hand. The text names the file (`` — `path:line` · ``), the PR
it came from (``· from #N``) and, for a finding that came back after it was closed, the item it
recurs (``· recurrence of td:<id> (…)``).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class DebtEntry:
    """One item line: its id, whether it is ticked, and its text."""

    id: str
    done: bool
    #: The line without the checkbox and the id marker.
    text: str

    LINE = re.compile(
        r"^- \[(?P<done>[ xX])\] (?P<text>.*?)\s*<!-- td:(?P<id>[0-9a-f]+) -->\s*$"
    )
    WHERE = re.compile(r" — `(?P<where>[^`]+)` · ")
    PR = re.compile(r" · from #(?P<pr>\d+)\b")
    RECURS = re.compile(r" · recurrence of td:(?P<id>[0-9a-f]+)(?: \([^)]*\))?")
    WHY = re.compile(r"\((?P<why>fixed in #\d+|obsolete: file removed)\)$")

    @classmethod
    def parse(cls, line: str) -> DebtEntry | None:
        """Return the entry ``line`` holds, or ``None`` when it is no item line."""
        found = cls.LINE.match(line)
        if not found:
            return None
        return cls(found["id"], found["done"] != " ", found["text"])

    @property
    def path(self) -> str:
        """The file it is about (no line number); empty for a file-less finding."""
        found = self.WHERE.search(self.text)
        return re.sub(r":\d+$", "", found["where"]) if found else ""

    @property
    def pr(self) -> int:
        """The PR it was found on; 0 when the line names none."""
        found = self.PR.search(self.text)
        return int(found["pr"]) if found else 0

    @property
    def family(self) -> str:
        """The id of the finding it is: its own, or the one it is a recurrence of."""
        found = self.RECURS.search(self.text)
        return found["id"] if found else self.id

    @property
    def closed_by(self) -> str:
        """Why a ticked item is closed: ``fixed in #N``, ``obsolete: file removed``, or
        ``ticked by hand``."""
        found = self.WHY.search(self.RECURS.sub("", self.text))
        return found["why"] if found else "ticked by hand"

    def ticked(self, note: str) -> str:
        """Return the line ticked, ``note`` appended."""
        return f"- [x] {self.text} {note} <!-- td:{self.id} -->"
