"""Each feature's live preview on the settings page: which features have one, and its assets.

A preview is the picture above a feature's settings of what they do, drawn the way the feature
looks in Anki and redrawn as they change: Auto Flip's timeline and countdown ring, Grading
Status' label on a card, Display Interval's label on Anki's answer bar, Overdue Guard's grade
path. Each lives with its feature's GUI, in ``gui/<section>/<feature>/web/preview.css`` and
``preview.js``; the script registers itself with the settings form's preview piece
(``web/05-preview.js``), which draws it above the form of whichever page shows that feature —
its pane on the settings page, or its tab of a settings window.

A preview whose picture depends on a rule of its feature asks for it with the ``preview`` op,
answered by :meth:`Previews.answer` from the plugin's own pure
:meth:`~omnia.core.plugin.FeaturePlugin.settings_preview`.

Listed rather than discovered: a preview is a page script inlined into the page (the webview's
CSP allows nothing else), and the list is what a test checks against the files.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import importlib
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from omnia.core.components.logs import get_logger

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.plugin import FeaturePlugin

logger = get_logger()


class Previews:
    """The features with a live preview, and the stylesheet and script that draw them."""

    #: Plugin id -> the GUI package whose ``web/`` holds its preview (its asset anchor).
    PACKAGES: ClassVar[dict[str, str]] = {
        "auto_flip": "omnia.gui.reviewing.auto_flip",
        "overdue_guard": "omnia.gui.grading.overdue_guard",
        "grading_status": "omnia.gui.grading.settings.grading_status",
        "display_interval": "omnia.gui.grading.settings.display_interval",
    }

    @classmethod
    def files(cls, name: str) -> list[Path]:
        """Every preview's ``name`` (``preview.css`` or ``preview.js``), in table order."""
        return [
            Path(importlib.import_module(package).__file__ or "").resolve().parent
            / "web"
            / name
            for package in cls.PACKAGES.values()
        ]

    @classmethod
    def css(cls) -> str:
        """Every preview's stylesheet, for a page to inline after its own."""
        return "\n".join(
            path.read_text(encoding="utf-8") for path in cls.files("preview.css")
        )

    @classmethod
    def js(cls) -> str:
        """Every preview's script, for a page to inline inside its IIFE after the form."""
        return "\n".join(
            path.read_text(encoding="utf-8") for path in cls.files("preview.js")
        )

    @staticmethod
    def answer(plugin: FeaturePlugin, data: Mapping[str, Any]) -> dict[str, Any]:
        """Answer the ``preview`` op: what ``plugin``'s rules say about the values on screen.

        The values are the page's, unsaved and possibly half-made; one the plugin cannot read
        is answered with ``{}``, and the preview then draws from the values alone.
        """
        values = data.get("values")
        example = data.get("example")
        try:
            answer = plugin.settings_preview(
                values if isinstance(values, dict) else {},
                example if isinstance(example, dict) else {},
            )
        except (TypeError, ValueError, AttributeError, KeyError):
            logger.debug("settings: no preview for %s", plugin.id, exc_info=True)
            return {}
        return answer if isinstance(answer, dict) else {}
