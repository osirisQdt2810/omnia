"""The Browser's one Smart Notes action and the resumable job it starts.

"Generate Smart Fields…" runs a chunk at a time, writes each chunk, and keeps where it got to in
a file, so quitting Anki costs at most one chunk and the run goes on at the next start.

- ``job``: :class:`GenerateJob`, what to make, whether to overwrite, and which notes are left.
- ``store``: :class:`GenerateJobStore`, the job kept in ``user_files`` between restarts.
- ``job_slice``: :class:`JobSlice`, one chunk's progress shown as the whole job's.
- ``runner``: :class:`GenerateJobRunner`, the chunk loop, its resume and its end; and
  ``BATCH_PROGRESS``, the tracker every batch reports to.
- ``menu``: :class:`GenerateMenu`, the Browser's "Generate Smart Fields…" action.
- ``editor_release``: :func:`release_browser_editor`, the Browser's open note let go first.
"""

from omnia.plugins.intelligence.smart_notes.generation.browser.editor_release import (
    release_browser_editor,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.job import (
    NO_OVERWRITE,
    GenerateJob,
    default_overwrite,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.job_slice import JobSlice
from omnia.plugins.intelligence.smart_notes.generation.browser.menu import GenerateMenu
from omnia.plugins.intelligence.smart_notes.generation.browser.runner import (
    BATCH_PROGRESS,
    CHUNK_SIZE,
    GenerateJobRunner,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.store import (
    GenerateJobStore,
)

__all__ = [
    "BATCH_PROGRESS",
    "CHUNK_SIZE",
    "NO_OVERWRITE",
    "GenerateJob",
    "GenerateJobRunner",
    "GenerateJobStore",
    "GenerateMenu",
    "JobSlice",
    "default_overwrite",
    "release_browser_editor",
]
