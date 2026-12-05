"""The settings window's op handlers, grouped by what they answer for.

Each controller is a stateless part of :class:`~omnia.gui.settings.dialog.SettingsDialog`: the
window keeps its state and its routing (``HANDLERS``, one method per op, which delegates here),
and each controller answers one responsibility's ops through it.

- ``config_ops``: :class:`ConfigOps`, one feature's settings pane.
- ``sections_ops``: :class:`SectionsOps`, a category's settings tabs.
- ``job_progress``: :class:`JobProgress`, the Sync button and the cards' jobs.
- ``sample_ops``: :class:`SampleOps`, the samples' panes and the Features pane.
- ``guide_ops``: :class:`GuideOps`, guides read in their pane.
- ``pane_ops``: :class:`PaneOps`, opening a pane and the page in its frame, and the pane
  reopened next time.
- ``pane_pages``: :class:`PanePages`, how each page drawn in a pane's frame is built.
"""

from omnia.gui.settings.controllers.config_ops import ConfigOps
from omnia.gui.settings.controllers.guide_ops import GuideOps
from omnia.gui.settings.controllers.job_progress import JobProgress
from omnia.gui.settings.controllers.pane_ops import PaneOps
from omnia.gui.settings.controllers.pane_pages import PanePages
from omnia.gui.settings.controllers.sample_ops import SampleOps
from omnia.gui.settings.controllers.sections_ops import SectionsOps

__all__ = [
    "ConfigOps",
    "GuideOps",
    "JobProgress",
    "PaneOps",
    "PanePages",
    "SampleOps",
    "SectionsOps",
]
