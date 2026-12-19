"""Speech input: one spoken turn, from the microphone to its text (STT only, never TTS).

A seam two surfaces share without knowing of each other: Voice Answer answers a card aloud,
and the Assistant's composer takes a question by voice. Neither imports the other, and the
Assistant's microphone works whether or not Voice Answer is switched on.

A listen is a pipeline of stages, each a sibling package here (capture is
:mod:`omnia.core.intelligence.speech.audio`):

1. :mod:`.features` — each 20 ms frame's level, and its spectrum when asked;
2. :mod:`.noise` — the room's noise floor, measured then followed;
3. :mod:`.activity` — is this frame a voice? One contract, one subpackage per implementation:
   Standard (the energy detector, the default), Robust, Neural;
4. :mod:`.turn` — the turn detector: speech started, turn ended, or nothing said;
5. :mod:`.pipelines` — how a surface takes a turn: hands-free, or dictation;
6. :mod:`.runtime` — the live glue: the microphone measured off the main thread.

:mod:`.endpointing` holds what a listen is set to (its timings, sensitivity and noise handling)
and why those are the defaults. Every stage but the runtime is pure, so every rule tests on
synthetic audio.

Modules:

- ``endpointing``: When a spoken turn starts and ends: the endpointing parameters (pure).
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity import (
    ACTIVITIES,
    VoiceActivity,
)
from omnia.core.intelligence.speech.listening.endpointing import (
    NEURAL,
    NOISE_MODES,
    ROBUST,
    SENSITIVITIES,
    STANDARD,
    Endpointing,
    NoiseHandling,
    Sensitivity,
    sensitivity,
)
from omnia.core.intelligence.speech.listening.features import (
    FRAME_MS,
    SILENCE_DB,
    FrameFeatures,
    FrameLevels,
)
from omnia.core.intelligence.speech.listening.noise import NoiseFloorTracker
from omnia.core.intelligence.speech.listening.pipelines import (
    DictationPipeline,
    HandsFreePipeline,
    ListenPipeline,
    Rearm,
    StreamingDictationPipeline,
    TurnHooks,
    TurnUpdate,
)
from omnia.core.intelligence.speech.listening.runtime import (
    InputCheck,
    InputLost,
    MeterReading,
    SilentInput,
    TurnListener,
)
from omnia.core.intelligence.speech.listening.turn import (
    MAX_DURATION,
    NO_SPEECH,
    SILENCE,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnDetector,
    TurnEvent,
)

__all__ = [
    "ACTIVITIES",
    "FRAME_MS",
    "MAX_DURATION",
    "NEURAL",
    "NOISE_MODES",
    "NO_SPEECH",
    "ROBUST",
    "SENSITIVITIES",
    "SILENCE",
    "SILENCE_DB",
    "SPEECH_STARTED",
    "STANDARD",
    "TURN_ENDED",
    "DictationPipeline",
    "Endpointing",
    "FrameFeatures",
    "FrameLevels",
    "HandsFreePipeline",
    "InputCheck",
    "InputLost",
    "ListenPipeline",
    "MeterReading",
    "NoiseFloorTracker",
    "NoiseHandling",
    "Rearm",
    "Sensitivity",
    "SilentInput",
    "StreamingDictationPipeline",
    "TurnDetector",
    "TurnEvent",
    "TurnHooks",
    "TurnListener",
    "TurnUpdate",
    "VoiceActivity",
    "sensitivity",
]
