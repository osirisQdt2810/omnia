"""Where the Browser's resumable runs are kept between restarts (:class:`GenerateJobStore`).

A file in the add-on's ``user_files`` folder, never the collection: the collection syncs, and a
job resumed on a second computer would pay for the same notes twice. One job per profile: the
add-on's folder is shared by every profile, and note ids mean nothing in another one's
collection, so a job started in one profile never replaces another's.

The file holds ``{profile: job}``. The old "Regenerate fields…" saved ONE job, bare, under the
same name; such a file is read as that job's profile's entry, so it resumes unchanged.

Pure: no ``aqt``/``anki`` import; the folder is injected, so tests use ``tmp_path``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.intelligence.smart_notes.generation.browser.job import GenerateJob

logger = get_logger("smart_notes")

#: A persisted name: a run a restart interrupted is found by it, and the old "Regenerate
#: fields…" saved its jobs under it too, so one of those resumes on this code unchanged.
FILE_NAME = "rerun-job.json"


class GenerateJobStore:
    """Reads, writes and forgets each profile's resumable job.

    Args:
        directory: The folder the job file lives in (created on first save).
    """

    def __init__(self, directory: Path) -> None:
        self._path = Path(directory) / FILE_NAME

    def load(self, profile: str) -> Optional[GenerateJob]:
        """``profile``'s saved job, or ``None`` (none saved, or not a job)."""
        return self._jobs().get(profile)

    def save(self, job: GenerateJob) -> None:
        """Save ``job`` as its profile's, replacing the file in one step so a crash never leaves
        half of it."""
        jobs = self._jobs()
        jobs[job.profile] = job
        self._write(jobs)

    def clear(self, profile: str) -> None:
        """Forget ``profile``'s job (every other profile's stays)."""
        jobs = self._jobs()
        if jobs.pop(profile, None) is not None or not jobs:
            self._write(jobs)

    def _jobs(self) -> dict[str, GenerateJob]:
        try:
            data: Any = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            logger.exception("smart_notes: the saved generation job is unreadable")
            return {}
        if isinstance(data, dict) and isinstance(data.get("remaining"), list):
            # One job, bare, as the old "Regenerate fields…" saved it.
            data = {str(data.get("profile", "")): data}
        if not isinstance(data, dict):
            return {}
        jobs = {}
        for profile, raw in data.items():
            job = GenerateJob.from_dict(raw)
            if job is not None and job.profile == profile:
                jobs[profile] = job
        return jobs

    def _write(self, jobs: dict[str, GenerateJob]) -> None:
        if not jobs:
            self._path.unlink(missing_ok=True)
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        partial = self._path.with_suffix(".tmp")
        body = {profile: job.to_dict() for profile, job in jobs.items()}
        partial.write_text(json.dumps(body), encoding="utf-8")
        os.replace(partial, self._path)
