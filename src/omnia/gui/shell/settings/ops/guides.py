"""Guides read inside the pane that asked for them, and the links they follow (:class:`GuideOps`)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.language import i18n
from omnia.core.language.guides import GuideCatalog, GuideDocument
from omnia.core.system import anki_compat
from omnia.gui.shell.guides.tabs import GuideTabs
from omnia.gui.shell.guides.your_values import YourValues
from omnia.gui.shell.settings.page import pane_guide

if TYPE_CHECKING:
    from omnia.gui.shell.settings.dialog import SettingsDialog

logger = get_logger()


class GuideOps:
    """The guide ops: a guide drawn as tabs in its pane, and a link followed from it.

    A part of the settings window, holding no state of its own: everything it reads and pushes
    goes through the window it serves. A page it draws writes the learner's own value after each
    default it quotes that they changed (:class:`YourValues`).
    """

    def __init__(self, window: SettingsDialog) -> None:
        self._window = window

    def on_guide(self, data: dict[str, Any]) -> dict[str, Any]:
        """A guide, read inside the pane that asked for it as tabs (decision items 14 and 15).

        Asked by a pane's Guide button — a feature's, a settings tab's, a sample's (its study
        guide, by its pane id) or another pane's that names a guide (Sync, Samples, the AI
        settings, by its pane id) — and by a sample feature's Details, by the feature's id. No
        window opens: the page draws the tabs in place of the pane's settings, with the way
        back.

        Returns:
            ``{"id", "name", "path", "title", "fallback", "tabs"}`` (``GuideTabs.payload``),
            or ``{}`` when there is no such guide.
        """
        wanted = str(data.get("id", ""))
        sample = self._window._samples.sample_of_pane(wanted)
        if sample is not None:
            return self._window._samples.guide(
                sample, i18n.language(), yours=self._yours()
            )
        pane = pane_guide(wanted)
        if pane is not None:
            return self._pane_guide(wanted, *pane)
        owner = self._window._plugin(wanted) or self._window._samples.feature(wanted)
        document = (
            self._window._guide_catalog.for_plugin(owner.guide)
            if owner is not None and owner.guide
            else None
        )
        if owner is None or document is None:
            return {}
        return {
            "id": owner.id,
            "name": owner.name or owner.id,
            **self._tabs(document).payload(i18n.language()),
        }

    def _pane_guide(self, pane_id: str, name: str, guide: str) -> dict[str, Any]:
        """The guide a pane that is not a feature's names (Sync, Samples, the AI settings)."""
        document = self._window._guide_catalog.for_plugin(guide)
        if document is None:
            return {}
        return {
            "id": pane_id,
            "name": name,
            **self._tabs(document).payload(i18n.language()),
        }

    def _tabs(self, document: GuideDocument) -> GuideTabs:
        """``document`` as tabs, with the learner's values beside the defaults it quotes."""
        return GuideTabs(self._window._guide_catalog, document, yours=self._yours())

    def _yours(self) -> YourValues:
        return YourValues(self._window._manager.config)

    def on_guide_link(self, data: dict[str, Any]) -> dict[str, Any]:
        """Follow a link on the guide page at ``path``: another page in place, or the browser.

        The catalog decides where it goes (``GuideCatalog.follow``): a web link opens in the
        browser, deferred off this bridge callback, and answers ``{}`` — from any guide, a
        sample's study guide included; a link to another guide page answers that page, drawn in
        the same place, on the tab and heading its ``#anchor`` names (a glossary term); anything
        else goes nowhere. A sample's study guide sits beside the guides, not among them: its
        links are read from the samples' folder (``GuideCatalog.follow_beside``).
        """
        href = str(data.get("href", ""))
        web = GuideCatalog.external(href)
        if web:
            from aqt.qt import QTimer

            QTimer.singleShot(0, lambda: anki_compat.open_external_url(web))
            return {}
        catalog = self._window._guide_catalog
        path = str(data.get("path", ""))
        current = catalog.document(path)
        if current is not None:
            link = catalog.follow(current, href)
        else:
            sample = self._window._samples.sample(path.split("/", 1)[0])
            if sample is None:
                return {}
            link = catalog.follow_beside(sample.directory.parent.name, path, href)
        if link.document is None:
            return {}
        return self._tabs(link.document).payload(
            i18n.language(), section=link.section, heading=link.heading
        )

    def on_guide_page(self, data: dict[str, Any]) -> dict[str, Any]:
        """The guide page at ``path`` (relative to the catalog), in the language now, or ``{}``.

        Asked when the page is drawn anew in another language while a page a link led to is
        read (``restoreGuide``, ``06-guide.js``): the page is read again from its path, as the
        link found it.
        """
        document = self._window._guide_catalog.document(str(data.get("path", "")))
        if document is None:
            return {}
        return self._tabs(document).payload(i18n.language())

    def show_guide(self, plugin_id: str) -> None:
        """Put feature ``plugin_id``'s pane on screen, reading its guide (a framed page's link)."""
        self._window.eval_js(
            f"window.omniaSettings.showGuide({json.dumps(plugin_id)});"
        )

    def show_guide_link(self, pane_id: str, path: str, href: str) -> None:
        """Follow a framed page's guide link over its pane ``pane_id`` (Memory Stages' terms).

        The page asks for it as a guide's own link does (``guide-link``, :meth:`on_guide_link`),
        read from the guide page at ``path``: the page it leads to is drawn over the pane, on
        the tab and heading the link names, and its way back returns to the framed page.
        """
        args = ", ".join(json.dumps(value) for value in (pane_id, path, href))
        self._window.eval_js(f"window.omniaSettings.showGuideLink({args});")
