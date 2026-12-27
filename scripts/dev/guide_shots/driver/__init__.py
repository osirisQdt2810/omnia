"""The half of the harness that runs INSIDE the scratch Anki, on Anki's own interpreter.

Imports ``aqt`` and Omnia, so nothing outside a running Anki imports it (the host CLI and the
suite only read :mod:`scripts.dev.guide_shots.shot_list`).

- ``entry``: :class:`GuideShotsDriver`, hooked onto the profile opening; runs the job, quits.
- ``director``: :class:`ShotDirector`, every variant of every shot, in order.
- ``features``: :class:`FeatureState`, the features on and their settings, per shot.
- ``fixtures``: :class:`SyntheticCollection`, the synthetic note types, notes and decks, and the
  samples of an earlier commit.
- ``camera``: :class:`Camera`, freeze, mask, privacy check, grab, crop, encode, budget.
- ``page``: :class:`PageScript`, a webview's JavaScript answered synchronously.
- ``windows``: :class:`WindowCatcher`, the dialogs, menus and windows a shot's steps open.
- ``surfaces``: the settings window, the reviewer, the dialogs, the main window, the Add window
  and the Browser, each driven and framed.
- ``fakes``: the canned microphone, AI providers, runtimes and the Sync pane's world.
"""

from __future__ import annotations

from scripts.dev.guide_shots.driver.entry import GuideShotsDriver

__all__ = ["GuideShotsDriver"]
