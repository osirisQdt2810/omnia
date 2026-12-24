"""Study Path's sweeps against the collection: read it, plan, write, and when to run.

Glue: each runs on the collection it is handed (inside a collection op, off the Qt main
thread) and reaches Anki only through :mod:`omnia.core.system.anki_compat` and that collection,
so the modules import headless and the tests drive them with a fake collection.

- ``reader``: :class:`PathReader`, the collection read into a
  :class:`~omnia.plugins.samples.sample.shared_features.study_path.rules.PathSnapshot`.
- ``writer``: :class:`PathWriter`, a plan written as one undo step, and every lock let go.
- ``job``: :class:`SweepJob`, one path's sweep from read to report.
- ``round``: :class:`SweepRound`, every path's sweep in one op, written as one undo step.
- ``runner``: :class:`PathRunner`, sweeps one at a time, debounced after answers.
"""

from omnia.plugins.samples.sample.shared_features.study_path.sweep.job import (
    SweepJob,
    SweepSetup,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep.reader import (
    PathReader,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep.round import (
    SweepRound,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep.runner import (
    DEBOUNCE_MS,
    FIRST_SWEEP_DELAY_MS,
    PathRunner,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep.writer import (
    HOLD,
    UNDO_LABEL,
    PathWriter,
)

__all__ = [
    "DEBOUNCE_MS",
    "FIRST_SWEEP_DELAY_MS",
    "HOLD",
    "UNDO_LABEL",
    "PathReader",
    "PathRunner",
    "PathWriter",
    "SweepJob",
    "SweepRound",
    "SweepSetup",
]
