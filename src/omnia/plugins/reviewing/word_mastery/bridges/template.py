"""What a card template is told about the card on screen, and where its messages come from.

Templates are not clients of Memory Stages' state (ADR-091): core publishes the neutral
``window.omniaCard`` (ADR-092). Until the shipped samples read it, ``window.omniaMastery`` is
still published with the same identity keys and the lapse count (:func:`mastery_js`); it goes
in the samples' migration.

What a template (or the answer panel) sends back is only taken from the reviewer's own
webview, for the card it shows (:func:`reviewer_card`): Card Layout and the Previewer render
the same template and call the same ``pycmd``.
"""

from __future__ import annotations

import json
from typing import Any

from omnia.core.system import anki_compat


def mastery_js(payload: dict[str, Any]) -> str:
    """The statement pair that publishes ``window.omniaMastery`` and announces it."""
    encoded = json.dumps(payload)
    return (
        f"window.omniaMastery = {encoded}; "
        'document.dispatchEvent(new CustomEvent("omnia:mastery", '
        f"{{detail: {encoded}}}));"
    )


def reviewer_card(context: Any) -> Any:
    """The reviewer's card when ``context`` (a message's sender) is the reviewer showing one."""
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    card = getattr(reviewer, "card", None)
    if reviewer is None or context is not reviewer:
        return None
    return card
