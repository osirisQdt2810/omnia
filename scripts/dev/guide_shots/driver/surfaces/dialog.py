"""One of Omnia's Qt dialogs, built as its menu entry builds it (:class:`DialogSurface`), or a
window that makes notes (:class:`MakerSurface`).

A dialog is opened without ``exec()`` (which would wait for a click nobody makes) and grabbed at
the size its layout asks for. Each name a shot list may use is one entry of :meth:`_build`.
"""

from __future__ import annotations

from typing import Any

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.fakes import CannedFilms, CannedTapes
from scripts.dev.guide_shots.driver.page import PageScript, pump
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner
from scripts.dev.guide_shots.shot_list import PAGE, Crop, Step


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


class MakerSurface:
    """Add a film or Add tapes over Anki's main window: the real window, what it makes canned."""

    def __init__(self, mw: Any) -> None:
        self._mw = mw
        self._window: Any = None
        self._films: Any = None

    def open(self, name: str, deck_id: int, width: int) -> None:
        """Show window ``name`` (one of the schema's ``MAKERS``), the deck ``deck_id`` being
        the one studied, ``width`` pixels wide (0: as it opens).

        Raises:
            RuntimeError: The sample it belongs to is not installed, so its feature is off.
        """
        self._mw.col.decks.select(deck_id)
        self._window = self._build(name)
        if width:
            self._window.resize(width, self._window.height())
        self._window.show()
        PageScript(self._window._web).wait_for("omniaMaker.step")
        pump(600)

    def _build(self, name: str) -> Any:
        if name == "add_film":
            from omnia.gui.samples.sample.movie_listening.add_film import AddFilmWindow

            films = CannedFilms.running()
            if films is None:
                raise RuntimeError("Add a Film is off")
            self._films = CannedFilms(films)
            return AddFilmWindow(self._films, self._mw)
        from omnia.gui.samples.sample.dictation_notebook.add_tapes import AddTapesWindow

        tapes = CannedTapes.running()
        if tapes is None:
            raise RuntimeError("Add Tapes is off")
        return AddTapesWindow(CannedTapes(tapes), self._mw)

    def steps(self) -> StepRunner:
        """The page's steps, and ``film``: the window finds one."""
        return StepRunner({PAGE: PageScript(self._window._web)}, {"film": self._film})

    def _film(self, step: Step) -> None:
        self._window.open_film(self._films.file(str(step.arg("name"))))
        pump(600)

    def framing(self, crop: Crop) -> Framing:
        """The whole window, its page checked for private text."""
        del crop
        page = PageScript(self._window._web)
        return Framing(widget=self._window, pages=[page], widgets=[self._window])

    def close(self) -> None:
        """Close the window, what was made in it dropped without a question."""
        if self._window is not None:
            self._window.abandon()
            pump(200)
        self._window = None
