"""Memory Stages' questions to Auto Flip, asked by name through the core service seam (ADR-019)."""

from __future__ import annotations

from omnia.core.components import services
from omnia.core.components.logs import get_logger

logger = get_logger()

# Published by Auto Flip while it runs — asked for by NAME, never imported.
_AUTO_FLIP_SERVICE = "auto_flip.runtime"


class AutoFlipBridge:
    """Holding Auto Flip's question timer while a choice waits for a click.

    A no-op when Auto Flip is off, absent, or raising: another plugin's failure is never worth
    losing a card's panel over.
    """

    @staticmethod
    def hold_question(card_id: int) -> None:
        """Ask Auto Flip never to turn ``card_id``'s question over by timer (it awaits an answer)."""
        runtime = services.lookup(_AUTO_FLIP_SERVICE)
        hold = getattr(runtime, "hold_question", None)
        if not callable(hold):
            return
        try:
            hold(card_id)
        # Another plugin's failure must not cost the panel; the timer then simply runs.
        except Exception:
            logger.exception("word_mastery: could not hold Auto Flip's question timer")
