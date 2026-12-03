"""One guide pane: an EN / VI switch above a Markdown page.

Shared by the Sample Library's study guides and the settings cards' Details window, so the two
read the same way. Native widgets: ``QTextBrowser`` renders the Markdown itself (Qt 5.14+),
follows Anki's light/dark palette with no theme code, and runs no script.

The pane owns neither the text nor the language. Its owner says what to show
(:meth:`GuideView.show_texts`) and hears which language the reader pressed. The switch is a
mirror of Omnia's one interface language: the owner switches it (``UiLanguage.choose``), so
this module never touches config.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Optional
from urllib.parse import unquote, urlsplit

from aqt.qt import (
    QButtonGroup,
    QEvent,
    QHBoxLayout,
    QImageReader,
    QObject,
    QPushButton,
    QStyle,
    QTextBrowser,
    QTextCursor,
    QTextDocument,
    QUrl,
    QVBoxLayout,
    QWidget,
)

from omnia.core import anki_compat, i18n
from omnia.core.i18n import DEFAULT_LANGUAGE, LANGUAGES, t
from omnia.gui.guides.catalog import EXTERNAL_SCHEMES
from omnia.gui.widgets import hint_label

#: Pixels kept free beside a fitted image, so rounding never brings back the scroll bar.
_IMAGE_GUTTER = 4


class GuideView(QWidget):
    """An exclusive language switch and the page it chooses the language of."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        on_language: Callable[[str], None],
        on_link: Optional[Callable[[str], None]] = None,
    ) -> None:
        """Build the pane.

        Args:
            parent: The Qt parent.
            on_language: Called with a language code when the reader presses its button. The
                owner remembers it and calls :meth:`show_texts` again.
            on_link: Called with the ``href`` of a clicked link. Without one, web links open
                in the browser and every other link does nothing.
        """
        super().__init__(parent)
        self._on_link = on_link
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        switch = QHBoxLayout()
        switch.addStretch(1)
        self._switch_label = hint_label(self, "")
        switch.addWidget(self._switch_label)
        self._on_language = on_language
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        for code, label, name in LANGUAGES:
            button = QPushButton(label, self)
            button.setCheckable(True)
            button.setToolTip(name)
            button.clicked.connect(lambda _on, c=code: self._pick(c))
            self._group.addButton(button)
            self._buttons[code] = button
            switch.addWidget(button)
        layout.addLayout(switch)
        # Says when the page has no version in Omnia's language (the switch itself never lies).
        self._fallback_note = hint_label(self, "")
        self._fallback_note.setVisible(False)
        layout.addWidget(self._fallback_note)

        self._browser = QTextBrowser(self)
        # Every click is decided here, not by the browser: a relative link would otherwise
        # replace the page with whatever file it names, outside any catalog rule.
        self._browser.setOpenLinks(False)
        self._browser.anchorClicked.connect(self._on_anchor)
        layout.addWidget(self._browser, 1)
        self._base_dir: Optional[Path] = None
        self._fitted_width = -1
        # Natural image sizes of the page on screen, by image name: fixed for a page, so a
        # resize never reopens a file.
        self._natural_sizes: dict[str, Optional[tuple[int, int]]] = {}
        self._browser.installEventFilter(self)
        self.relanguage()

    def relanguage(self) -> None:
        """Re-label the pane's own words in Omnia's current language (the page is the owner's)."""
        self._switch_label.setText(t("Language:", "Ngôn ngữ:"))

    def show_texts(
        self,
        texts: Mapping[str, str],
        language: str,
        *,
        base_dir: Optional[Path] = None,
        suffix: str = "",
    ) -> str:
        """Show the page in ``language``, or in English when it has no such version.

        Args:
            texts: The Markdown per language code.
            language: The reader's choice.
            base_dir: The folder images in the page are looked up in.
            suffix: Markdown appended to the page whatever its language.

        Returns:
            The language actually shown. The switch always shows Omnia's language (it is
            Omnia-wide, ADR-032); a page without that version falls back on its own and says so.
        """
        if language in texts:
            shown = language
        elif DEFAULT_LANGUAGE in texts:
            shown = DEFAULT_LANGUAGE
        else:
            shown = next(iter(texts), DEFAULT_LANGUAGE)
        current = i18n.language()
        for code, button in self._buttons.items():
            button.setVisible(True)
            button.setEnabled(True)
            button.setChecked(code == current)
        self._fallback_note.setText(
            t(
                "This page has no version in this language yet — showing English.",
                "Trang này chưa có bản tiếng Việt — đang hiển thị tiếng Anh.",
            )
        )
        self._fallback_note.setVisible(shown != current)
        self._base_dir = base_dir
        self._browser.setSearchPaths([str(base_dir)] if base_dir is not None else [])
        self._browser.setMarkdown(texts.get(shown, "") + suffix)
        # The page is read-only: without this, every image refit during a resize would pile
        # an undo step onto a stack nothing ever pops.
        self._browser.document().setUndoRedoEnabled(False)
        self._natural_sizes = {}
        self._fitted_width = -1
        self._fit_images()
        return shown

    def eventFilter(  # noqa: N802 (Qt override name)
        self, watched: QObject, event: QEvent
    ) -> bool:
        """Refit the page's images when the page is resized."""
        if event.type() == QEvent.Type.Resize and watched is self._browser:
            self._fit_images()
        return super().eventFilter(watched, event)

    def _fit_images(self) -> None:
        """Shrink every image wider than the page to the page's width; never enlarge one.

        A guide's screenshots are taken at their natural size, often wider than this window,
        and ``QTextBrowser`` draws an image at its natural size: the reader would see a slice
        of it and a horizontal scroll bar. The width is set on the image's format, so the file
        is untouched and a wider window shows it larger again, up to its natural size.
        """
        # Measured from the browser, not its viewport, with room kept for the vertical scroll
        # bar whether it shows or not: the bar appears only after the longer page is laid out,
        # and a width that depended on it would fit the images a second time, or not at all.
        browser = self._browser
        room = (
            browser.width()
            - 2 * browser.frameWidth()
            - browser.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
            - 2 * int(browser.document().documentMargin())
            - _IMAGE_GUTTER
        )
        if room <= 0 or room == self._fitted_width:
            return
        self._fitted_width = room
        self._fit_images_to(room)

    def _fit_images_to(self, room: int) -> None:
        document = self._browser.document()
        # Collected first, then reformatted: a format change can merge or split the fragments
        # being walked.
        images: list[tuple[int, int]] = []
        block = document.begin()
        while block.isValid():
            fragments = block.begin()
            while not fragments.atEnd():
                fragment = fragments.fragment()
                if fragment.charFormat().isImageFormat():
                    images.append((fragment.position(), fragment.length()))
                fragments += 1
            block = block.next()
        cursor = QTextCursor(document)
        for position, length in images:
            cursor.setPosition(position)
            cursor.setPosition(position + length, QTextCursor.MoveMode.KeepAnchor)
            image = cursor.charFormat().toImageFormat()
            natural = self._natural_size(image.name())
            if natural is None:
                continue
            width = min(natural[0], room - self._indent(document, position))
            if width <= 0:
                continue
            image.setWidth(width)
            image.setHeight(natural[1] * width / natural[0])
            cursor.setCharFormat(image)

    @staticmethod
    def _indent(document: QTextDocument, position: int) -> int:
        """How far the block holding ``position`` is indented (a list item, a quote)."""
        block = document.findBlock(position)
        block_format = block.blockFormat()
        indent = (
            block_format.leftMargin()
            + block_format.indent() * document.indentWidth()
            + max(0.0, block_format.textIndent())
        )
        text_list = block.textList()
        if text_list is not None:
            indent += text_list.format().indent() * document.indentWidth()
        return int(indent)

    def _natural_size(self, name: str) -> Optional[tuple[int, int]]:
        """The pixel size of the image file ``name`` (relative to the page), or None.

        ``name`` is the image's URL as written in the Markdown, so it is unquoted the way the
        catalog unquotes links (``my%20shot.png`` is the file ``my shot.png``).
        """
        if name not in self._natural_sizes:
            self._natural_sizes[name] = self._read_natural_size(name)
        return self._natural_sizes[name]

    def _read_natural_size(self, name: str) -> Optional[tuple[int, int]]:
        if self._base_dir is None or urlsplit(name).scheme:
            return None
        size = QImageReader(str(self._base_dir / unquote(name))).size()
        if not size.isValid() or size.width() <= 0:
            return None
        return size.width(), size.height()

    def _pick(self, code: str) -> None:
        """A press on the switch; re-pressing the language already in use changes nothing."""
        if code == i18n.language():
            self._buttons[code].setChecked(True)
            return
        self._on_language(code)

    def clear(self) -> None:
        """Show nothing, and no language buttons."""
        for button in self._buttons.values():
            button.setVisible(False)
        self._browser.clear()

    def _on_anchor(self, url: QUrl) -> None:
        href = url.toString()
        if self._on_link is not None:
            self._on_link(href)
        elif urlsplit(href).scheme.lower() in EXTERNAL_SCHEMES:
            anki_compat.open_external_url(href)
