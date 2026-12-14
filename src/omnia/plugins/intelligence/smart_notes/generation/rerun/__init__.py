"""A resumable "regenerate these fields" run over many notes.

A Browser batch over thousands of notes is one background operation written at the end; this
package runs the same batch a chunk at a time, writes each chunk, and keeps where it got to in
a file, so quitting Anki costs at most one chunk and the run goes on at the next start.

- ``job``: :class:`RerunJob`, what to remake and which notes are left.
- ``store``: :class:`RerunJobStore`, the job kept in ``user_files`` between restarts.
- ``job_slice``: :class:`JobSlice`, one chunk's progress shown as the whole job's.
- ``runner``: :class:`RerunJobRunner`, the chunk loop, its resume and its end.
- ``menu``: :class:`RerunMenu`, the Browser's "Regenerate fields…" action.
"""

from omnia.plugins.intelligence.smart_notes.generation.rerun.job import RerunJob
from omnia.plugins.intelligence.smart_notes.generation.rerun.job_slice import JobSlice
from omnia.plugins.intelligence.smart_notes.generation.rerun.menu import RerunMenu
from omnia.plugins.intelligence.smart_notes.generation.rerun.runner import (
    CHUNK_SIZE,
    RerunJobRunner,
)
from omnia.plugins.intelligence.smart_notes.generation.rerun.store import (
    RerunJobStore,
)

__all__ = [
    "CHUNK_SIZE",
    "JobSlice",
    "RerunJob",
    "RerunJobRunner",
    "RerunJobStore",
    "RerunMenu",
]
