"""The findings a CodeRabbit review carries in its body (:class:`ReviewBody`).

Most findings are inline comments. One that CodeRabbit cannot anchor to a changed line is listed
in the review's body instead, and would pass a gate that reads inline comments only. Two layouts:

- the current one: one ``<details>`` section per severity badge
  (``<img … alt="Major" …></picture></sub> 2</summary>``), listing its findings as ``<li>``
  items. An item marked ``actionable-inline`` is an inline comment (read there); an
  ``actionable-architecture-row`` is a design note on the whole change, not a finding on a line;
- the older one: an "Outside diff range comments" section whose findings carry the same labels
  as inline comments (``_🟠 Major_``).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import html
import re

from scripts.ci.review_gate.coderabbit.severity import SeverityLabel
from scripts.ci.review_gate.outcome import Finding


class ReviewBody:
    """One review's body, read for the Critical, Major and Minor findings it alone carries."""

    BADGE = re.compile(
        r'alt="(Critical|Major|Minor)"[^\n]*?</sub>\s*\d+\s*</summary>(.*?)</details>',
        re.IGNORECASE | re.DOTALL,
    )
    ITEM = re.compile(r"<li>(.*?)</li>", re.DOTALL)
    #: Items found elsewhere (inline comments) or not findings on a line (design notes).
    SKIPPED = ("actionable-inline", "actionable-architecture-row")
    LINK = re.compile(r'<a href="([^"]+)">(.*?)</a>', re.DOTALL)
    TAG = re.compile(r"<[^>]+>")
    OUTSIDE_DIFF = re.compile(
        r"Outside diff range comments(.*?)(?=<summary>[^<]*(?:Nitpick|Review details)|\Z)",
        re.DOTALL,
    )
    BOLD = re.compile(r"\*\*(.+?)\*\*")

    def __init__(self, body: str, url: str) -> None:
        self._body = body
        self._url = url

    def findings(self) -> list[Finding]:
        """Return the blocking findings listed only in the body, in both layouts."""
        return self._badge_items() + self._outside_diff()

    def _badge_items(self) -> list[Finding]:
        found = []
        for severity, section in self.BADGE.findall(self._body):
            for item in self.ITEM.findall(section):
                if any(mark in item for mark in self.SKIPPED):
                    continue
                link = self.LINK.search(item)
                title = self._text(link[2] if link else item)
                url = html.unescape(link[1]) if link else self._url
                found.append(Finding(severity.capitalize(), title[:120], url))
        return found

    def _outside_diff(self) -> list[Finding]:
        section = self.OUTSIDE_DIFF.search(self._body)
        if section is None:
            return []
        found = []
        for line in section[1].splitlines():
            severity = SeverityLabel.blocking(line)
            if severity:
                bold = self.BOLD.search(line)
                title = bold[1] if bold else self._text(line)
                found.append(Finding(severity, title.strip()[:120], self._url))
        return found

    @classmethod
    def _text(cls, fragment: str) -> str:
        return " ".join(html.unescape(cls.TAG.sub("", fragment)).split())
