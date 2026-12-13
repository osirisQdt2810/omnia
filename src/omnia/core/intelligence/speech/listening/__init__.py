"""Speech input: one spoken turn, from the microphone to its text (STT only, never TTS).

A seam two surfaces share without knowing of each other: Voice Answer answers a card aloud,
and the Assistant's composer takes a question by voice. Neither imports the other, and the
Assistant's microphone works whether or not Voice Answer is switched on.

* :mod:`.frame_levels` — :class:`FrameLevels`, raw PCM chunks as one dBFS level per 20 ms frame.
* :mod:`.turn_detector` — :class:`TurnDetector`, those levels as one turn: speech started, turn
  ended (after a long enough silence, or at the maximum), or nothing said in time.
* :mod:`.endpointing` — :class:`Endpointing`, the timings and the sensitivity a listen uses, and
  why those are the defaults.
* :mod:`.turn_listener` — :class:`TurnListener`, the live microphone endpointed off the main
  thread, its events posted back to the main thread.
* :mod:`.spoken_turn` — :class:`SpokenTurn`, record → end on a pause → transcribe, for a
  surface that takes dictation (the Assistant).

The first three are pure (they read bytes and levels, so every rule tests on synthetic audio);
the last two touch Qt and Anki only through what they are handed, or lazily.

Modules:

- ``endpointing``: When a spoken turn starts and ends: the endpointing parameters (pure).
- ``frame_levels``: Raw microphone audio as one loudness reading per short frame (pure, stdlib
  only).
- ``spoken_turn``: One spoken turn → its text: record it, end it on a pause, transcribe it (no
  ``aqt`` import).
- ``turn_detector``: One spoken turn, found in a stream of frame levels: when it starts and when
  it ends (pure).
- ``turn_listener``: Hands-free listening, live: the microphone's levels endpointed off the main
  thread.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.endpointing import (
    SENSITIVITIES,
    Endpointing,
    Sensitivity,
    sensitivity,
)
from omnia.core.intelligence.speech.listening.frame_levels import (
    FRAME_MS,
    SILENCE_DB,
    FrameLevels,
)
from omnia.core.intelligence.speech.listening.spoken_turn import SpokenTurn, TurnUpdate
from omnia.core.intelligence.speech.listening.turn_detector import (
    MAX_DURATION,
    NO_SPEECH,
    SILENCE,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnDetector,
    TurnEvent,
)
from omnia.core.intelligence.speech.listening.turn_listener import (
    InputLost,
    TurnListener,
)

__all__ = [
    "FRAME_MS",
    "MAX_DURATION",
    "NO_SPEECH",
    "SENSITIVITIES",
    "SILENCE",
    "SILENCE_DB",
    "SPEECH_STARTED",
    "TURN_ENDED",
    "Endpointing",
    "FrameLevels",
    "InputLost",
    "Sensitivity",
    "SpokenTurn",
    "TurnDetector",
    "TurnEvent",
    "TurnListener",
    "TurnUpdate",
    "sensitivity",
]
