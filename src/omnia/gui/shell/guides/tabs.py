"""A guide page as tabs: one per top-level (``##``) section, read inside the settings window.

Decision items 14 and 15: a guide opens inside the pane of what it explains, and reads as tabs,
one per ``##`` section, labelled with the section's heading, in the language of Omnia's one
EN | VI switch. The first tab is the one shown. A ``###`` stays inside its section's tab, as a
heading of its own. The page's title (``#``) is not drawn: the pane already names the feature.
What comes before the first section — a guide's lead line and its picture — opens the first
tab. A page with no ``##`` at all is one tab, named after its title. The page is cut by
:class:`~omnia.core.language.guides.GuideSections`, the splitter the Assistant indexes with, so a tab and
a cited section are the same thing.

The page's images are drawn from the guide's own files (``data:`` URIs), under the catalog's
rule (``GuideCatalog.image``): nothing outside the guides is read. In Anki's dark theme a
picture with a dark sibling (``05-result.dark.png`` beside ``05-result.png``) is drawn as that
sibling (``GuideCatalog.dark_variant``), so a guide's pictures match the window around them.

Given the learner's settings (``yours``), a default the page quotes is followed by the learner's
own value where they changed it (:class:`~omnia.core.language.guides.GuideDefaults`).

Pure: no ``aqt``/``anki`` at import; Anki's theme is asked when the page is drawn, unless the
caller says it.
"""

from __future__ import annotations

import base64
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.guides import (
    IMAGE_TYPES,
    GuideCatalog,
    GuideDefaults,
    GuideDocument,
    GuideSections,
    SettingValues,
)
from omnia.core.language.i18n import t
from omnia.gui.shell.guides.markdown import GuideMarkdown
from omnia.gui.shell.kit.assets import read_asset

logger = get_logger()


class GuideTabs:
    """One guide page, split into tabs and drawn as HTML for the page.

    Args:
        catalog: Where the page's images are read from, under its rule.
        document: The page.
        dark: Draw each picture's dark sibling where there is one; None: when Anki's theme
            is dark.
        yours: Reads the learner's settings, to write their value after each default the page
            quotes that they changed; None: the defaults only.
    """

    def __init__(
        self,
        catalog: GuideCatalog,
        document: GuideDocument,
        *,
        dark: Optional[bool] = None,
        yours: Optional[SettingValues] = None,
    ) -> None:
        self._catalog = catalog
        self._document = document
        self._dark = dark
        self._yours = yours

    @staticmethod
    def script() -> str:
        """The page script that lays a payload out as tabs (``web/tabs.js``).

        ``OmniaGuideTabs.draw(container, payload, options)``: shared by the settings page's
        guide reader and the Assistant's source reader, so a guide reads the same in both.
        """
        return read_asset(__file__, "web", "tabs.js")

    @staticmethod
    def css() -> str:
        """The sheet the tabs and the page in them are drawn with (``web/tabs.css``)."""
        return read_asset(__file__, "web", "tabs.css")

    def payload(
        self, language: str, *, section: int = 0, heading: int = -1
    ) -> dict[str, Any]:
        """The page in ``language`` (in English when it has no such version), as tabs.

        Args:
            language: The reader's language.
            section: The tab to open on (a link's ``GuideLink.section``); the first when out
                of range.
            heading: The heading of that tab to scroll to (``GuideLink.heading``); ``-1``: its
                top.

        Returns:
            ``{"path", "title", "fallback", "tabs": [{"title", "html"}], "initialTab",
            "anchor"}``: the page's catalog path (what a link on it is resolved against), its
            title, whether it is shown in English for want of a translation, its tabs, the tab
            to open on, and the anchor of the heading to scroll to ("" for the tab's top), named
            in the language shown.
        """
        shown = language if language in self._document.texts else "en"
        text = self._document.text_in(shown)
        if self._yours is not None:
            text = GuideDefaults(self._yours).annotate(text)
        title, sections = GuideSections.split(text)
        dark = _night_mode() if self._dark is None else self._dark
        markdown = GuideMarkdown(image=lambda source: self._image(source, dark))
        initial = section if 0 <= section < len(sections) else 0
        return {
            "path": self._document.path,
            "title": title,
            "fallback": shown != language,
            "tabs": [
                {
                    "title": part.title or title or t("Guide", "Hướng dẫn"),
                    "html": markdown.html(part.markdown),
                }
                for part in sections
            ],
            "initialTab": initial,
            "anchor": (
                GuideSections.anchor(text, initial, heading)
                if initial == section
                else ""
            ),
        }

    def _image(self, source: str, dark: bool) -> Optional[str]:
        """A ``data:`` URI of the image ``source`` names (its dark sibling when ``dark`` and
        there is one), or None when it may not be shown."""
        file = (
            self._catalog.dark_variant(self._document, source) if dark else None
        ) or self._catalog.image(self._document, source)
        if file is None:
            return None
        try:
            data = file.read_bytes()
        except OSError as exc:
            logger.warning("guides: cannot read the image %s: %s", file, exc)
            return None
        encoded = base64.b64encode(data).decode("ascii")
        return f"data:{IMAGE_TYPES[file.suffix.lower()]};base64,{encoded}"


def _night_mode() -> bool:
    """Whether Anki draws its dark theme now (False where there is no Anki to ask)."""
    try:
        from aqt.theme import theme_manager

        return bool(theme_manager.night_mode)
    # Boundary: headless (tests, tools) there is no theme; the light pictures are drawn.
    except Exception:
        return False
