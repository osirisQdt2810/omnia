"""A guide page cut into its top-level (``##``) sections: what a tab is, and what is cited.

Two readers split a guide and must split it identically: the guide reader in a pane draws one
tab per section (``gui/shell/guides/tabs.py``), and the Assistant indexes one passage per section and
cites it by its index (``core/intelligence/assistant``). A citation's section index is the tab the reader
opens, so the two cannot each keep their own splitter: this is the one.

The rules: the page's title is its first ``#``; each ``##`` starts a section, named by its
heading's words; a ``###`` stays inside its section; what comes before the first ``##`` (a lead
line, a picture) opens the first section; a page with no ``##`` is one section with no title. A
``#`` or ``##`` inside fenced code is code, not a heading.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_TITLE = re.compile(r"^ {0,3}#\s+(.*?)(?:\s+#+)?\s*$")
_SECTION = re.compile(r"^ {0,3}##\s+(.*?)(?:\s+#+)?\s*$")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")

#: Inline code and links, as the guides write them. The guide renderer
#: (``gui/shell/guides/markdown.py``) reads the same two shapes, so they are defined once, here.
CODE = re.compile(r"(`+)(.+?)\1")
LINK = re.compile(r'(!?)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)')


@dataclass(frozen=True)
class GuideSection:
    """One section of a guide: its heading's words, and its Markdown (without the heading)."""

    title: str
    markdown: str


class GuideSections:
    """Splits a guide page into its sections (see the module docstring)."""

    @staticmethod
    def split(text: str) -> tuple[str, list[GuideSection]]:
        """The page's title (its ``#``), and one section per ``##``, in order."""
        title = ""
        lead: list[str] = []
        sections: list[tuple[str, list[str]]] = []
        fenced = False
        for line in text.splitlines():
            if _FENCE.match(line):
                fenced = not fenced
            heading = None if fenced else _SECTION.match(line)
            first = None if fenced or title or sections else _TITLE.match(line)
            if heading is not None:
                sections.append((GuideSections.heading_words(heading.group(1)), []))
            elif first is not None:
                title = GuideSections.heading_words(first.group(1))
            elif sections:
                sections[-1][1].append(line)
            else:
                lead.append(line)
        if not sections:
            return title, [GuideSection("", "\n".join(lead).strip())]
        head, body = sections[0]
        sections[0] = (head, [*lead, "", *body])
        return title, [
            GuideSection(name, "\n".join(lines).strip()) for name, lines in sections
        ]

    @staticmethod
    def heading_words(text: str) -> str:
        """A heading's words without their Markdown marks: what a tab is labelled with."""
        text = LINK.sub(lambda match: match.group(2), text)
        text = CODE.sub(lambda match: match.group(2), text)
        return re.sub(r"(\*\*|__|\*|_)(?=\S)(.+?)(?<=\S)\1", r"\2", text).strip()
