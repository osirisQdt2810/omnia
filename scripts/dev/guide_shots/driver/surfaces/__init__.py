"""The parts of the real Anki a shot photographs, each opened, driven and framed the same way.

Every surface has ``open``, ``steps`` (a :class:`StepRunner` with its own named steps),
``framing`` (what goes in front of the camera) and ``close``.

- ``settings``: :class:`SettingsSurface`, Omnia's settings window on a pane or a guide.
- ``reviewer``: :class:`ReviewerSurface`, Anki's reviewer on a synthetic card.
- ``dialog``: :class:`DialogSurface`, one of Omnia's Qt dialogs.
- ``steps``: :class:`StepRunner`, the generic steps and the dispatch to a surface's own.
"""

from __future__ import annotations

from scripts.dev.guide_shots.driver.surfaces.dialog import DialogSurface
from scripts.dev.guide_shots.driver.surfaces.reviewer import ReviewerSurface
from scripts.dev.guide_shots.driver.surfaces.settings import SettingsSurface
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner

__all__ = ["DialogSurface", "ReviewerSurface", "SettingsSurface", "StepRunner"]
