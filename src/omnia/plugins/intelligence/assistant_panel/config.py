"""The Assistant panel's settings: none of its own. Declared so its section is validated like every
other one.

What it reads is the Assistant's (``[assistant]``): its button, its key, its width and the quick
asks, all edited in the Assistant's pane.
"""

from __future__ import annotations

from omnia.core.components.config.base import PersistedModel


class AssistantPanelSettings(PersistedModel):
    """Settings for the Assistant panel: nothing to set."""
