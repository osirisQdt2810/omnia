"""The Details window a settings card opens: one feature's guide, in English or Vietnamese.

Qt glue only. Which page a link leads to and which files may be read are decided by
:mod:`omnia.gui.guides.catalog`, which tests headless; the language is Omnia's one interface
language (:mod:`omnia.core.i18n`), which the window's EN / VI mirrors; the page itself is drawn
by the shared :class:`~omnia.gui.guides.view.GuideView`, so it reads like the Sample Library's
study guides.

Non-modal: a guide is read beside the thing it explains, so the settings page (and Anki behind
it) stays usable while it is open.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Optional, Union

from aqt.qt import QDialog, QDialogButtonBox, QLabel, Qt, QVBoxLayout, QWidget

from omnia.core import anki_compat, i18n
from omnia.core.i18n import UiLanguage, t, tr
from omnia.core.logging import get_logger
from omnia.gui.guides.catalog import GuideCatalog, GuideDocument
from omnia.gui.guides.view import GuideView
from omnia.gui.widgets import hint_label, localize_buttons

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
        language: UiLanguage,
        *,
        title: str,
        usage: str = "",
        parent: Optional[QWidget] = None,
        on_language: Optional[Callable[[], None]] = None,
    ) -> None:
        """Build the window on ``document``.

        Args:
            catalog: Where the pages that links name are read from.
            document: The page to open on.
            language: Omnia's interface language setting, which the window's EN / VI switches.
            title: The feature's name, shown as the heading and in the window title.
            usage: The card's one-line "How to use" (a ``Text`` pair, or "" for none).
            parent: The Qt parent; the window closes with it.
            on_language: Called after the reader switched the language here, so the window
                that opened this one can follow.
        """
        super().__init__(parent)
        self._catalog = catalog
        self._document = document
        self._language = language
        self._title = title
        self._usage = usage
        self._on_language_changed = on_language
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setModal(False)
        self.setMinimumSize(720, 620)
        self._build(title)
        self.relanguage()

    def _build(self, title: str) -> None:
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
        self._usage_label = hint_label(self, "")
        self._usage_label.setVisible(bool(str(self._usage).strip()))
        layout.addWidget(self._usage_label)

        self._view = GuideView(
            self, on_language=self._on_language, on_link=self._on_link
        )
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

    def _show(self) -> None:
        self._view.show_texts(
            self._document.texts,
            i18n.language(),
            base_dir=self._document.directory,
        )

    def _on_language(self, language: str) -> None:
        """Switch Omnia to ``language`` (this switch mirrors the settings header's)."""
        try:
            self._language.choose(language)
        # The choice is a convenience: a config write that fails must not stop the reading.
        # Broad at the UI boundary because what a failed write raises depends on the backend.
        except Exception:
            logger.exception("guides: could not remember the interface language")
        self.relanguage()
        if self._on_language_changed is not None:
            self._on_language_changed()

    def _on_link(self, href: str) -> None:
        link = self._catalog.follow(self._document, href)
        if link.external:
            anki_compat.open_external_url(link.external)
        elif link.document is not None:
            self._document = link.document
            self._show()


def open_plugin_guide(
    plugin: Union[FeaturePlugin, type[FeaturePlugin]],
    repo: ConfigRepository,
    parent: Optional[QWidget] = None,
    catalog: Optional[GuideCatalog] = None,
    on_language: Optional[Callable[[], None]] = None,
) -> Optional[GuideDialog]:
    """Open ``plugin``'s guide in a new non-modal window and return it.

    ``plugin`` may be the plugin's class or an instance: only its ``id``, ``name``, ``guide``
    and ``usage`` are read, all declared on the class. ``on_language`` is called after the
    reader switches the language in the window.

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
        UiLanguage(repo),
        title=plugin.name or plugin.id,
        usage=plugin.usage,
        parent=parent,
        on_language=on_language,
    )
    dialog.show()
    return dialog
