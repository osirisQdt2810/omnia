"""Anki's Browser on the shot's deck (:class:`BrowserSurface`).

Opened as Browse opens it, searching the deck the shot's notes were dealt into. ``select`` picks
rows (all of them, or the notes named), ``table_width`` drags the splitter so the table is ``px``
wide (its columns shown, the editor narrower), and ``context_menu`` opens the rows' right-click menu
the way a right-click does, at the first selected row: Omnia's entries are added to it by their
own hooks. With ``action`` (a name, or a list of names: the entry's words in each language) the
entry is chosen from it, and the step waits until
what it opens (a dialog, or a tooltip with a summary) is on screen; without, the menu stays open
for the picture. The table's private parts Anki has no API for are reached here only.
"""

from __future__ import annotations

import time
from typing import Any

from aqt.qt import QApplication, QItemSelectionModel, QMenu, Qt

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.page import PageScript, pump
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner
from scripts.dev.guide_shots.driver.windows import WindowCatcher
from scripts.dev.guide_shots.shot_list import PAGE, Crop, Region, Step

#: The Browser's size, pinned for every picture.
WINDOW_SIZE = (960, 640)
#: How long a chosen entry may take to open what it opens.
_OPENS_WITHIN_S = 15.0


class BrowserSurface:
    """Opens the Browser on a deck, runs its steps, and frames it."""

    def __init__(self, mw: Any, windows: WindowCatcher, notes: dict[str, int]) -> None:
        """Args:
        mw: Anki's main window.
        windows: Catches the menu and what its entries open.
        notes: The dealt notes' ids, by key.
        """
        self._mw = mw
        self._windows = windows
        self._notes = notes
        self._browser: Any = None
        self._editor: PageScript | None = None

    def open(self, deck_name: str) -> None:
        """Browse deck ``deck_name``, nothing selected."""
        import aqt
        from anki.collection import SearchNode

        browser = self._browser = aqt.dialogs.open(
            "Browser", self._mw, search=(SearchNode(deck=deck_name),)
        )
        browser.resize(*WINDOW_SIZE)
        browser.table.clear_selection()
        self._editor = PageScript(browser.editor.web)
        pump(1200)

    def steps(self) -> StepRunner:
        """The runner for the editor page's steps, ``select`` and ``context_menu``."""
        assert self._editor is not None
        return StepRunner(
            {PAGE: self._editor},
            {
                "select": self._select,
                "table_width": self._table_width,
                "context_menu": self._context_menu,
            },
        )

    def framing(self, crop: Crop) -> Framing:
        """The whole window (a menu open over it included), or one element of the editor."""
        assert self._editor is not None
        pages = [self._editor] if self._browser.editor.note is not None else []
        if crop.region is Region.SELECTOR:
            rect = self._editor.rect_in(self._browser, crop.selector, crop.pad)
            return Framing(widget=self._browser, rect=rect, pages=pages)
        return Framing(widget=self._browser, pages=pages, widgets=[self._browser])

    def close(self) -> None:
        """Close the Browser (Anki's own clean-up; nothing was edited)."""
        if self._browser is not None:
            self._browser._closeWindow()
            pump(400)
        self._browser = self._editor = None

    # --- steps ------------------------------------------------------------------------
    def _select(self, step: Step) -> None:
        """Select the rows of the notes ``cards`` names, or every row; with ``current``, the
        first of them is also the current row, as a click makes it (the editor shows its note,
        and the Cards menu's entries that need one, such as Info, are enabled)."""
        table = self._browser.table
        model, view = table._model, table._view
        keys = list(step.arg("cards", []))
        if not keys:
            table.select_all()
        else:
            wanted = {self._notes[key] for key in keys}
            table.clear_selection()
            flags = (
                QItemSelectionModel.SelectionFlag.Select
                | QItemSelectionModel.SelectionFlag.Rows
            )
            for row in range(model.rowCount()):
                index = model.index(row, 0)
                if model.get_note_id(index) in wanted:
                    view.selectionModel().select(index, flags)
        rows = view.selectionModel().selectedRows() if step.arg("current") else []
        if rows:
            view.selectionModel().setCurrentIndex(
                rows[0], QItemSelectionModel.SelectionFlag.NoUpdate
            )
        pump(800)

    def _table_width(self, step: Step) -> None:
        """Make the table ``px`` wide, the editor the rest, as dragging the splitter does."""
        splitter = self._browser.form.splitter
        width = int(step.arg("px"))
        splitter.setSizes([width, max(0, sum(splitter.sizes()) - width)])
        pump(300)

    def _context_menu(self, step: Step) -> None:
        """Right-click the first selected row; choose ``action`` from the menu, if named."""
        view = self._browser.table._view
        rows = view.selectionModel().selectedRows()
        if not rows:
            raise LookupError("select the rows first: the menu acts on the selection")
        point = view.visualRect(rows[0]).center()
        self._windows.menu_at = view.viewport().mapToGlobal(point)
        view.customContextMenuRequested.emit(point)
        pump(400)
        wanted = step.arg("action")
        if not wanted:
            return
        names = {wanted} if isinstance(wanted, str) else {str(name) for name in wanted}
        menu = self._windows.opened()
        action = self._find(menu, names)
        before = self._windows.count()
        menu.close()
        action.trigger()
        self._wait_opened(before)

    def _find(self, menu: Any, names: set[str]) -> Any:
        """The entry of ``menu`` (or of one of its submenus) whose text is one of ``names``
        (an entry's English and Vietnamese words, so one list serves both pictures)."""
        for action in menu.actions():
            if action.text().replace("&", "") in names:
                return action
            sub = action.menu()
            if isinstance(sub, QMenu):
                try:
                    return self._find(sub, names)
                except LookupError:
                    pass
        raise LookupError(f"no menu entry {sorted(names)!r}")

    def _wait_opened(self, before: int) -> None:
        """Wait until the chosen entry opened a window or put a tooltip up."""
        deadline = time.monotonic() + _OPENS_WITHIN_S
        while time.monotonic() < deadline:
            if self._windows.count() > before or self._tooltip_shown():
                pump(600)
                return
            pump(150)
        raise TimeoutError("the menu entry opened nothing")

    @staticmethod
    def _tooltip_shown() -> bool:
        return any(
            widget.isVisible() and widget.windowType() == Qt.WindowType.ToolTip
            for widget in QApplication.topLevelWidgets()
        )
