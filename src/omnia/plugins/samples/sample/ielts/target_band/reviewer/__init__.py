"""The band on the card on screen: :class:`TargetOnCard`.

Both review sides of a skill the feature is on for get ``window.omniaIelts = {"target": <band>}``,
prepended through ``card_will_show`` so it is there before the template's own scripts run, as
``window.omniaCard`` is. The page lives on from card to card, so the first other card after one
takes it away again: a skill the feature is off for aims for its card's own band.

Keys are APPEND-ONLY: a card template cannot be upgraded with the add-on.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.reviewer.card_facts import REVIEW_KINDS
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.ielts.target_band.config import (
    TargetBandNoteType,
    TargetBandSettings,
)

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("sample_library")


class TargetOnCard:
    """Tells the page of each card in ``scope`` the band it aims for."""

    def __init__(self, scope: FeatureScope) -> None:
        self._scope = scope
        #: Whether the page may still hold a band this feature gave it.
        self._told = False

    def install(self) -> None:
        """Tell every card shown from now on."""
        anki_compat.subscribe_hook("card_will_show", self._on_card_will_show)

    def uninstall(self) -> None:
        """Tell no more; safe when not installed."""
        anki_compat.unsubscribe_hook("card_will_show", self._on_card_will_show)

    def band_for(self, note_type: str) -> Optional[float]:
        """The band ``note_type``'s Exam card aims for; None: the feature is off for it."""
        settings = self._scope.settings
        entry = self._scope.entries.get(note_type)
        if not isinstance(entry, TargetBandNoteType):
            return None
        if not isinstance(settings, TargetBandSettings):
            settings = TargetBandSettings()
        return settings.band_for(entry)

    def _on_card_will_show(self, text: str, card: Any, kind: str) -> str:
        """Prepend the band to a review side of a skill's card, and take it off the next one."""
        if kind not in REVIEW_KINDS or card is None:
            return text
        # A filter: Anki drops one that raises, and the card would be drawn without the others'.
        try:
            band = self.band_for(anki_compat.card_note_type_name(card))
        except Exception:
            logger.exception("target_band: could not read the card on screen")
            return text
        if band is None and not self._told:
            return text
        self._told = band is not None
        value = "null" if band is None else json.dumps({"target": band})
        return f"<script>window.omniaIelts = {value};</script>" + text
