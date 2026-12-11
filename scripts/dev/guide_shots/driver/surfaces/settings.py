"""Omnia's real settings window, opened on a pane or a guide (:class:`SettingsSurface`).

The window is built as Tools → Omnia builds it, at its own opening size, and driven through the
page's own entry points: ``window.omniaSettings.openPane`` (what a sidebar entry does) and
``showGuide`` (what a pane's Guide button does). A page drawn in a pane's frame (AI settings,
Sync, Smart Notes, the Assistant…) is waited for until its document has loaded.

Named steps drive a framed page through a whole flow: ``ask`` puts a question to the
Assistant (typed into its box and sent; the canned model answers with the step's reply, as the
provider and model the step names), ``sync_connect`` types the other computer's canned ID and
access code into the Sync pane and presses Check (the canned client answers with the step's
inventory, and the picker takes the pane), and ``journey`` presses a button of Memory Stages'
journey preview (Flip, a grade, Undo, Next note, Back), the native page that covers the window.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from aqt.qt import QRect

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.fakes import CannedServices, CannedSync
from scripts.dev.guide_shots.driver.page import OPEN_FRAME, PageScript, pump
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner
from scripts.dev.guide_shots.shot_list import (
    FRAME,
    OVERVIEW,
    Crop,
    Region,
    Shot,
    Step,
    Surface,
)

#: The settings window's opening size (``SettingsDialog.SIZE``), pinned for every picture.
WINDOW_SIZE = (920, 680)
_OPEN_PANE = "document.querySelector('.omnia-pane[data-pane={id}]:not([hidden])')"
#: Who answers the Assistant when an ``ask`` step names nobody: a provider and model its Model
#: section offers (the answer itself is the step's canned reply).
_ASK_AS = ("openrouter", "openai/gpt-4o-mini")
#: Fills a text box of the framed page as typing would.
_FILL = (
    "(function(id, text){{var b=document.getElementById(id);if(!b)return false;"
    "b.value=text;b.dispatchEvent(new Event('input',{{bubbles:true}}));return true;}})"
    "({id}, {text})"
)
#: The Assistant's answer has arrived: a turn is drawn and Send is back.
_ANSWERED = (
    "document.querySelector('.as-turn') && !document.querySelector('.as-pending') && "
    "document.getElementById('as-send').getAttribute('data-stop') !== 'true'"
)


class SettingsSurface:
    """Opens the settings window on a shot's pane (or guide) and frames it."""

    def __init__(
        self, mw: Any, manager: Any, canned: CannedServices, sync: CannedSync
    ) -> None:
        self._mw = mw
        self._manager = manager
        self._canned = canned
        self._sync = sync
        self._dialog: Any = None
        self._page: Optional[PageScript] = None

    def open(self, shot: Shot) -> None:
        """Open the window on ``shot.pane`` (its guide for a guide shot, at ``shot.tab``)."""
        from omnia.gui.shell.settings.dialog import SettingsDialog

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
        return StepRunner(
            {"page": self._page, FRAME: self._page.in_frame()},
            {
                "ask": self._ask,
                "sync_connect": self._sync_connect,
                "journey": self._journey,
            },
        )

    def framing(self, crop: Crop) -> Framing:
        """The window, its open pane, or one element, with every page and label it shows.

        The page and its frame always; and a native page covering the window (Memory Stages'
        journey preview, ``WebDialog.cover``) is what the camera photographs then, with the
        settings page hidden under it: its card's webview is frozen, masked and checked like the
        settings page, and its labels (the title, the info bar) are checked with the window's.
        """
        assert self._page is not None
        pages = [self._page, self._page.in_frame(), *self._cover_pages()]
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
        return Framing(
            widget=self._dialog, rect=rect, pages=pages, widgets=[self._dialog]
        )

    def _cover_pages(self) -> list[PageScript]:
        """The pages a native page covering the window shows: every visible webview of the
        window but its own settings page (as ``WindowCatcher.framing`` gathers a window's).
        """
        from aqt.qt import QWebEngineView

        assert self._dialog is not None
        return [
            PageScript(view)
            for view in self._dialog.findChildren(QWebEngineView)
            if view.isVisible() and view is not self._dialog._web
        ]

    def close(self) -> None:
        """Close the window without its save-before-close round trip."""
        if self._dialog is not None:
            self._dialog.close_now()
            pump(200)
        self._dialog = self._page = None

    # --- steps ------------------------------------------------------------------------
    def _ask(self, step: Step) -> None:
        """Ask the Assistant ``question``; it answers ``reply`` (held mid-way: ``pause_after``).

        With ``send`` false the question is only typed into the box.
        """
        assert self._page is not None
        frame = self._page.in_frame()
        question = str(step.arg("question"))
        frame.run(_FILL.format(id=json.dumps("as-input"), text=json.dumps(question)))
        if not step.arg("send", True):
            pump(300)
            return
        pause = int(step.arg("pause_after", 0))
        self._canned.answer_as(
            str(step.arg("provider", _ASK_AS[0])),
            str(step.arg("model", _ASK_AS[1])),
            str(step.arg("reply")),
            pause_after=pause,
        )
        frame.click("#as-send")
        if pause:
            # The service holds back a stream's first characters, so wait for a few of them.
            frame.wait_for(
                "(function(){var b=document.querySelector('.as-pending .as-streaming');"
                f"return b && b.textContent.length >= {min(pause, 8)};}})()",
                timeout_ms=30000,
            )
        else:
            frame.wait_for(_ANSWERED, timeout_ms=30000)
        pump(800)

    def _sync_connect(self, step: Step) -> None:
        """Type the other computer's ID and code into the Sync pane; Check, unless ``check``
        is false. The picker that opens lists ``inventory`` (a canned laptop's by default).
        """
        assert self._page is not None
        frame = self._page.in_frame()
        self._sync.offer(step.arg("inventory"))
        peer_id, code = self._sync.peer()
        for box, text in (("sync-peer", peer_id), ("sync-peer-code", code)):
            frame.run(_FILL.format(id=json.dumps(box), text=json.dumps(text)))
        if step.arg("check", True):
            frame.click("#sync-check")
            frame.wait_for("document.querySelector('.offer-page')", timeout_ms=15000)
        pump(600)

    def _journey(self, step: Step) -> None:
        """Press the journey preview's ``press`` button (``flip``, ``good``, ``next``, … as
        ``JOURNEY_PRESSES`` lists them), ``times`` times.

        The preview covers the window with a native page (Memory Stages' Preview); its buttons
        are found by their object names, and each press is given time to draw the card.
        """
        from aqt.qt import QPushButton

        assert self._dialog is not None
        name = f"omnia-journey-{step.arg('press')}"
        for _ in range(int(step.arg("times", 1))):
            button = self._dialog.findChild(QPushButton, name)
            if button is None:
                raise LookupError("the journey preview is not on screen")
            button.click()
            pump(900)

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
