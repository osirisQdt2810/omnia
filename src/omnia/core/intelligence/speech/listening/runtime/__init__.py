"""The live glue of a listen: the microphone measured on a thread, events back on the main one.

:class:`TurnListener` queues the live input's chunks on the Qt main thread, reads and endpoints
them on a daemon thread of its own (features → noise floor → voice activity → turn detector),
and posts each event back to the main thread; a stream that cannot tell a turn is reported as
:class:`InputLost` (ADR-099), one that sends only digital silence as :class:`SilentInput`
(ADR-117). :class:`LevelMeter` gives the live meter its :class:`MeterReading` s, and
:class:`InputCheck` says whether a microphone sends sound at all (the settings' level check). No
``aqt`` import: the live input and the poster are handed in.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.runtime.input_check import (
    QUIET,
    SILENT,
    SOUND,
    WAITING,
    InputCheck,
)
from omnia.core.intelligence.speech.listening.runtime.meter import (
    METER_MS,
    LevelMeter,
    MeterReading,
)
from omnia.core.intelligence.speech.listening.runtime.turn_listener import (
    InputLost,
    SilentInput,
    TurnListener,
)

__all__ = [
    "METER_MS",
    "QUIET",
    "SILENT",
    "SOUND",
    "WAITING",
    "InputCheck",
    "InputLost",
    "LevelMeter",
    "MeterReading",
    "SilentInput",
    "TurnListener",
]
