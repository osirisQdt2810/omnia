"""Omnia's real settings window, opened on a pane or a guide (:class:`SettingsSurface`).

The window is built as Tools → Omnia builds it, at its own opening size, and driven through the
page's own entry points: ``window.omniaSettings.openPane`` (what a sidebar entry does) and
``showGuide`` (what a pane's Guide button does). A page drawn in a pane's frame (AI settings,
Sync, Smart Notes, the Assistant…) is waited for until its document has loaded.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from aqt.qt import QRect

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.page import OPEN_FRAME, PageScript, pump
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner
from scripts.dev.guide_shots.shot_list import (
    FRAME,
    OVERVIEW,
    Crop,
    Region,
    Shot,
    Surface,
)

#: The settings window's opening size (``SettingsDialog.SIZE``), pinned for every picture.
WINDOW_SIZE = (920, 680)
_OPEN_PANE = "document.querySelector('.omnia-pane[data-pane={id}]:not([hidden])')"


class SettingsSurface:
    """Opens the settings window on a shot's pane (or guide) and frames it."""

    def __init__(self, mw: Any, manager: Any) -> None:
        self._mw = mw
        self._manager = manager
        self._dialog: Any = None
        self._page: Optional[PageScript] = None

    def open(self, shot: Shot) -> None:
        """Open the window on ``shot.pane`` (its guide for a guide shot, at ``shot.tab``)."""
        from omnia.gui.settings.dialog import SettingsDialog

        self._dialog = SettingsDialog(self._manager, self._mw)
        self._dialog.resize(*WINDOW_SIZE)
        self._dialog.show()
        page = self._page = PageScript(self._dialog._web)
        page.wait_for("window.omniaSettings")
        pane = json.dumps(shot.pane)
        if shot.surface is Surface.GUIDE:
            page.run(f"window.omniaSettings.showGuide({pane})")
            page.wait_for(
                f"{_OPEN_PANE.format(id=pane)}.querySelector('.omnia-guide-view')"
            )
            if shot.tab:
                page.click(".omnia-guide-view [role=tab]", shot.tab)
        elif shot.pane == OVERVIEW:
            page.run("window.omniaSettings.openPane('')")
            page.wait_for("!document.getElementById('omnia-overview').hidden")
        else:
            page.run(f"window.omniaSettings.openPane({pane})")
            page.wait_for(_OPEN_PANE.format(id=pane))
            # A framed page draws itself once its document has loaded.
            page.wait_for(
                f"(function(){{var f={OPEN_FRAME};"
                f"return !f || f.getAttribute('data-loaded') === 'true';}})()"
            )
        page.run("document.getElementById('omnia-main').scrollTop = 0")
        pump(600)

    def steps(self) -> StepRunner:
        """The runner for the shot's steps on this window's page and its frame."""
        assert self._page is not None
        return StepRunner({"page": self._page, FRAME: self._page.in_frame()})

    def framing(self, crop: Crop) -> Framing:
        """The window, its open pane, or one element, with the page and its frame."""
        assert self._page is not None
        pages = [self._page, self._page.in_frame()]
        web = self._dialog._web
        rect: Optional[QRect] = None
        if crop.region is Region.PANE:
            rect = self._css_rect(self._page.box("#omnia-main"), web, crop.pad)
        elif crop.region is Region.SELECTOR:
            source = self._page.in_frame() if crop.within == FRAME else self._page
            box = source.box(crop.selector)
            if box is None:
                raise LookupError(f"nothing matches {crop.selector!r}")
            rect = self._css_rect(box, web, crop.pad)
        return Framing(widget=self._dialog, rect=rect, pages=pages)

    def close(self) -> None:
        """Close the window without its save-before-close round trip."""
        if self._dialog is not None:
            self._dialog.close_now()
            pump(200)
        self._dialog = self._page = None

    def _css_rect(self, box: Any, web: Any, pad: int) -> QRect:
        """A box in the webview's CSS pixels, as a rectangle of the dialog's own pixels."""
        if box is None:
            raise LookupError("the element to crop to is not on the page")
        zoom = web.zoomFactor()
        x, y, width, height = (value * zoom for value in box)
        origin = web.mapTo(self._dialog, web.rect().topLeft())
        return QRect(
            round(origin.x() + x) - pad,
            round(origin.y() + y) - pad,
            round(width) + 2 * pad,
            round(height) + 2 * pad,
        )
