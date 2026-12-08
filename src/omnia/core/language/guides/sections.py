"""A guide page cut into its top-level (``##``) sections: what a tab is, and what is cited.

Two readers split a guide and must split it identically: the guide reader in a pane draws one
tab per section (``gui/shell/guides/tabs.py``), and the Assistant indexes one passage per section and
cites it by its index (``core/intelligence/assistant``). A citation's section index is the tab the reader
opens, so the two cannot each keep their own splitter: this is the one.

The rules: the page's title is its first ``#``; each ``##`` starts a section, named by its
heading's words; a ``###`` stays inside its section; what comes before the first ``##`` (a lead
line, a picture) opens the first section; a page with no ``##`` is one section with no title. A
``#`` or ``##`` inside fenced code is code, not a heading.

A link may name a heading of another page by its anchor (``glossary/README.md#typing-box``):
:meth:`GuideSections.find` places it as a section and a heading inside it, and
:meth:`GuideSections.anchor` names that same place in another language's version of the page,
whose headings are worded differently but come in the same order. An anchor is the heading's
words as GitHub spells it (:meth:`GuideSections.slug`), so the same link works there too.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

_TITLE = re.compile(r"^ {0,3}#\s+(.*?)(?:\s+#+)?\s*$")
_SECTION = re.compile(r"^ {0,3}##\s+(.*?)(?:\s+#+)?\s*$")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")

#: Any heading line (``#`` to ``######``): its marks, and its words. The guide renderer
#: (``gui/shell/guides/markdown.py``) draws exactly these as headings.
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")

#: Inline code and links, as the guides write them. The guide renderer
#: (``gui/shell/guides/markdown.py``) reads the same two shapes, so they are defined once, here.
CODE = re.compile(r"(`+)(.+?)\1")
LINK = re.compile(r'(!?)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)')
#: A hidden note in a guide's prose, such as the setting a default names
#: (``(21 days by default)<!-- setting: word_mastery.unlock_stability_days -->``): never drawn by
#: the guide renderer, never indexed by the Assistant.
COMMENT = re.compile(r"<!--.*?-->")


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

    @staticmethod
    def slug(words: str) -> str:
        """A heading's anchor, as GitHub spells it: ``Ease / grade buttons`` → ``ease--grade-buttons``.

        Lowercase, every mark but letters, digits, ``-`` and ``_`` dropped, each space a ``-``.
        Letters of any script are kept (``Ô gõ`` → ``ô-gõ``).
        """
        plain = GuideSections.heading_words(words).lower()
        return re.sub(r"[^\w\- ]", "", plain).replace(" ", "-")

    @staticmethod
    def find(text: str, anchor: str) -> Optional[tuple[int, int]]:
        """Where the heading ``anchor`` names is on the page ``text``, or None.

        Returns:
            ``(section, heading)``: the section's index, and the heading's index among the
            headings inside that section (``-1`` when the anchor names the section itself).
        """
        if not anchor:
            return None
        _title, sections = GuideSections.split(text)
        for index, section in enumerate(sections):
            if section.title and GuideSections.slug(section.title) == anchor:
                return index, -1
            for place, words in enumerate(GuideSections.headings(section.markdown)):
                if GuideSections.slug(words) == anchor:
                    return index, place
        return None

    @staticmethod
    def anchor(text: str, section: int, heading: int) -> str:
        """The anchor of heading ``heading`` in section ``section`` of ``text``; "" for none.

        The place :meth:`find` returned, named on another version of the page.
        """
        if heading < 0:
            return ""
        words = GuideSections.heading_at(text, section, heading)
        return GuideSections.slug(words) if words else ""

    @staticmethod
    def heading_at(text: str, section: int, heading: int) -> str:
        """The words of heading ``heading`` in section ``section`` of ``text``; "" for none.

        ``heading`` ``-1`` is the section's own heading (its tab's title).
        """
        _title, sections = GuideSections.split(text)
        if not 0 <= section < len(sections):
            return ""
        if heading < 0:
            return sections[section].title
        headings = GuideSections.headings(sections[section].markdown)
        return headings[heading] if heading < len(headings) else ""

    @staticmethod
    def headings(markdown: str) -> list[str]:
        """The words of every heading in ``markdown``, in order, outside fenced code."""
        found: list[str] = []
        fenced = False
        for line in markdown.splitlines():
            if _FENCE.match(line):
                fenced = not fenced
                continue
            match = None if fenced else HEADING.match(line)
            if match is not None:
                found.append(GuideSections.heading_words(match.group(2)))
        return found
