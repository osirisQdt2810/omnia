"""Each feature's status line on the overview: how it is set up now, in one line.

"Question 3 s, answer 3 s · waits for audio" says more on the overview than the feature's
description does, and saves opening its pane to find out (UI_DESIGN §5.1). Each plugin writes its
own (:meth:`~omnia.core.plugin.FeaturePlugin.status_summary`), next to the settings model it reads;
this asks it, with the page's way of writing a key combination, and keeps a line that cannot be
written from taking the page down. A feature with no line shows its description instead, as does
one whose stored settings cannot be read.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.plugin import FeaturePlugin

#: How a stored shortcut reads on this platform (supplied by the dialog, which has Qt).
ShortcutDescriber = Callable[[str], str]

logger = get_logger()


class StatusLines:
    """The overview's one line per feature, from the feature's stored settings.

    Args:
        describe_shortcut: How a stored shortcut reads on this platform (``⇧⌘R`` on macOS).
            The default shows it as stored.
    """

    def __init__(self, describe_shortcut: ShortcutDescriber = str) -> None:
        self._describe = describe_shortcut

    def of(self, plugin: FeaturePlugin, values: Mapping[str, Any]) -> str:
        """``plugin``'s line from its stored ``values``, or "" to show its description.

        A section another build wrote, or one edited by hand, may hold a value of the wrong
        type; the line is then left out rather than taking the page down with it.
        """
        try:
            return plugin.status_summary(values, describe_shortcut=self._describe)
        except (TypeError, ValueError, AttributeError):
            logger.debug("settings: no status line for %s", plugin.id, exc_info=True)
            return ""
