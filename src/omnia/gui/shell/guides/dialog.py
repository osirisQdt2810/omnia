"""A feature's guide in a window of its own: what the Sample Library's feature Details opens.

Every other guide is read inside the settings window now (decision item 15,
:mod:`omnia.gui.shell.guides.tabs`); this window stays only until the library is a pane too. Qt glue
only. Which page a link leads to and which files may be read are decided by
:mod:`omnia.core.language.guides.catalog`, which tests headless; the language is Omnia's one interface
language (:mod:`omnia.core.language.i18n`), switched only in the settings window (decision item 12); the
page itself is drawn by the shared :class:`~omnia.gui.shell.guides.view.GuideView`, so it reads like
the Sample Library's study guides.

Non-modal: a guide is read beside the thing it explains, so the settings page (and Anki behind
it) stays usable while it is open.

A page a link led to (a glossary term) is headed with its own title, and a way back returns to
the page the link was on, at the scroll it was left at, as the guides read in a page do
(``OmniaGuideTabs.trail``, ``web/tabs.js``). A page that is a window of its own and links into
the guides (Memory Stages' terms) opens the page its link leads to in one of these windows
(:func:`open_guide_link`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Union

from aqt.qt import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    Qt,
    QVBoxLayout,
    QWidget,
)

from omnia.core.components.logs import get_logger
from omnia.core.language import i18n
from omnia.core.language.guides import GuideCatalog, GuideDocument, GuideSections
from omnia.core.language.i18n import t, tr
from omnia.core.system import anki_compat
from omnia.gui.shell.guides.view import GuideView
from omnia.gui.shell.kit.widgets import hint_label, localize_buttons

if TYPE_CHECKING:
    from omnia.core.plugin import FeaturePlugin

logger = get_logger()


class GuideDialog(QDialog):
    """One guide, its pages reached by their links in the same window and language."""

    def __init__(
        self,
        catalog: GuideCatalog,
        document: GuideDocument,
        *,
        title: str,
        usage: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        """Build the window on ``document``.

        Args:
            catalog: Where the pages that links name are read from.
            document: The page to open on.
            title: The feature's name, shown as the heading and in the window title.
            usage: The card's one-line "How to use" (a ``Text`` pair, or "" for none).
            parent: The Qt parent; the window closes with it.
        """
        super().__init__(parent)
        self._catalog = catalog
        self._document = document
        self._title = title
        self._usage = usage
        # The page the window opened on, headed with the feature's name; and the pages links
        # led away from (with how far each was scrolled), the last on top: the way back.
        self._origin = document.path
        self._trail: list[tuple[GuideDocument, int]] = []
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setModal(False)
        self.setMinimumSize(720, 620)
        self._build(title)
        self.relanguage()

    def _build(self, title: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(8)

        bar = QHBoxLayout()
        bar.setSpacing(12)
        self._back = QPushButton(self)
        self._back.clicked.connect(self._go_back)
        self._back.setVisible(False)
        bar.addWidget(self._back)
        self._heading = QLabel(title, self)
        font = self._heading.font()
        if font.pointSizeF() > 0:
            font.setPointSizeF(font.pointSizeF() * 1.45)
        font.setBold(True)
        self._heading.setFont(font)
        bar.addWidget(self._heading, 1)
        layout.addLayout(bar)
        self._usage_label = hint_label(self, "")
        self._usage_label.setVisible(bool(str(self._usage).strip()))
        layout.addWidget(self._usage_label)

        self._view = GuideView(self, on_link=self._on_link)
        layout.addWidget(self._view, 1)

        self._buttons = localize_buttons(
            QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        )
        self._buttons.rejected.connect(self.reject)
        layout.addWidget(self._buttons)

    def open_document(self, path: str) -> bool:
        """Show the page at ``path`` (relative to the catalog root); False when there is none."""
        document = self._catalog.document(path)
        if document is None:
            return False
        self._document = document
        self._show()
        return True

    def relanguage(self) -> None:
        """Redraw the window in Omnia's current language (its own words and the page)."""
        self.setWindowTitle(
            t("Omnia · {name} guide", "Omnia · Hướng dẫn {name}", name=self._title)
        )
        self._usage_label.setText(
            t("How to use · {usage}", "Cách dùng · {usage}", usage=tr(self._usage))
        )
        localize_buttons(self._buttons)
        self._view.relanguage()
        self._show()

    def _show(self, section: int = 0, heading: int = -1) -> None:
        """Show the page; scrolled to a heading when a link named one (a glossary term)."""
        shown = self._view.show_texts(
            self._document.texts,
            i18n.language(),
            base_dir=self._document.directory,
        )
        self._heading.setText(self._heading_of(self._document))
        self._back.setVisible(bool(self._trail))
        if self._trail:
            self._back.setText(
                "← " + self._heading_of(self._trail[-1][0])  # i18n: keep (an arrow)
            )
        if section > 0 or heading >= 0:
            words = GuideSections.heading_at(
                self._document.text_in(shown), section, heading
            )
            if words:
                self._view.scroll_to_heading(words)

    def show_place(self, section: int, heading: int) -> None:
        """Show the page on section ``section``, at heading ``heading`` (a linked term)."""
        self._show(section, heading)

    def _heading_of(self, document: GuideDocument) -> str:
        """What the window is headed with on ``document``: the feature's name on the page it
        opened on, a page's own title (``#``) on a page a link led to."""
        if document.path == self._origin:
            return self._title
        title, _sections = GuideSections.split(document.text_in(i18n.language()))
        return title or self._title

    def _on_link(self, href: str) -> None:
        link = self._catalog.follow(self._document, href)
        if link.external:
            anki_compat.open_external_url(link.external)
        elif link.document is not None:
            self._trail.append((self._document, self._view.scroll_position()))
            self._document = link.document
            self._show(link.section, link.heading)

    def _go_back(self) -> None:
        """Back to the page the last link was followed from, at the scroll it was left at."""
        if not self._trail:
            return
        self._document, scroll = self._trail.pop()
        self._show()
        self._view.set_scroll_position(scroll)


