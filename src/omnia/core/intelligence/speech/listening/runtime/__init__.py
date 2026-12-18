"""The live glue of a listen: the microphone measured on a thread, events back on the main one.

:class:`TurnListener` queues the live input's chunks on the Qt main thread, reads and endpoints
them on a daemon thread of its own (features → noise floor → voice activity → turn detector),
and posts each event back to the main thread; a stream that cannot tell a turn is reported as
:class:`InputLost` (ADR-099). No ``aqt`` import: the live input and the poster are handed in.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.runtime.turn_listener import (
    InputLost,
    TurnListener,
)

__all__ = ["InputLost", "TurnListener"]
