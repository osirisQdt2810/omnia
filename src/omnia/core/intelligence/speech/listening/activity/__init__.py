"""Is this frame a voice? The voice activities a listen can use (pure).

The fourth stage of a listen, between the noise floor and the turn detector: one interface,
:class:`VoiceActivity` (:mod:`.activity`), and one subpackage per implementation, each
registered by the id the "Noise handling" setting stores (:data:`ACTIVITIES`):

* :mod:`.standard` — :class:`EnergyGate`, loud enough over the room (the default, as always);
* :mod:`.robust` — :class:`VoiceScore`, loud, voice-coloured and moving, over a floor that keeps
  learning the room (Voice strictness Low / Medium / High);
* :mod:`.neural` — :class:`ModelGate`, a voice-activity model on the learner's omnia-infer
  (as Robust whenever it cannot be asked, ADR-149).

**Adding one**: a subpackage here with a :class:`VoiceActivity` subclass (a unique ``id``,
stored in settings: never rename it) decorated with ``@register_activity``, imported below.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity.activity import VoiceActivity

# The implementations are imported for their ``@register_activity``; the setting offers them
# in ``endpointing.NOISE_MODES``' order, whatever the order they register in.
from omnia.core.intelligence.speech.listening.activity.neural import (
    ModelGate,
    SpeechSource,
)
from omnia.core.intelligence.speech.listening.activity.registry import (
    ACTIVITIES,
    VoiceActivities,
    register_activity,
)
from omnia.core.intelligence.speech.listening.activity.robust import (
    STRICTNESS_LABELS,
    STRICTNESSES,
    Strictness,
    VoiceScore,
)
from omnia.core.intelligence.speech.listening.activity.standard import EnergyGate

__all__ = [
    "ACTIVITIES",
    "STRICTNESSES",
    "STRICTNESS_LABELS",
    "EnergyGate",
    "ModelGate",
    "SpeechSource",
    "Strictness",
    "VoiceActivities",
    "VoiceActivity",
    "VoiceScore",
    "register_activity",
]
