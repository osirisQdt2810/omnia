"""``window.omniaCard``: the neutral facts of the card on screen, for card templates (ADR-092).

Both review sides get ``window.omniaCard = {card_id, reps}``, prepended through
``card_will_show`` so it exists before the template's own scripts run. A template uses it to
send its quiz score back for this card (``card_id``) and to rotate what it asks by how often
the card was answered (``reps``). It says nothing about any feature: templates are not clients
of a feature's state.

Keys are APPEND-ONLY: a card template cannot be upgraded with the add-on.

The script is built by a pure helper (:meth:`CardFacts.script`); the hook is the thin glue.
"""

from __future__ import annotations

import json
from typing import Any

from omnia.core.system import anki_compat

#: The ``card_will_show`` kinds of the reviewer's two sides; the Previewer, Card Layout and the
#: Browser render under other kinds and get nothing.
REVIEW_KINDS = ("reviewQuestion", "reviewAnswer")


class CardFacts:
    """Publishes ``window.omniaCard`` on both sides of every reviewed card."""

    def __init__(self) -> None:
        self._installed = False

    def install(self) -> None:
        """Subscribe to ``card_will_show``. Idempotent."""
        if self._installed:
            return
        anki_compat.subscribe_hook("card_will_show", self._on_card_will_show)
        self._installed = True

    def uninstall(self) -> None:
        """Unsubscribe (safe when not installed)."""
        if not self._installed:
            return
        anki_compat.unsubscribe_hook("card_will_show", self._on_card_will_show)
        self._installed = False

    @staticmethod
    def script(card_id: int, reps: int) -> str:
        """The statement that sets ``window.omniaCard``."""
        payload = json.dumps({"card_id": int(card_id), "reps": int(reps)})
        return f"window.omniaCard = {payload};"

    def _on_card_will_show(self, text: str, card: Any, kind: str) -> str:
        """Prepend the facts to a review side; any other render is left untouched."""
        if kind not in REVIEW_KINDS or card is None:
            return text
        try:
            facts = self.script(int(card.id), int(getattr(card, "reps", 0) or 0))
        except (AttributeError, TypeError, ValueError):
            return text
        return f"<script>{facts}</script>" + text
