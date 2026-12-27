"""The card's way to its settings: :class:`SettingsLink`."""

from __future__ import annotations

from typing import Any

from omnia.core.components import services
from omnia.core.system import anki_compat

#: The settings window's opener (ADR-019: asked by name).
_SETTINGS_WINDOW = "omnia.settings"
_SAMPLE = "dictation-notebook"


class SettingsLink:
    """Opens the sample's page in the settings window."""

    @staticmethod
    def open(_data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The page's ``settings`` op: from the reviewer's own page alone."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        opener = services.lookup(_SETTINGS_WINDOW)
        if reviewer is None or context is not reviewer or not callable(opener):
            return {"ok": False}
        from omnia.gui.shell.settings.page.entries import SAMPLE_PANE_PREFIX

        # Not from inside the page's own call: a window opened there is never drawn.
        anki_compat.single_shot(0, lambda: opener(SAMPLE_PANE_PREFIX + _SAMPLE))
        return {"ok": True}
