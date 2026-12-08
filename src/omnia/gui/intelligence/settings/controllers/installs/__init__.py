"""The models an endpoint card in 🔑 Keys installs on its server, and removes from it.

- ``download``: :class:`ModelDownloadController`, an endpoint card's model rows and the
  downloads its Save starts.
- ``removal``: :class:`ModelRemovalController`, the 🗑 on an installed model's row: who uses
  it, then remove it and fall them back.
"""

from __future__ import annotations

from omnia.gui.intelligence.settings.controllers.installs.download import (
    ModelDownloadController,
)
from omnia.gui.intelligence.settings.controllers.installs.removal import (
    ModelRemovalController,
)

__all__ = ["ModelDownloadController", "ModelRemovalController"]
