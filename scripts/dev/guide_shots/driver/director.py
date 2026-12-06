"""Takes every picture of a run, one variant at a time (:class:`ShotDirector`).

For each list, each shot, each language and each theme, in that order:

1. the features and settings are put in the shot's state (:class:`~.features.FeatureState`) and
   the guide's deck is dealt anew with the shot's notes (:class:`~.fixtures.SyntheticCollection`);
2. Omnia's language and Anki's theme are switched, before anything is drawn;
3. the surface is opened, the steps are run, and the camera takes the picture;
4. the surface is closed and the canned providers withdrawn, whatever happened.

A failing variant is reported with its reason and the run goes on: one broken shot does not
cost the other pictures of the run.
"""

from __future__ import annotations

import traceback
from collections.abc import Sequence
from typing import Any

from scripts.dev.guide_shots.driver.camera import Camera
from scripts.dev.guide_shots.driver.fakes import CannedServices
from scripts.dev.guide_shots.driver.features import FeatureState
from scripts.dev.guide_shots.driver.fixtures import SyntheticCollection
from scripts.dev.guide_shots.driver.page import pump
from scripts.dev.guide_shots.driver.surfaces import (
    DialogSurface,
    ReviewerSurface,
    SettingsSurface,
)
from scripts.dev.guide_shots.job import RunJob, RunReport, ShotResult
from scripts.dev.guide_shots.shot_list import Shot, ShotFile, ShotList, Surface


class ShotDirector:
    """Runs the shot lists of one job against the live Anki and Omnia."""

    def __init__(
        self,
        mw: Any,
        manager: Any,
        *,
        job: RunJob,
        camera: Camera,
        data: SyntheticCollection,
        canned: CannedServices,
    ) -> None:
        self._mw = mw
        self._manager = manager
        self._job = job
        self._camera = camera
        self._data = data
        self._canned = canned
        self._features = FeatureState(manager)

    def run(self, lists: Sequence[ShotList], report: RunReport) -> None:
        """Take every variant of every shot of ``lists``, adding each result to ``report``."""
        self._canned.replace_microphone()
        for shots in lists:
            self._data.prepare(shots)
            for shot in shots.shots:
                for lang in (lang for lang in shot.langs if lang in self._job.langs):
                    for theme in (t for t in shot.themes if t in self._job.themes):
                        report.results.append(self.take(shots, shot, lang, theme))

    def take(self, shots: ShotList, shot: Shot, lang: str, theme: str) -> ShotResult:
        """One variant of one shot; a failure comes back as a result with its reason."""
        path = ShotFile.path(shots.guide, shot.id, lang, theme).as_posix()
        surface: Any = None
        try:
            # The language first: a feature reloaded below builds its Tools-menu entries and
            # other enable-time words in the language chosen at that moment.
            self._language(lang)
            self._features.apply(
                (*shots.enable, *shot.enable), {**shots.config, **shot.config}
            )
            deck_id = self._data.deal(shots, shot.cards)
            self._theme(theme)
            surface = self._open(shot, deck_id)
            runner = surface.steps()
            for step in shot.steps:
                runner.run(step)
            return self._camera.capture(
                surface.framing(shot.crop),
                guide=shots.guide,
                path=path,
                mask=shot.mask,
            )
        # A shot's failure is the report's to show; the run goes on to the next one.
        except Exception as exc:
            detail = traceback.format_exc(limit=4)
            return ShotResult(
                guide=shots.guide, path=path, error=f"{exc!r}\n{detail}".strip()
            )
        finally:
            if surface is not None:
                surface.close()
            self._canned.withdraw()

    def _open(self, shot: Shot, deck_id: int) -> Any:
        """Open the shot's surface; a reviewer shot runs on the canned providers."""
        if shot.surface is Surface.REVIEWER:
            self._canned.route()
            reviewer = ReviewerSurface(self._mw, self._manager, self._canned)
            reviewer.open(deck_id)
            return reviewer
        if shot.surface is Surface.DIALOG:
            dialog = DialogSurface(self._mw, self._manager)
            dialog.open(shot.dialog, deck_id)
            return dialog
        settings = SettingsSurface(self._mw, self._manager)
        settings.open(shot)
        return settings

    def _language(self, lang: str) -> None:
        from omnia.core.i18n import UiLanguage

        UiLanguage(self._manager.config).choose(lang)

    def _theme(self, theme: str) -> None:
        from aqt.theme import Theme

        wanted = Theme.DARK if theme == "dark" else Theme.LIGHT
        self._mw.set_theme(wanted)
        pump(200)
