"""The band on the card on screen: :class:`TargetOnCard`.

Both review sides of a skill the feature is on for get ``window.omniaIelts = {"target": <band>}``
(:class:`~omnia.plugins.samples.sample.page_facts.PageFacts`): a skill the feature is off for aims
for its card's own band.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from omnia.plugins.samples.sample.ielts.target_band.config import (
    TargetBandNoteType,
    TargetBandSettings,
)
from omnia.plugins.samples.sample.page_facts import PageFacts

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.scope import FeatureScope


class TargetOnCard(PageFacts):
    """Tells the page of each card in ``scope`` the band it aims for."""

    def __init__(self, scope: FeatureScope) -> None:
        super().__init__("omniaIelts", self._facts)
        self._scope = scope

    def band_for(self, note_type: str) -> Optional[float]:
        """The band ``note_type``'s Exam card aims for; None: the feature is off for it."""
        settings = self._scope.settings
        entry = self._scope.entries.get(note_type)
        if not isinstance(entry, TargetBandNoteType):
            return None
        if not isinstance(settings, TargetBandSettings):
            settings = TargetBandSettings()
        return settings.band_for(entry)

    def _facts(self, note_type: str) -> Optional[dict[str, Any]]:
        band = self.band_for(note_type)
        return None if band is None else {"target": band}
