"""The Details window a settings card opens: one feature's guide, in English or Vietnamese.

Qt glue only. Which page a link leads to, which files may be read and which language is
remembered are decided by :mod:`omnia.gui.guides.catalog`, which tests headless; the page
itself is drawn by the shared :class:`~omnia.gui.guides.view.GuideView`, so it reads like the
Sample Library's study guides.

Non-modal: a guide is read beside the thing it explains, so the settings page (and Anki behind
it) stays usable while it is open.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from aqt.qt import QDialog, QDialogButtonBox, QLabel, Qt, QVBoxLayout, QWidget

from omnia.core import anki_compat
from omnia.core.logging import get_logger
from omnia.gui.guides.catalog import GuideCatalog, GuideDocument, GuideLanguage
from omnia.gui.guides.view import GuideView
from omnia.gui.widgets import hint_label

if TYPE_CHECKING:
    from omnia.core.config import ConfigRepository
    from omnia.core.plugin import FeaturePlugin

logger = get_logger()


class GuideDialog(QDialog):
    """One guide, its pages reached by their links in the same window and language."""

    def __init__(
        self,
        catalog: GuideCatalog,
        document: GuideDocument,
        language: GuideLanguage,
        *,
        title: str,
        usage: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        """Build the window on ``document``.

        Args:
            catalog: Where the pages that links name are read from.
            document: The page to open on.
            language: The remembered guide language, read on every page and written on a
                press of the switch.
            title: The feature's name, shown as the heading and in the window title.
            usage: The card's one-line "How to use", shown under the heading ("" for none).
            parent: The Qt parent; the window closes with it.
        """
        super().__init__(parent)
        self._catalog = catalog
        self._document = document
        self._language = language
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setModal(False)
        self.setWindowTitle(f"Omnia · {title} guide")
        self.setMinimumSize(720, 620)
        self._build(title, usage)
        self._show()

    def _build(self, title: str, usage: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(8)

        heading = QLabel(title, self)
        font = heading.font()
        if font.pointSizeF() > 0:
            font.setPointSizeF(font.pointSizeF() * 1.45)
        font.setBold(True)
        heading.setFont(font)
        layout.addWidget(heading)
        if usage:
            layout.addWidget(hint_label(self, f"How to use · {usage}"))

        self._view = GuideView(
            self, on_language=self._on_language, on_link=self._on_link
        )
        layout.addWidget(self._view, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def open_document(self, path: str) -> bool:
        """Show the page at ``path`` (relative to the catalog root); False when there is none."""
        document = self._catalog.document(path)
        if document is None:
            return False
        self._document = document
        self._show()
        return True

    def _show(self) -> None:
        self._view.show_texts(
            self._document.texts,
            self._language.get(),
            base_dir=self._document.directory,
        )

    def _on_language(self, language: str) -> None:
        """Show the page in ``language`` and remember the choice for every guide."""
        try:
            self._language.set(language)
        # The choice is a convenience: a config write that fails must not stop the reading.
        # Broad at the UI boundary because what a failed write raises depends on the backend.
        except Exception:
            logger.exception("guides: could not remember the guide language")
            self._view.show_texts(
                self._document.texts, language, base_dir=self._document.directory
            )
            return
        self._show()

    def _on_link(self, href: str) -> None:
        link = self._catalog.follow(self._document, href)
        if link.external:
            anki_compat.open_external_url(link.external)
        elif link.document is not None:
            self._document = link.document
            self._show()


def open_plugin_guide(
    plugin: FeaturePlugin,
    repo: ConfigRepository,
    parent: Optional[QWidget] = None,
    catalog: Optional[GuideCatalog] = None,
) -> Optional[GuideDialog]:
    """Open ``plugin``'s guide in a new non-modal window and return it.

    Returns:
        The window, or None when the plugin names no guide that ships (the user is told).
    """
    catalog = catalog or GuideCatalog(GuideCatalog.default_root())
    document = catalog.for_plugin(plugin.guide)
    if document is None:
        from aqt.utils import showWarning

        logger.warning(
            "guides: %s names a guide that is missing: %r", plugin.id, plugin.guide
        )
        showWarning(
            "This feature's guide could not be found. Reinstall Omnia if this persists.",
            parent=parent,
        )
        return None
    dialog = GuideDialog(
        catalog,
        document,
        GuideLanguage(repo),
        title=plugin.name or plugin.id,
        usage=plugin.usage,
        parent=parent,
    )
    dialog.show()
    return dialog
