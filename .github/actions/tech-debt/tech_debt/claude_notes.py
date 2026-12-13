"""The non-blocking notes of one Claude review comment (:class:`ClaudeNotes`).

The Claude review (``.github/workflows/reusable-pr-review.yml``) posts one PR comment per
shard whose first line is ``## Claude review: <shard>`` (``## Claude review`` before shards
existed). It is free text, but non-blocking findings sit under a heading that says so:
``### Non-blocking notes``, ``### Non-blocking nits (no fix required to merge)``, or a bold
line ``**Non-blocking notes**``. Each list item under it (``-``, ``*`` or ``1.``) is one note; the
section ends at the next heading or the ``VERDICT:`` line. A note counts only when it names a
file (a backticked path, ``path:line`` optional): a note about no file is not debt in a file.
The comment's ``Files reviewed`` section names what it covered (:meth:`ClaudeNotes.reviewed`)
and, for a delta review, opens with ``Delta review from <sha>.`` (:meth:`ClaudeNotes.delta`): a delta review covers only the
files changed since, so it supersedes an earlier review's notes on those files alone.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ClaudeNote:
    """One non-blocking note: its title, the file and line it names, and ``Nit`` or ``Note``."""

    title: str
    path: str
    line: str
    severity: str


class ClaudeNotes:
    """One Claude review comment, read for its non-blocking notes."""

    TITLE = re.compile(r"^## Claude review(?::\s*(?P<shard>\S+))?\s*$")
    HEADING = re.compile(r"^(?:#{2,6}\s+(?P<hash>.+?)|\*\*(?P<bold>[^*]+)\*\*:?)\s*$")
    NON_BLOCKING = re.compile(r"non-?blocking", re.IGNORECASE)
    REVIEWED = re.compile(r"files reviewed", re.IGNORECASE)
    NIT = re.compile(r"\bnits?\b", re.IGNORECASE)
    ITEM = re.compile(r"^(?:[-*]|\d+[.)])\s+(?P<text>\S.*)$")
    EXTENSIONS = "py|md|ya?ml|json|toml|js|mjs|ts|tsx|css|html|txt|proto|sh|ps1|cfg|ini|spec|lock"
    PATH = re.compile(
        rf"`(?P<path>[\w.\-/]+\.(?:{EXTENSIONS}))(?::(?P<line>\d+)[\d,\-–]*)?`"
    )
    #: A list item that is a bare path (no backticks), as a "Files reviewed" list may have.
    PLAIN_PATH = re.compile(
        rf"^(?:[-*]|\d+[.)])\s+(?P<path>[\w.\-/]+\.(?:{EXTENSIONS}))\s*$"
    )
    #: The line a delta review opens its "Files reviewed" section with (the review prompt
    #: in reusable-pr-review.yml asks for it exactly).
    DELTA = re.compile(r"^Delta review from [0-9a-f]{7,40}\.?$", re.IGNORECASE)
    LEADING_PATH = re.compile(r"^`[^`]+`\s*(?:—|–|--|-|:)\s*")
    BOLD = re.compile(r"^\*\*(.+?)\*\*")
    SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z`(])")
    LONGEST = 100

    def __init__(self, body: str) -> None:
        self._lines = (body or "").replace("\r", "").splitlines()

    @classmethod
    def shard(cls, body: str) -> str | None:
        """Return the comment's shard (``""`` before shards existed); ``None`` when it is not
        a Claude review comment."""
        first = (body or "").replace("\r", "").split("\n", 1)[0].rstrip()
        found = cls.TITLE.match(first)
        return (found["shard"] or "") if found else None

    def notes(self) -> list[ClaudeNote]:
        """Return every non-blocking note that names a file, in order."""
        notes: list[ClaudeNote] = []
        severity = ""
        current: list[str] = []

        def close() -> None:
            if current:
                note = self._note(" ".join(current), severity)
                if note is not None:
                    notes.append(note)
                current.clear()

        for raw in self._lines:
            line = raw.rstrip()
            heading = (
                self.HEADING.match(line.strip()) if not raw[:1].isspace() else None
            )
            if heading or line.startswith("VERDICT:"):
                close()
                text = (heading and (heading["hash"] or heading["bold"])) or ""
                in_section = bool(self.NON_BLOCKING.search(text))
                severity = (
                    ("Nit" if self.NIT.search(text) else "Note") if in_section else ""
                )
                continue
            if not severity:
                continue
            item = self.ITEM.match(line)
            if item:
                close()
                current.append(item["text"])
            elif current and raw[:1].isspace() and line.strip():
                current.append(line.strip())
            else:
                close()
        close()
        return notes

    def reviewed(self) -> set[str]:
        """Return the files the ``Files reviewed`` section lists; empty when it has none."""
        files: set[str] = set()
        for line in self._reviewed_section():
            files.update(found["path"] for found in self.PATH.finditer(line))
            plain = self.PLAIN_PATH.match(line)
            if plain:
                files.add(plain["path"])
        return files

    def delta(self) -> bool:
        """Whether the ``Files reviewed`` section has the ``Delta review from <sha>.`` line."""
        return any(self.DELTA.match(line) for line in self._reviewed_section())

    def _reviewed_section(self) -> list[str]:
        """The ``Files reviewed`` section's heading and lines, stripped."""
        found: list[str] = []
        inside = False
        for raw in self._lines:
            line = raw.strip()
            heading = self.HEADING.match(line) if not raw[:1].isspace() else None
            if heading or line.startswith("VERDICT:"):
                text = (heading and (heading["hash"] or heading["bold"])) or ""
                inside = bool(self.REVIEWED.search(text))
            if inside:
                found.append(line)
        return found

    def _note(self, text: str, severity: str) -> ClaudeNote | None:
        place = self.PATH.search(text)
        if place is None:
            return None
        return ClaudeNote(
            self._title(text), place["path"], place["line"] or "", severity
        )

    @classmethod
    def _title(cls, text: str) -> str:
        """The note's bold lead, else its first sentence, without a leading file reference."""
        bold = cls.BOLD.match(text)
        title = bold[1] if bold else text
        title = cls.LEADING_PATH.sub("", title.strip())
        title = cls.SENTENCE.split(title, maxsplit=1)[0].strip()
        if len(title) > cls.LONGEST:
            title = title[: cls.LONGEST - 1].rstrip() + "…"
        return title or "(untitled note)"
