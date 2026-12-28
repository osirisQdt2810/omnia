"""The parts of the real Anki a shot photographs, each opened, driven and framed the same way.

Every surface has ``open``, ``steps`` (a :class:`StepRunner` with its own named steps),
``framing`` (what goes in front of the camera) and ``close``.

- ``settings``: :class:`SettingsSurface`, Omnia's settings window on a pane or a guide.
- ``reviewer``: :class:`ReviewerSurface`, Anki's reviewer on a synthetic card.
- ``dialog``: :class:`DialogSurface`, one of Omnia's Qt dialogs, and :class:`MakerSurface`, a
  window that makes notes.
- ``main_window``: :class:`MainWindowSurface`, Anki's deck list or a deck's study screen.
- ``add_window``: :class:`AddWindowSurface`, Anki's Add window with a note typed in.
- ``browser``: :class:`BrowserSurface`, Anki's Browser on the shot's deck.
- ``steps``: :class:`StepRunner`, the generic steps and the dispatch to a surface's own.

Seven modules: at the package limit.
"""

from __future__ import annotations

from scripts.dev.guide_shots.driver.surfaces.add_window import AddWindowSurface
from scripts.dev.guide_shots.driver.surfaces.browser import BrowserSurface
from scripts.dev.guide_shots.driver.surfaces.dialog import DialogSurface, MakerSurface
from scripts.dev.guide_shots.driver.surfaces.main_window import MainWindowSurface
from scripts.dev.guide_shots.driver.surfaces.reviewer import ReviewerSurface
from scripts.dev.guide_shots.driver.surfaces.settings import SettingsSurface
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner

__all__ = [
    "AddWindowSurface",
    "BrowserSurface",
    "DialogSurface",
    "MainWindowSurface",
    "MakerSurface",
    "ReviewerSurface",
    "SettingsSurface",
    "StepRunner",
]
