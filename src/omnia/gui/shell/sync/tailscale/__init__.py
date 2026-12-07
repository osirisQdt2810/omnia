"""The Sync pane's Tailscale row: getting two computers on different networks connected.

* :mod:`.row` — what the row draws for each state (pure);
* :mod:`.helper` — detection, the installer download and opening the app, off the Qt thread.

The state itself is read by :mod:`omnia.core.sync.tailscale`.
"""

from __future__ import annotations

from omnia.gui.shell.sync.tailscale.helper import TailscaleHelper
from omnia.gui.shell.sync.tailscale.row import TailscaleRow

__all__ = ["TailscaleHelper", "TailscaleRow"]
