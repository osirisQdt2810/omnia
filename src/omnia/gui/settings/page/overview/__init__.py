"""The overview: every feature in one list, and the status line each one shows there.

- ``overview``: :class:`Overview`, every feature as a row with its status line and switch, and
  every sample with its status.
- ``status_lines``: :class:`StatusLines`, each feature's one-line summary of how it is set up.
"""

from omnia.gui.settings.page.overview.overview import Overview
from omnia.gui.settings.page.overview.status_lines import StatusLines

__all__ = ["Overview", "StatusLines"]
