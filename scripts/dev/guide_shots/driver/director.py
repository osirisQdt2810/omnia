"""Takes every picture of a run, one variant at a time (:class:`ShotDirector`).

For each list, each shot, each language and each theme, in that order:

1. the guide's deck is dealt anew with the shot's notes (:class:`~.fixtures.SyntheticCollection`),
   then the features and settings are put in the shot's state (:class:`~.features.FeatureState`);
2. Omnia's language and Anki's theme are switched, before anything is drawn;
3. the world outside Anki is faked as the shot says (native runtimes, omnia-infer, Tailscale,
   sharing, an omnia-infer server's setup job; no request reaches the network), and the
   providers are canned: shadowed for every shot, routed for a shot outside the settings
   window;
4. the surface is opened, the steps are run (a dialog or menu they open is shown, not run:
   :class:`~.windows.WindowCatcher`), and the camera takes the picture;
5. the windows the steps opened and the surface are closed, and every fake withdrawn, whatever
   happened.

A failing variant is reported with its reason and the run goes on: one broken shot does not
cost the other pictures of the run.
"""

from __future__ import annotations

import random
import traceback
from collections.abc import Sequence
from typing import Any

from scripts.dev.guide_shots.driver.camera import Camera
from scripts.dev.guide_shots.driver.fakes import (
    CannedRuntimes,
    CannedServer,
    CannedServices,
    CannedSync,
)
from scripts.dev.guide_shots.driver.features import FeatureState
from scripts.dev.guide_shots.driver.fixtures import SyntheticCollection
from scripts.dev.guide_shots.driver.page import hide_tooltips, pump
from scripts.dev.guide_shots.driver.surfaces import (
    AddWindowSurface,
    BrowserSurface,
    DialogSurface,
    MainWindowSurface,
    MakerSurface,
    ReviewerSurface,
    SettingsSurface,
)
from scripts.dev.guide_shots.driver.windows import WindowCatcher
from scripts.dev.guide_shots.job import RunJob, RunReport, ShotResult
from scripts.dev.guide_shots.shot_list import (
    Region,
    Shot,
    ShotFile,
    ShotList,
    Step,
    Surface,
)

