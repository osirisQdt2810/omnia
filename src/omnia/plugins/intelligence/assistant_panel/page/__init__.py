"""The panel in the reviewer: what is drawn (:mod:`.view`, pure), what the page sends (:mod:`.ops`)
and the windows it opens (:mod:`.windows`)."""

from __future__ import annotations

from omnia.plugins.intelligence.assistant_panel.page.ops import PanelOps
from omnia.plugins.intelligence.assistant_panel.page.view import PanelView
from omnia.plugins.intelligence.assistant_panel.page.windows import PanelWindows

__all__ = ["PanelOps", "PanelView", "PanelWindows"]
