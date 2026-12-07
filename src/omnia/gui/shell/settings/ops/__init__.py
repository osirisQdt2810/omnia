"""The settings window's op handlers, grouped by what they answer for.

Each controller is a stateless part of :class:`~omnia.gui.shell.settings.dialog.SettingsDialog`: the
window keeps its state and its routing (``HANDLERS``, one method per op, which delegates here),
and each controller answers one responsibility's ops through it.

- ``config``: :class:`ConfigOps`, one feature's settings pane.
- ``sections``: :class:`SectionsOps`, a category's settings tabs.
- ``job_progress``: :class:`JobProgress`, the Sync button and the cards' jobs.
- ``samples``: :class:`SampleOps`, the samples' panes and the Features pane.
- ``guides``: :class:`GuideOps`, guides read in their pane.
- ``panes``: :class:`PaneOps`, opening a pane and the page in its frame, and the pane
  reopened next time.
- ``pane_pages``: :class:`PanePages`, how each page drawn in a pane's frame is built.
"""

from omnia.gui.shell.settings.ops.config import ConfigOps
from omnia.gui.shell.settings.ops.guides import GuideOps
from omnia.gui.shell.settings.ops.job_progress import JobProgress
from omnia.gui.shell.settings.ops.pane_pages import PanePages
from omnia.gui.shell.settings.ops.panes import PaneOps
from omnia.gui.shell.settings.ops.samples import SampleOps
from omnia.gui.shell.settings.ops.sections import SectionsOps

__all__ = [
    "ConfigOps",
    "GuideOps",
    "JobProgress",
    "PaneOps",
    "PanePages",
    "SampleOps",
    "SectionsOps",
]