#: The surfaces drawn in Omnia's settings window, whose pages list the registered providers:
#: the canned name is not registered for them (their providers are shadowed all the same).
_SETTINGS_WINDOW = (Surface.SETTINGS, Surface.GUIDE)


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
        self._runtimes = CannedRuntimes(manager)
        self._sync = CannedSync(manager)
        self._server = CannedServer()
        self._windows = WindowCatcher()

    def run(self, lists: Sequence[ShotList], report: RunReport) -> None:
        """Take every variant of every shot of ``lists``, adding each result to ``report``."""
        self._canned.replace_microphone()
        self._sync.install()
        # Each list begins with the settings the run began with: a sample's install writes its
        # own, and they would count as another guide's note types.
        began = FeatureState(self._manager)
        began.capture()
        for shots in lists:
            try:
                self._data.prepare(shots)
            # A list that cannot be prepared fails its own pictures; the run goes on.
            except Exception as exc:
                report.results.extend(self._unprepared(shots, exc))
                began.reset()
                continue
            self._features.capture()
            for shot in shots.shots:
                for lang, theme in self._variants(shot):
                    report.results.append(self.take(shots, shot, lang, theme))
            began.reset()

    def _variants(self, shot: Shot) -> list[tuple[str, str]]:
        """The shot's languages and themes the job takes, in order."""
        return [
            (lang, theme)
            for lang in shot.langs
            if lang in self._job.langs
            for theme in shot.themes
            if theme in self._job.themes
        ]

    def _unprepared(self, shots: ShotList, exc: Exception) -> list[ShotResult]:
        """A failed result for every picture of a list that could not be prepared."""
        reason = f"the list could not be prepared: {exc!r}"
        return [
            ShotResult(
                guide=shots.guide,
                path=ShotFile.path(shots.guide, shot.id, lang, theme).as_posix(),
                error=reason,
            )
            for shot in shots.shots
            for lang, theme in self._variants(shot)
        ]

    def take(self, shots: ShotList, shot: Shot, lang: str, theme: str) -> ShotResult:
        """One variant of one shot; a failure comes back as a result with its reason."""
        path = ShotFile.path(shots.guide, shot.id, lang, theme).as_posix()
        surface: Any = None
        try:
            # A tooltip a previous shot raised is still on screen for a few seconds, and the
            # camera composes every tooltip: it goes first.
            hide_tooltips()
            # What Omnia draws at random (the note Memory Stages' journey preview shows) is the
            # same on every run of this picture, so a re-run changes no unchanged picture;
            # pictures sharing a seed draw the same.
            random.seed(f"{shots.guide}/{shot.seed or shot.id}")
            # The deck first: a feature reads the collection as it starts (Memory Stages
            # indexes the answers its choices are drawn from). The language before the
            # features: a feature builds its Tools-menu entries and other enable-time words
            # in the language chosen when it starts.
            deck_id = self._data.deal(shots, shot.cards)
            self._language(lang)
            self._features.apply(
                (*shots.enable, *shot.enable), {**shots.config, **shot.config}
            )
            self._theme(theme)
            self._fake(shots, shot)
            surface = self._open(shots, shot, deck_id)
            runner = surface.steps().extend(
                {
                    "llm_reply": self._llm_reply,
                    "heard": self._canned.hear_step,
                    "opened_js": self._windows.run_js,
                }
            )
            with self._windows.catching():
                for step in shot.steps:
                    runner.run(step.in_language(lang))
                framing = (
                    self._windows.framing()
                    if shot.crop.region is Region.OPENED
                    else surface.framing(shot.crop)
                ).clipped(shot.crop.height)
                return self._camera.capture(
                    framing,
                    guide=shots.guide,
                    path=path,
                    mask=shot.mask,
                    colours=shot.colours,
                )
        # A shot's failure is the report's to show; the run goes on to the next one.
        except Exception as exc:
            detail = traceback.format_exc(limit=4)
            return ShotResult(
                guide=shots.guide, path=path, error=f"{exc!r}\n{detail}".strip()
            )
        finally:
            self._windows.release()
            if surface is not None:
                surface.close()
            self._canned.withdraw()
            self._runtimes.withdraw()
            self._sync.withdraw()
            self._server.withdraw()

    def _fake(self, shots: ShotList, shot: Shot) -> None:
        """The world outside Anki as the list and the shot pretend it, providers canned."""
        fakes = shots.fakes.merged(shot.fakes)
        self._runtimes.apply(fakes.runtimes or (), fakes.omnia_infer or "")
        self._sync.apply(fakes.tailscale or "not_installed", bool(fakes.sharing))
        self._server.apply(fakes.server_job or "idle")
        self._canned.shadow()
        if shot.surface not in _SETTINGS_WINDOW:
            self._canned.route()

    def _open(self, shots: ShotList, shot: Shot, deck_id: int) -> Any:
        """Open the shot's surface."""
        mw, manager = self._mw, self._manager
        if shot.surface is Surface.REVIEWER:
            reviewer = ReviewerSurface(mw, manager, self._canned)
            reviewer.open(deck_id)
            return reviewer
        if shot.surface is Surface.DIALOG:
            dialog = DialogSurface(mw, manager)
            dialog.open(shot.dialog, deck_id)
            return dialog
        if shot.surface is Surface.MAKER:
            maker = MakerSurface(mw)
            maker.open(shot.dialog, deck_id, shot.width)
            return maker
        if shot.surface is Surface.MAIN:
            main = MainWindowSurface(mw)
            main.open(shot.screen, deck_id)
            return main
        if shot.surface is Surface.ADD:
            add = AddWindowSurface(mw)
            add.open(shots.note(shot.note), deck_id)
            return add
        if shot.surface is Surface.BROWSER:
            browser = BrowserSurface(mw, self._windows, self._data.notes)
            browser.open(self._data.deck_name(shots))
            return browser
        settings = SettingsSurface(mw, manager, self._canned, self._sync)
        settings.open(shot)
        return settings

    def _llm_reply(self, step: Step) -> None:
        self._canned.add_reply(str(step.arg("text")), str(step.arg("match", "")))

    def _language(self, lang: str) -> None:
        """Omnia's interface language, and the locale Qt formats numbers in (``8.00`` in an
        English picture, ``8,00`` in a Vietnamese one), whatever the Mac taking it uses.
        """
        from aqt.qt import QLocale

        from omnia.core.language.i18n import UiLanguage

        UiLanguage(self._manager.config).choose(lang)
        QLocale.setDefault(
            QLocale(QLocale.Language.Vietnamese, QLocale.Country.Vietnam)
            if lang == "vi"
            else QLocale(QLocale.Language.English, QLocale.Country.UnitedStates)
        )

    def _theme(self, theme: str) -> None:
        from aqt.theme import Theme

        wanted = Theme.DARK if theme == "dark" else Theme.LIGHT
        self._mw.set_theme(wanted)
        pump(200)
