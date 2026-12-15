"""Where the Browser's resumable run is kept between restarts (:class:`GenerateJobStore`).

A file in the add-on's ``user_files`` folder, never the collection: the collection syncs, and a
job resumed on a second computer would pay for the same notes twice. One job at a time.

Pure: no ``aqt``/``anki`` import; the folder is injected, so tests use ``tmp_path``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.intelligence.smart_notes.generation.browser.job import GenerateJob

logger = get_logger("smart_notes")

#: A persisted name: a run a restart interrupted is found by it, and the old "Regenerate
#: fields…" saved its jobs under it too, so one of those resumes on this code unchanged.
FILE_NAME = "rerun-job.json"


class GenerateJobStore:
    """Reads, writes and forgets the one resumable job.

    Args:
        directory: The folder the job file lives in (created on first save).
    """

    def __init__(self, directory: Path) -> None:
        self._path = Path(directory) / FILE_NAME

    def load(self) -> Optional[GenerateJob]:
        """The saved job, or ``None`` (none saved, or a file that is not a job)."""
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            logger.exception("smart_notes: the saved generation job is unreadable")
            return None
        return GenerateJob.from_dict(data)

    def save(self, job: GenerateJob) -> None:
        """Save ``job``, replacing the file in one step so a crash never leaves half of it."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        partial = self._path.with_suffix(".tmp")
        partial.write_text(json.dumps(job.to_dict()), encoding="utf-8")
        os.replace(partial, self._path)

    def clear(self) -> None:
        """Forget the job."""
        self._path.unlink(missing_ok=True)
