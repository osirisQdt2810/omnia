"""What a card template is told about the card on screen, and what it was told.

Both sides of every reviewed card get ``window.omniaMastery`` and an ``omnia:mastery`` event
carrying the same object (ADR-026: card templates are bridge clients). The plugin prepends
:func:`mastery_js` through ``card_will_show`` and keeps a :class:`_Shown` until the card is
answered, when the stage it showed is recorded on the card.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Optional

from omnia.plugins.reviewing.word_mastery.domain.memory import (
    MasteryReport,
    MasteryStage,
)


def mastery_js(payload: dict[str, Any]) -> str:
    """The statement pair that publishes ``window.omniaMastery`` and announces it."""
    encoded = json.dumps(payload)
    return (
        f"window.omniaMastery = {encoded}; "
        'document.dispatchEvent(new CustomEvent("omnia:mastery", '
        f"{{detail: {encoded}}}));"
    )


@dataclass(frozen=True)
class _Shown:
    """What the card on screen was told, kept until it is answered."""

    card_id: int
    report: MasteryReport
    stored_stage: Optional[MasteryStage]
