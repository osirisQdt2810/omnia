"""Memory Stages' questions to Auto Flip, asked by name through the core service seam (ADR-019)."""

from __future__ import annotations

from typing import Any

from omnia.core.components import services
from omnia.core.components.logs import get_logger

logger = get_logger()

# Published by Auto Flip while it runs — asked for by NAME, never imported.
_AUTO_FLIP_SERVICE = "auto_flip.runtime"


class AutoFlipBridge:
    """Whether Auto Flip will grade or turn over a card, and holding its question timer.

    Every answer degrades to "no" when Auto Flip is off, absent, or raising: another plugin's
    failure is never worth losing a card's payload over.
    """

    @classmethod
    def grades(cls, card: Any) -> bool:
        """Auto Flip runs and will grade ``card``'s deck by timer; False when it is not there."""
        return cls._ask(("grades",), card)

    @classmethod
    def flips_question(cls, card: Any) -> bool:
        """A timer will turn ``card``'s question over (Auto mode, not Semi-auto).

        An Auto Flip without ``flips_question`` (an older build) is asked ``grades`` instead:
        in its Semi-auto mode a spoken cue is then a plain hint, which costs a measurement
        but never leaves a panel waiting under a question the timer turns over.
        """
        return cls._ask(("flips_question", "grades"), card)

    @staticmethod
    def _ask(calls: tuple[str, ...], card: Any) -> bool:
        """The answer of the first of ``calls`` Auto Flip's runtime offers; False: none."""
        runtime = services.lookup(_AUTO_FLIP_SERVICE)
        ask = next(
            (
                getattr(runtime, name)
                for name in calls
                if callable(getattr(runtime, name, None))
            ),
            None,
        )
        if ask is None:
            return False
        try:
            return bool(ask(card))
        except (
            Exception
        ):  # another plugin's answer is never worth losing the payload over
            logger.exception("word_mastery: could not ask auto_flip about the card")
            return False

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
