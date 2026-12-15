"""The Pronunciation check, shared by every page that shows one (pure, no ``aqt``/``anki``).

Voice Answer's panel in the reviewer and the Speech recognition playground in AI settings run the
same check on a take: what a model heard, the expected text lined up against it, a bigger model's
re-check, and "is it me or the model?". This package holds what both need, so the two describe a
take the same way; the panel both draw is ``gui/shell/kit/web/pronunciation-panel.js``.

- ``report``: :class:`CheckState` (what is known about one take), :class:`Heard` (a transcript
  and the expected text lined up against it; :class:`HeardSounds` in Sounds mode) and
  :class:`CheckReport` (the panel's payload, every sentence worded, with :data:`PANEL_LABELS`).
- ``voice``: :class:`CheckVoice`, a text spoken in the configured TTS voice for its language,
  synthesised once per check.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.check.report import (
    PANEL_LABELS,
    CheckReport,
    CheckState,
    Heard,
    HeardSounds,
)
from omnia.core.intelligence.speech.pronunciation.check.voice import CheckVoice

__all__ = [
    "PANEL_LABELS",
    "CheckReport",
    "CheckState",
    "CheckVoice",
    "Heard",
    "HeardSounds",
]
