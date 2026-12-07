"""One of Omnia's Qt dialogs, built as its menu entry builds it (:class:`DialogSurface`).

A dialog is opened without ``exec()`` (which would wait for a click nobody makes) and grabbed at
the size its layout asks for. Each name a shot list may use is one entry of :meth:`_build`.
"""

from __future__ import annotations

from typing import Any

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.page import pump
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner
from scripts.dev.guide_shots.shot_list import Crop


class DialogSurface:
    """Opens a named dialog over Anki's main window, on the shot's deck."""

    def __init__(self, mw: Any, manager: Any) -> None:
        self._mw = mw
        self._manager = manager
        self._dialog: Any = None

    def open(self, name: str, deck_id: int) -> None:
        """Show dialog ``name`` (one of the schema's ``DIALOGS``) for deck ``deck_id``."""
        self._dialog = self._build(name, deck_id)
        self._dialog.adjustSize()
        self._dialog.show()
        pump(500)

    def steps(self) -> StepRunner:
        """A dialog shot takes no steps (the schema refuses them)."""
        return StepRunner({})

    def framing(self, crop: Crop) -> Framing:
        """The whole dialog, its labels and fields checked for private text."""
        del crop
        return Framing(widget=self._dialog, widgets=[self._dialog])

    def close(self) -> None:
        """Close the dialog without accepting it."""
        if self._dialog is not None:
            self._dialog.reject()
            pump(200)
        self._dialog = None

    def _build(self, name: str, deck_id: int) -> Any:
        if name == "auto_flip_deck":
            from omnia.gui.reviewing.auto_flip.deck_options import AutoFlipDeckDialog
            from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

            settings = self._manager.config.feature_settings("auto_flip")
            if not isinstance(settings, AutoFlipSettings):
                settings = AutoFlipSettings()
            return AutoFlipDeckDialog(deck_id, settings, self._mw)
        raise ValueError(f"no dialog called {name!r}")
