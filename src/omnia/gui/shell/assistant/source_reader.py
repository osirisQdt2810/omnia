"""A cited section, opened in the pane's reader on its tab, and where its links and pane lead.

A chip under an answer names a guide page and a section index: the index
:class:`~omnia.core.language.guides.GuideSections` gave it, so it is the tab the reader opens. The page
is shown in Omnia's language, unless that translation has a different number of sections, in
which case the index would land on another section: then it is shown in the language of the
passage the model read.

"Open in its pane" goes where the guide belongs: a feature's guide to its pane (on its guide),
the AI settings' to their pane, Sync's to Sync, a sample's to its pane; a guide that belongs to
no pane (the local-server guide, the clippers) offers none.

Pure: no ``aqt``/``anki``. Sample guides come through the Sample Library's capability.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.intelligence.assistant.knowledge import SampleGuideSource
from omnia.core.language.guides import (
    GuideCatalog,
    GuideDocument,
    GuideSections,
    TitledGuide,
)
from omnia.core.language.i18n import DEFAULT_LANGUAGE
from omnia.gui.shell.guides.tabs import GuideTabs

#: Guides of Omnia's own panes, by guide folder: ``(pane id, script for its page)``.
_OMNIA_PANES = {
    "ai-settings": ("settings:AI", ""),
    "sync": ("omnia:sync", ""),
}


class SourceReader:
    """Opens cited sections for the reader (see the module docstring).

    Args:
        catalog: The bundled guides.
        lookup: ``core.components.services.lookup`` (the sample guides' capability).
        registry: The registered plugins by id (which feature a guide belongs to).
    """

    def __init__(
        self,
        catalog: GuideCatalog,
        lookup: Callable[[str], object | None],
        registry: Mapping[str, type[Any]],
    ) -> None:
        self._catalog = catalog
        self._lookup = lookup
        self._registry = registry

    def payload(
        self, ref: Mapping[str, Any], language: str, passage_language: str = ""
    ) -> dict[str, Any]:
        """The page ``ref`` names, as tabs, opened on its section (``{}`` when it is gone).

        Returns:
            ``GuideTabs.payload`` plus ``initialTab``, ``kind``, ``key`` and ``pane`` (whether
            "Open in its pane" goes anywhere).
        """
        kind, key = str(ref.get("kind", "")), str(ref.get("key", ""))
        found = self._document(kind, key, str(ref.get("path", "")))
        if found is None:
            return {}
        document, catalog = found
        shown = self._language(document, language, passage_language)
        heading = _int(ref.get("heading")) if "heading" in ref else -1
        payload = GuideTabs(catalog, document).payload(
            shown, section=_int(ref.get("section")), heading=heading
        )
        payload["fallback"] = shown != language
        return {
            **payload,
            "kind": kind,
            "key": key,
            "pane": self.pane(kind, key) is not None,
        }

    def follow(
        self, current: Mapping[str, Any], href: str, language: str
    ) -> dict[str, Any]:
        """Where a link on the page ``current`` (``{kind, key, path}``) goes.

        Returns:
            ``{"external": url}`` for a web link; the linked page's payload (on the tab and
            heading its ``#anchor`` names, else its first tab) for another guide page; ``{}``
            for a link that goes nowhere.
        """
        kind, key = str(current.get("kind", "")), str(current.get("key", ""))
        found = self._document(kind, key, str(current.get("path", "")))
        if found is None:
            return {}
        document, catalog = found
        link = catalog.follow(document, href)
        if link.external:
            return {"external": link.external}
        if link.document is None:
            return {}
        page = link.document
        target_key = page.path.split("/", 1)[0] if kind == "guide" else key
        return self.payload(
            {
                "kind": kind,
                "key": target_key,
                "path": page.path,
                "section": link.section,
                "heading": link.heading,
            },
            language,
        )

    def pane(self, kind: str, key: str) -> Optional[tuple[str, str]]:
        """Where "Open in its pane" goes: ``("plugin", id)``, ``(pane id, script)``, or None."""
        if kind == "sample" and key:
            return ("sample:" + key, "")
        if kind != "guide":
            return None
        if key in _OMNIA_PANES:
            return _OMNIA_PANES[key]
        for plugin_id, cls in sorted(self._registry.items()):
            if key and getattr(cls, "guide", "") == key:
                return ("plugin", plugin_id)
        return None

    # --- helpers ------------------------------------------------------------------------
    def _document(
        self, kind: str, key: str, path: str
    ) -> Optional[tuple[GuideDocument, GuideCatalog]]:
        if kind == "guide":
            document = self._catalog.document(path)
            return (document, self._catalog) if document is not None else None
        if kind == "sample":
            guide = self._sample(key)
            if guide is None:
                return None
            # Its pictures and links are read beside it, never outside the samples.
            return guide.document, GuideCatalog(guide.document.directory.parent)
        return None

    def _sample(self, key: str) -> Optional[TitledGuide]:
        shelf: Any = self._lookup(SampleGuideSource.CAPABILITY)
        if shelf is None:
            return None
        return next((g for g in shelf.guides() if g.key == key), None)

    @staticmethod
    def _language(document: GuideDocument, language: str, passage: str) -> str:
        """Omnia's language, unless its translation's sections would not line up."""
        shown = language if language in document.texts else DEFAULT_LANGUAGE
        if not passage or passage == shown or passage not in document.texts:
            return shown
        counts = {
            code: len(GuideSections.split(document.texts[code])[1])
            for code in (shown, passage)
        }
        return shown if counts[shown] == counts[passage] else passage


def _int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
