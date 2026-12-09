"""The Clippers page's document: its sheet, its script and its payload, in one page.

The markup is a shell (``web/page.html``: the connection service and the clipped-notes card,
worded with ``data-vi``); each clipper's card is drawn by the script from the payload
(:class:`~omnia.gui.shell.clippers.payload.ClippersPayload`), so a push redraws them without a
reload.

Pure: string building, no ``aqt``/``anki``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from omnia.gui.shell.kit.assets import (
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)


def build_clippers_html(*, dark: bool, payload: Mapping[str, Any]) -> str:
    """The complete Clippers page, in Omnia's current language, drawn from ``payload``."""
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        css=with_tokens(read_asset(__file__, "web", "page.css")),
        payload=script_safe(json.dumps(payload)),
        js=with_i18n(with_sender(read_asset(__file__, "web", "page.js"))),
    )
