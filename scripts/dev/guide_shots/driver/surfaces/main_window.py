"""Anki's main window on the deck list or a deck's study screen (:class:`MainWindowSurface`).

The deck list is where a learner starts, and a deck's study screen (its overview) is where a
deck's description and counts show; both are Anki's own pages, drawn by Anki's own state change.
The shot's deck (dealt with the shot's notes, or empty) is the current deck, so it is the one
highlighted on the list and the one the study screen opens on.
"""

from __future__ import annotations

from typing import Any

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.page import PageScript, pump
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner
from scripts.dev.guide_shots.shot_list import PAGE, TOOLBAR, Crop, Region

#: Anki's main window, pinned for every main-window picture (as for the reviewer's).
WINDOW_SIZE = (960, 720)
#: Anki's state for each screen a list names.
_STATES = {"decks": "deckBrowser", "overview": "overview"}


class MainWindowSurface:
    """Shows the deck list or the shot's deck's study screen, and frames it."""

    def __init__(self, mw: Any) -> None:
        self._mw = mw
        self._page = PageScript(mw.web)
        self._toolbar = PageScript(mw.toolbar.web)

    def open(self, screen: str, deck_id: int) -> None:
        """Show ``screen`` (``decks`` or ``overview``) with deck ``deck_id`` current."""
        mw = self._mw
        mw.resize(*WINDOW_SIZE)
        mw.col.decks.select(deck_id)
        mw.moveToState("deckBrowser")
        pump(300)
        if _STATES[screen] != "deckBrowser":
            mw.moveToState(_STATES[screen])
        self._page.wait_for(
            "document.body && document.body.innerText.trim().length > 0"
        )
        pump(800)

    def steps(self) -> StepRunner:
        """The runner for the generic steps, on the page or the toolbar."""
        return StepRunner({PAGE: self._page, TOOLBAR: self._toolbar})

    def framing(self, crop: Crop) -> Framing:
        """The window, its main area (no menu bar), or one element of the page or toolbar."""
        mw = self._mw
        pages = [self._page, self._toolbar]
        area = mw.form.centralwidget
        if crop.region is Region.WINDOW:
            return Framing(widget=mw, pages=pages)
        if crop.region is Region.AREA:
            rect = area.rect().adjusted(-crop.pad, -crop.pad, crop.pad, crop.pad)
            return Framing(widget=area, rect=rect, pages=pages)
        page = self._toolbar if crop.within == TOOLBAR else self._page
        rect = page.rect_in(area, crop.selector, crop.pad)
        return Framing(widget=area, rect=rect, pages=pages)

    def close(self) -> None:
        """Back to the deck list."""
        self._mw.moveToState("deckBrowser")
        pump(300)