def open_guide_link(
    path: str,
    href: str,
    parent: Optional[QWidget] = None,
    catalog: Optional[GuideCatalog] = None,
) -> Optional[GuideDialog]:
    """Open where the link ``href`` on the guide page ``path`` points, in a new guide window.

    For a page that is a window of its own (Memory Stages' settings opened as one): a term it
    links to is read in the shared glossary, on its tab and at its heading, as from a guide. A
    web link opens in the browser; a link that goes nowhere opens nothing.

    Returns:
        The window, or None when nothing opened in one.
    """
    catalog = catalog or GuideCatalog(GuideCatalog.default_root())
    current = catalog.document(path)
    if current is None:
        return None
    link = catalog.follow(current, href)
    if link.external:
        anki_compat.open_external_url(link.external)
        return None
    if link.document is None:
        return None
    title, _sections = GuideSections.split(link.document.text_in(i18n.language()))
    dialog = GuideDialog(
        catalog, link.document, title=title or link.document.path, parent=parent
    )
    dialog.show_place(link.section, link.heading)
    dialog.show()
    return dialog


def open_plugin_guide(
    plugin: Union[FeaturePlugin, type[FeaturePlugin]],
    parent: Optional[QWidget] = None,
    catalog: Optional[GuideCatalog] = None,
) -> Optional[GuideDialog]:
    """Open ``plugin``'s guide in a new non-modal window and return it.

    ``plugin`` may be the plugin's class or an instance: only its ``id``, ``name``, ``guide``
    and ``usage`` are read, all declared on the class.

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
            t(
                "This feature's guide could not be found. Reinstall Omnia if this persists.",
                "Không tìm thấy hướng dẫn của tính năng này. Hãy cài lại Omnia nếu vẫn bị.",
            ),
            parent=parent,
        )
        return None
    dialog = GuideDialog(
        catalog,
        document,
        title=plugin.name or plugin.id,
        usage=plugin.usage,
        parent=parent,
    )
    dialog.show()
    return dialog
