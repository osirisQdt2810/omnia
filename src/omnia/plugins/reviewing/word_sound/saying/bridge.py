"""What asking for a word's sound needs of Anki (:class:`CardBridge`), over ``anki_compat``."""

from __future__ import annotations

import html
from collections.abc import Callable
from pathlib import Path
from typing import Any

from omnia.core.system import anki_compat


class CardBridge:
    """The media folder, the background runner, and the card that asks."""

    def media_dir(self) -> Path:
        """The collection's media folder."""
        return Path(anki_compat.media_dir())

    def write_media(self, name: str, data: bytes) -> str:
        """Write ``data`` as media file ``name`` (main thread); the name Anki kept."""
        return anki_compat.add_media_file(name, data)

    def run_in_background(
        self,
        op: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_failure: Callable[[Exception], None],
    ) -> None:
        """Run ``op`` off the main thread (no collection access), results on the main thread."""
        anki_compat.run_in_background(
            op, on_success=on_success, on_failure=on_failure, uses_collection=False
        )

    def eval(self, js: str, context: Any) -> None:
        """Run ``js`` in the page whose ``pycmd`` came with ``context``, else in the reviewer's."""
        anki_compat.card_web_eval(context, js)

    def tooltip(self, text: str, period_ms: int) -> None:
        """Anki's transient tooltip; ``text`` is plain (a tooltip draws HTML)."""
        anki_compat.show_tooltip(html.escape(text), period_ms)
