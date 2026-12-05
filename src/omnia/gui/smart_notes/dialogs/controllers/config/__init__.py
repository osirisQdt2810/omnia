"""The note-type config table controller, and the Integrations tab it hosts.

- ``controller``: :class:`ConfigController`, load, base field, field create, save and cancel
  for the per-note-type table, and the global options.
- ``integrations``: :class:`ClipperIntegrations`, install, open, check and configure a clipper.
"""

from __future__ import annotations

from omnia.gui.smart_notes.dialogs.controllers.config.controller import (
    ConfigController,
)
from omnia.gui.smart_notes.dialogs.controllers.config.integrations import (
    ClipperIntegrations,
)

__all__ = ["ClipperIntegrations", "ConfigController"]
