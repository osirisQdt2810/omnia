"""The findings CodeRabbit writes only in a review's BODY (:class:`ReviewBody`), never as a thread.

A finding on a line outside the PR's diff cannot be an inline thread, so CodeRabbit lists it in
the formal review's body; its nitpicks can land there too, and when a review has many comments
CodeRabbit keeps only the Critical ones inline and lists every other severity in the body.
Three layouts are read:

- the current one: groups ``<details><summary><sub><picture>… alt="Outside diff" …</picture>
  </sub> 1</summary>`` (or ``alt="Nitpick"``, ``alt="Minor"`` …), each holding ``<li>`` entries
  ``<div><strong>Title.</strong></div><div><code>path</code>, lines <code>236</code> ·
  <strong>…</strong></div>``. An entry linking to an inline thread (``#discussion_r…``) is that
  thread, not a body finding, and is skipped. The severity is a label in the entry's own meta
  line, else its group's when the group is a severity; an "Outside diff" entry without a label
  has none (``""``). Entries straight under ``## Actionable comments``, before any group, are
  read too (section ``actionable``). The meta line now usually carries no label at all
  (``path, lines N · 🎯 <category> · ⚡ <effort>``): such an entry is named by its section
  (:attr:`BodyFinding.label`), and only a thread on it, when there is one, has a severity.
- the severity sections (a review with many comments): ``<summary><picture>…</picture> Major
  comments: 21</summary>`` (likewise ``Minor``, ``Nitpick`` …), a ``<summary>path: n</summary>``
  per file, and entries ``\\`80-80\\`: **<picture>…</picture> Major** · **Category** · **Effort**``
  whose ``**Title.**`` is the next bold line; the entry's own label wins over its section's.
  Beside them, ``<summary>Advisory architecture findings (5)</summary>`` lists file-less
  entries ``- **Minor** — text``, and ``### Architecture review (3)`` rows between
  ``<!-- actionable-architecture-row:start -->`` markers open with a severity badge
  (``alt="Major"``) then the text (both section ``architecture``, no path; the title is the
  text's first sentence).
- the older one: ``<summary>⚠️ Outside diff range comments (1)</summary>`` and
  ``<summary>🧹 Nitpick comments (2)</summary>`` sections, a ``<summary>path (n)</summary>``
  per file and entries ``\\`236-240\\`: _⚠️ Potential issue_ | _🟠 Major_`` with a
  ``**Title**``.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from review_gate.sources.hosted.coderabbit.severity import SeverityLabel


@dataclass(frozen=True)
class BodyFinding:
    """One finding listed in a review body."""

    #: Critical, Major, Minor, Trivial or Nitpick; empty when the entry carries no label.
    severity: str
    title: str
    path: str
    #: The first line of the range it is about; empty when unknown.
    line: str
    #: ``outside-diff``, ``nitpick``, ``actionable``, or the group's label in lower case.
    section: str

    @property
    def label(self) -> str:
        """The severity, else what its section says about it: ``Outside diff (no severity)``
        or ``Actionable (no severity)`` (CodeRabbit listed it as actionable)."""
        if self.severity:
            return self.severity
        if self.section == "outside-diff":
            return "Outside diff (no severity)"
        return "Actionable (no severity)"


class ReviewBody:
    """One CodeRabbit review body, read for the findings it lists outside any thread."""

    LABELS = ("Critical", "Major", "Minor", "Trivial", "Nitpick")
    GROUP = re.compile(
        r"<summary><sub><picture>[^\n]*?alt=\"([^\"]+)\"[^\n]*?</picture></sub>\s*\d+</summary>"
    )
    ENTRY = re.compile(
        r"<li><div><strong>(?P<title>[^\n]*?)</strong></div>\s*"
        r"<div><code>(?P<path>[^<\n]+)</code>, lines? <code>(?P<lines>[^<\n]+)</code>"
        r"(?P<meta>[^\n]*?)</div>"
    )
    META_LABEL = re.compile(
        r"(?:alt=\"|<strong>[^<A-Za-z]*)(Critical|Major|Minor|Trivial|Nitpick)\b",
        re.IGNORECASE,
    )
    LEGACY_SECTION = re.compile(
        r"<summary>[^<\n]*?(Outside diff range|Nitpick) comments \(\d+\)</summary>"
    )
    #: Where an older layout's section ends: the next section's summary.
    LEGACY_END = re.compile(
        r"<summary>[^<\n]*?(?:comments \(\d+\)|Review details|Additional comments)"
    )
    LEGACY_FILE = re.compile(r"<summary>`?([^<`\n]+?)`? \(\d+\)</summary>")
    LEGACY_ENTRY = re.compile(r"^`(\d+)(?:[-–]\d+)?`:\s*(.*)$")
    SECTION = re.compile(
        r"<summary>[^\n]*?(Critical|Major|Minor|Trivial|Nitpick) comments: \d+</summary>"
    )
    SECTION_FILE = re.compile(r"<summary>`?([^<>`\n]+?)`?: \d+</summary>")
    ADVISORY = re.compile(
        r"<summary>Advisory architecture findings \(\d+\)</summary>(?P<list>.*?)</details>",
        re.DOTALL,
    )
    ADVISORY_ENTRY = re.compile(
        r"^- \*\*(Critical|Major|Minor|Trivial|Nitpick)\*\*\s*(?:—|–|-)\s*(.+)$",
        re.MULTILINE,
    )
    ARCHITECTURE_ROW = re.compile(
        r"<!-- actionable-architecture-row:start -->(?P<row>.*?)"
        r"<!-- actionable-architecture-row:end -->",
        re.DOTALL,
    )
    ROW_BADGE = re.compile(
        r"alt=\"(Critical|Major|Minor|Trivial|Nitpick)\"[^\n]*?</sub>(?P<text>.*)",
        re.DOTALL,
    )
    SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z`(])")
    ACTIONABLE = re.compile(r"^## Actionable comments\s*$", re.MULTILINE)
    BOLD = re.compile(r"\*\*(.+?)\*\*")
    TAG = re.compile(r"<[^>]+>")

    def __init__(self, body: str) -> None:
        self._body = body or ""

    def findings(self) -> list[BodyFinding]:
        """Return every body-only finding, in the order the body lists them."""
        return (
            self._current() + self._sections() + self._architecture() + self._legacy()
        )

    @staticmethod
    def key(path: str, title: str) -> tuple[str, str]:
        """The path and title a thread and a body entry share: markup (backticks, bold),
        case and a closing period dropped, so ``Use `x`.`` in a thread matches ``Use x`` in a
        body. A body entry with the key of a CodeRabbit thread is that thread."""
        text = re.sub(r"[`*]", "", title)
        return path, " ".join(text.split()).casefold().rstrip(".")

    def blocking(self) -> list[BodyFinding]:
        """Return the findings labelled Critical or Major."""
        return [f for f in self.findings() if f.severity in SeverityLabel.BLOCKING]

    def unlabelled(self) -> list[BodyFinding]:
        """Return the findings that carry no severity: they never block, but are shown."""
        return [f for f in self.findings() if not f.severity]

    def _current(self) -> list[BodyFinding]:
        groups = list(self.GROUP.finditer(self._body))
        found: list[BodyFinding] = []
        heading = self.ACTIONABLE.search(self._body)
        if heading:
            stop = groups[0].start() if groups else len(self._body)
            found += self._entries(heading.end(), stop, "", "actionable")
        for index, group in enumerate(groups):
            end = groups[index + 1].start() if index + 1 < len(groups) else None
            label = group[1].strip()
            fallback = label.capitalize() if label.capitalize() in self.LABELS else ""
            section = label.lower().replace(" ", "-")
            found += self._entries(
                group.end(), end or len(self._body), fallback, section
            )
        return found

    def _entries(
        self, start: int, stop: int, fallback: str, section: str
    ) -> list[BodyFinding]:
        found = []
        for entry in self.ENTRY.finditer(self._body, start, stop):
            own = self.META_LABEL.search(entry["meta"])
            line = re.search(r"\d+", entry["lines"])
            found.append(
                BodyFinding(
                    own[1].capitalize() if own else fallback,
                    self._text(entry["title"]),
                    self._text(entry["path"]),
                    line[0] if line else "",
                    section,
                )
            )
        return found

    def _sections(self) -> list[BodyFinding]:
        sections = list(self.SECTION.finditer(self._body))
        found: list[BodyFinding] = []
        for index, section in enumerate(sections):
            end = (
                sections[index + 1].start()
                if index + 1 < len(sections)
                else len(self._body)
            )
            text = self._body[section.end() : end]
            found += self._section_entries(text, section[1].capitalize())
        return found

    def _section_entries(self, text: str, fallback: str) -> list[BodyFinding]:
        """The entries of one severity section. A classification label
        (``**Sensitive Data Exposure**``) may come before an entry's real title, so the
        title is the last bold line before its prose."""
        found: list[BodyFinding] = []
        path = ""
        pending: tuple[str, str] | None = None
        bolds: list[str] = []
        for raw in [*text.splitlines(), "<end>"]:
            line = raw.strip()
            if pending is not None:
                title = self.BOLD.fullmatch(line)
                if title and "<" not in title[1]:
                    bolds.append(title[1])
                    continue
                if not line or (not bolds and line != "<end>"):
                    continue
                if bolds:
                    number, rest = pending
                    found.append(
                        BodyFinding(
                            SeverityLabel.label(rest) or fallback,
                            self._text(bolds[-1]),
                            path,
                            number,
                            fallback.lower(),
                        )
                    )
                pending, bolds = None, []
            header = self.SECTION_FILE.search(line)
            if header:
                path = header[1].strip()
                continue
            entry = self.LEGACY_ENTRY.match(line)
            if entry:
                pending = (entry[1], entry[2])
        return found

    def _architecture(self) -> list[BodyFinding]:
        """The file-less architecture findings: advisory list entries and review rows."""
        found: list[tuple[str, str]] = []
        block = self.ADVISORY.search(self._body)
        if block:
            found += [(e[1], e[2]) for e in self.ADVISORY_ENTRY.finditer(block["list"])]
        for row in self.ARCHITECTURE_ROW.finditer(self._body):
            badge = self.ROW_BADGE.search(row["row"])
            if badge:
                found.append((badge[1], self._text(badge["text"])))
        return [
            BodyFinding(
                severity.capitalize(),
                self._text(self.SENTENCE.split(text.strip(), maxsplit=1)[0]),
                "",
                "",
                "architecture",
            )
            for severity, text in found
        ]

    def _legacy(self) -> list[BodyFinding]:
        found: list[BodyFinding] = []
        for section in self.LEGACY_SECTION.finditer(self._body):
            nitpick = section[1] == "Nitpick"
            stop = self.LEGACY_END.search(self._body, section.end())
            text = self._body[section.end() : stop.start() if stop else None]
            path = ""
            pending: tuple[str, str] | None = None
            for raw in text.splitlines():
                line = raw.strip()
                if pending is not None:
                    if not line:
                        continue
                    title = self.BOLD.search(line)
                    found.append(self._legacy_finding(pending, title, path, nitpick))
                    pending = None
                    continue
                header = self.LEGACY_FILE.search(line)
                if header:
                    path = header[1].strip()
                    continue
                entry = self.LEGACY_ENTRY.match(line)
                if not entry:
                    continue
                title = self._legacy_title(entry[2])
                if title is None:
                    pending = (entry[1], entry[2])
                else:
                    found.append(
                        self._legacy_finding((entry[1], entry[2]), title, path, nitpick)
                    )
        return found

    def _legacy_title(self, rest: str) -> re.Match[str] | None:
        """The ``**Title**`` on an entry's line, past its labels; ``None`` when on the next line."""
        for bold in self.BOLD.finditer(rest):
            if not SeverityLabel.label(bold[0]):
                return bold
        return None

    def _legacy_finding(
        self,
        entry: tuple[str, str],
        title: re.Match[str] | None,
        path: str,
        nitpick: bool,
    ) -> BodyFinding:
        line, rest = entry
        severity = SeverityLabel.label(rest) or ("Nitpick" if nitpick else "")
        name = self._text(title[1]) if title else "(untitled comment)"
        return BodyFinding(
            severity, name, path, line, "nitpick" if nitpick else "outside-diff"
        )

    @classmethod
    def _text(cls, fragment: str) -> str:
        """Return an HTML fragment as plain text on one line."""
        text = html.unescape(cls.TAG.sub("", fragment))
        return " ".join(text.split())[:120]
