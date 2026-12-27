"""The driver add-on's entry point (:class:`GuideShotsDriver`): run the job, then quit Anki.

Installed by the three-line add-on :class:`~scripts.dev.guide_shots.isolated_anki.IsolatedAnki`
writes into the scratch base folder, and only when the job's environment variable is set.
Omnia's own add-on loads first (folder-name order) and builds its plugin manager when the
profile opens; the run starts a moment later, once Anki's main window has drawn the deck list.
Whatever happens, a report is written and Anki is closed, so the host never waits for ever.
"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path
from typing import Any

from scripts.dev.guide_shots.image import ImageBudget
from scripts.dev.guide_shots.job import RunJob, RunReport

#: How long after the profile opens the run starts: the deck list and Omnia have settled.
_START_DELAY_MS = 1500


class GuideShotsDriver:
    """Runs one job inside the scratch Anki, once its profile has opened."""

    def __init__(self, job_path: Path) -> None:
        self._job_path = job_path
        self._started = False

    @classmethod
    def install(cls, job_path: str) -> GuideShotsDriver:
        """Hook the run onto the profile opening."""
        from aqt import gui_hooks

        driver = cls(Path(job_path))
        gui_hooks.profile_did_open.append(driver.on_profile_open)
        return driver

    def on_profile_open(self) -> None:
        """Start the run once, a moment after the profile opened."""
        if self._started:
            return
        self._started = True
        from aqt.qt import QTimer

        QTimer.singleShot(_START_DELAY_MS, self.run)

    def run(self) -> None:
        """Take every picture of the job, write the report, and close Anki."""
        from aqt import mw

        job = RunJob.read(self._job_path)
        report = RunReport()
        try:
            self._direct(mw, job, report)
        # The run's boundary: whatever stopped it goes into the report for the host to print.
        except Exception:
            report.fatal = traceback.format_exc()
        finally:
            report.write(Path(job.report))
            mw.unloadProfileAndExit()

    @staticmethod
    def _direct(mw: Any, job: RunJob, report: RunReport) -> None:
        from omnia.plugins.samples.library.catalog import SampleCatalog
        from scripts import REPO_ROOT
        from scripts.dev.guide_shots.driver.camera import Camera
        from scripts.dev.guide_shots.driver.director import ShotDirector
        from scripts.dev.guide_shots.driver.fakes import CannedServices
        from scripts.dev.guide_shots.driver.fixtures import (
            OldSamples,
            SyntheticCollection,
        )
        from scripts.dev.guide_shots.shot_list import ShotListLoader

        manager = sys.modules["omnia"]._manager
        if manager is None:
            raise RuntimeError("Omnia did not start in the scratch profile")
        director = ShotDirector(
            mw,
            manager,
            job=job,
            camera=Camera(Path(job.out), ImageBudget()),
            data=SyntheticCollection(
                mw.col,
                SampleCatalog.default_root(),
                manager.config,
                OldSamples(REPO_ROOT, Path(mw.col.path).parent / "old-samples"),
            ),
            canned=CannedServices(manager),
        )
        loader = ShotListLoader(Path(job.lists)) if job.lists else ShotListLoader()
        director.run(loader.load_many(job.guides), report)
