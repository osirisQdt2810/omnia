"""The models an endpoint card in 🔑 Keys installs on its server.

- ``download``: :class:`ModelDownloadController`, an endpoint card's model rows and what Save
  asks its server for.
"""

from __future__ import annotations

from omnia.gui.intelligence.settings.controllers.installs.download import (
    ModelDownloadController,
)

__all__ = ["ModelDownloadController"]
