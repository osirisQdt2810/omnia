"""What a list's pictures show: the synthetic collection it asks for.

- ``collection``: :class:`SyntheticCollection`, the note types, samples, notes and decks.
- ``old_samples``: :class:`OldSamples`, the samples as an earlier commit had them.
"""

from __future__ import annotations

from scripts.dev.guide_shots.driver.fixtures.collection import (
    DECK_ROOT,
    FORGED_DECAY,
    SyntheticCollection,
)
from scripts.dev.guide_shots.driver.fixtures.old_samples import OldSamples

__all__ = ["DECK_ROOT", "FORGED_DECAY", "OldSamples", "SyntheticCollection"]
