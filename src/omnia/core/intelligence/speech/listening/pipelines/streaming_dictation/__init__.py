"""Live dictation: a pressed spoken turn whose words appear while it is spoken (ADR-120).

* :mod:`.take` — :class:`StreamingDictationPipeline`, one live turn from the press to its final
  text, reported as :class:`~..dictation.TurnUpdate` s (tentative while spoken).
* :mod:`.capture` — :class:`LiveCapture`, the turn's audio: downmixed, kept and fed to the live
  provider.

Built on the same seams as :mod:`..dictation`: the hands-free listen, the endpointing and the
turn updates. No ``aqt`` import: Anki's live input is reached lazily.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.pipelines.streaming_dictation.capture import (
    LiveCapture,
)
from omnia.core.intelligence.speech.listening.pipelines.streaming_dictation.take import (
    FINAL_WATCHDOG_MS,
    StreamingDictationPipeline,
)

__all__ = ["FINAL_WATCHDOG_MS", "LiveCapture", "StreamingDictationPipeline"]
