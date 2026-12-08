"""The models an endpoint card in 🔑 Keys installs on its server, and removes from it.

- ``download``: :class:`ModelDownloadController`, an endpoint card's model rows and the
  downloads its Save starts.
- ``removal``: :class:`ModelRemovalController`, the 🗑 on an installed model's row: who uses
  it, then remove it and fall them back.
- ``card``: :class:`EndpointCard`, the endpoint a card calls and how a failure reads on it,
  shared by both.
"""

from __future__ import annotations

from omnia.gui.intelligence.settings.controllers.installs.card import EndpointCard
from omnia.gui.intelligence.settings.controllers.installs.download import (
    ModelDownloadController,
)
from omnia.gui.intelligence.settings.controllers.installs.removal import (
    ModelRemovalController,
)

__all__ = ["EndpointCard", "ModelDownloadController", "ModelRemovalController"]
