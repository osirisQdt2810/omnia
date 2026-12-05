"""A guide page as tabs: one per top-level (``##``) section, read inside the settings window.

Decision items 14 and 15: a guide opens inside the pane of what it explains, and reads as tabs,
one per ``##`` section, labelled with the section's heading, in the language of Omnia's one
EN | VI switch. The first tab is the one shown. A ``###`` stays inside its section's tab, as a
heading of its own. The page's title (``#``) is not drawn: the pane already names the feature.
What comes before the first section — a guide's lead line and its picture — opens the first
tab. A page with no ``##`` at all is one tab, named after its title. The page is cut by
:class:`~omnia.core.guides.GuideSections`, the splitter the Assistant indexes with, so a tab and
a cited section are the same thing.

The page's images are drawn from the guide's own files (``data:`` URIs), under the catalog's
rule (``GuideCatalog.image``): nothing outside the guides is read.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import base64
from typing import Any, Optional

from omnia.core.guides import IMAGE_TYPES, GuideCatalog, GuideDocument, GuideSections
from omnia.core.i18n import t
from omnia.core.logging import get_logger
from omnia.gui.assets import read_asset
from omnia.gui.guides.markdown import GuideMarkdown

logger = get_logger()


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
    def script() -> str:
        """The page script that lays a payload out as tabs (``web/guide_tabs.js``).

        ``OmniaGuideTabs.draw(container, payload, options)``: shared by the settings page's
        guide reader and the Assistant's source reader, so a guide reads the same in both.
        """
        return read_asset(__file__, "web", "guide_tabs.js")

    @staticmethod
    def css() -> str:
        """The sheet the tabs and the page in them are drawn with (``web/guide_tabs.css``)."""
        return read_asset(__file__, "web", "guide_tabs.css")

    def payload(self, language: str) -> dict[str, Any]:
        """The page in ``language`` (in English when it has no such version), as tabs.

        Returns:
            ``{"path", "title", "fallback", "tabs": [{"title", "html"}]}``: the page's catalog
            path (what a link on it is resolved against), its title, whether it is shown in
            English for want of a translation, and its tabs, the first one first.
        """
        shown = language if language in self._document.texts else "en"
        title, sections = GuideSections.split(self._document.text_in(shown))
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
