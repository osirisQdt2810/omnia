"""Where a card template's messages come from (:func:`reviewer_card`).

Templates are not clients of Memory Stages' state (ADR-091): core publishes the neutral
``window.omniaCard`` (ADR-092). What a template (or the answer panel) sends back is only taken
from the reviewer's own webview, for the card it shows: Card Layout and the Previewer render the
same template and call the same ``pycmd``.
"""

from __future__ import annotations

from typing import Any

from omnia.core.system import anki_compat


def reviewer_card(context: Any) -> Any:
    """The reviewer's card when ``context`` (a message's sender) is the reviewer showing one."""
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    card = getattr(reviewer, "card", None)
    if reviewer is None or context is not reviewer:
        return None
    return card
