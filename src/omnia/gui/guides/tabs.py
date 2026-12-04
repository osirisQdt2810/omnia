"""A guide page as tabs: one per top-level (``##``) section, read inside the settings window.

Decision items 14 and 15: a guide opens inside the pane of what it explains, and reads as tabs,
one per ``##`` section, labelled with the section's heading, in the language of Omnia's one
EN | VI switch. The first tab is the one shown. A ``###`` stays inside its section's tab, as a
heading of its own. The page's title (``#``) is not drawn: the pane already names the feature.
What comes before the first section — a guide's lead line and its picture — opens the first
tab. A page with no ``##`` at all is one tab, named after its title.

The page's images are drawn from the guide's own files (``data:`` URIs), under the catalog's
rule (``GuideCatalog.image``): nothing outside the guides is read.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.i18n import t
from omnia.core.logging import get_logger
from omnia.gui.guides.catalog import IMAGE_TYPES, GuideCatalog, GuideDocument
from omnia.gui.guides.markdown import GuideMarkdown, plain

logger = get_logger()

_TITLE = re.compile(r"^ {0,3}#\s+(.*?)(?:\s+#+)?\s*$")
_SECTION = re.compile(r"^ {0,3}##\s+(.*?)(?:\s+#+)?\s*$")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")


@dataclass(frozen=True)
class GuideSection:
    """One tab of a guide: its heading's words, and its Markdown (without the heading)."""

    title: str
    markdown: str


class GuideTabs:
    """One guide page, split into tabs and drawn as HTML for the page.

    Args:
        catalog: Where the page's images are read from, under its rule.
        document: The page.
    """

    def __init__(self, catalog: GuideCatalog, document: GuideDocument) -> None:
        self._catalog = catalog
        self._document = document

    @staticmethod
    def sections(text: str) -> tuple[str, list[GuideSection]]:
        """The page's title (its ``#``), and one section per ``##``, in order.

        A ``#`` or ``##`` inside fenced code is code, not a heading. What comes before the first
        ``##`` opens the first section; a page without one is a single section with no title.
        """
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
                sections.append((plain(heading.group(1)), []))
            elif first is not None:
                title = plain(first.group(1))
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

    def payload(self, language: str) -> dict[str, Any]:
        """The page in ``language`` (in English when it has no such version), as tabs.

        Returns:
            ``{"path", "title", "fallback", "tabs": [{"title", "html"}]}``: the page's catalog
            path (what a link on it is resolved against), its title, whether it is shown in
            English for want of a translation, and its tabs, the first one first.
        """
        shown = language if language in self._document.texts else "en"
        title, sections = self.sections(self._document.text_in(shown))
        markdown = GuideMarkdown(image=self._image)
        return {
            "path": self._document.path,
            "title": title,
            "fallback": shown != language,
            "tabs": [
                {
                    "title": section.title or title or t("Guide", "Hướng dẫn"),
                    "html": markdown.html(section.markdown),
                }
                for section in sections
            ],
        }

    def _image(self, source: str) -> Optional[str]:
        """A ``data:`` URI of the image ``source`` names, or None when it may not be shown."""
        file = self._catalog.image(self._document, source)
        if file is None:
            return None
        try:
            data = file.read_bytes()
        except OSError as exc:
            logger.warning("guides: cannot read the image %s: %s", file, exc)
            return None
        encoded = base64.b64encode(data).decode("ascii")
        return f"data:{IMAGE_TYPES[file.suffix.lower()]};base64,{encoded}"
