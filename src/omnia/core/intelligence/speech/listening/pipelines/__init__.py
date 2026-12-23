"""Listening pipelines: how a surface takes a spoken turn over the shared stages.

One interface, :class:`ListenPipeline` (:mod:`.pipeline`: a phase, a cancel, numbered takes),
and one subpackage per implementation:

* :mod:`.hands_free` — :class:`HandsFreePipeline`, one listen that ends by itself, guarded by
  two clocks (Voice Answer's hands-free answers and its "done"), :class:`Rearm`, when it may
  listen again by itself, and :class:`InterimPass`, the take so far heard at each short pause
  (on a speech model :class:`TranscriptionSpeed` knows to be fast);
* :mod:`.dictation` — :class:`DictationPipeline`, a pressed turn recorded, ended on a pause and
  transcribed (the Assistant's composer), built on a hands-free listen;
* :mod:`.streaming_dictation` — :class:`StreamingDictationPipeline`, the same turn with its
  words shown while it is spoken and a final pass at its end (the composer's live transcription,
  ADR-120), on the same listen, endpointing and turn updates.

No ``aqt`` import: what touches Anki is handed in, or imported lazily.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.pipelines.dictation import (
    DictationPipeline,
    Transcription,
    TurnUpdate,
)
from omnia.core.intelligence.speech.listening.pipelines.hands_free import (
    LISTEN_GRACE_MS,
    HandsFreePipeline,
    InterimPass,
    Rearm,
    TranscriptionSpeed,
    TurnHooks,
)
from omnia.core.intelligence.speech.listening.pipelines.pipeline import ListenPipeline
from omnia.core.intelligence.speech.listening.pipelines.streaming_dictation import (
    StreamingDictationPipeline,
)

__all__ = [
    "LISTEN_GRACE_MS",
    "DictationPipeline",
    "HandsFreePipeline",
    "InterimPass",
    "ListenPipeline",
    "Rearm",
    "StreamingDictationPipeline",
    "Transcription",
    "TranscriptionSpeed",
    "TurnHooks",
    "TurnUpdate",
]
