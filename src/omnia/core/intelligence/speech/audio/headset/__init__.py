"""A Bluetooth headset that is both the microphone and the speakers: telling one, and holding
the audio while it switches profile.

Such a headset switches to its call profile when its own microphone opens and back when it
closes, and whatever plays during a switch loses its start. A feature that listens decides what
to do about it; this is what it is built with:

- ``shared``: whether a microphone and the speakers are one Bluetooth headset
  (:class:`SharedHeadset`, over :class:`AudioEndpoint`; pure).
- ``coreaudio``: how each device is connected, the speakers' sample rate and the Mac's output's
  data source, on macOS (:class:`CoreAudio`, ``ctypes``).
- ``headphones``: whether the sound goes to headphones, and whether a microphone may listen
  while it plays (:class:`Headphones`; pure).
- ``probe``: this computer's devices read through Qt, the headset they share, what the
  speakers are doing now, and whether a microphone may listen over them
  (:class:`HeadsetProbe`).
- ``speakers``: whether the speakers are in their music or their call profile
  (:class:`OutputProfile`, over :class:`OutputState`; pure).
- ``switch``: when the audio held over one switch may play: seen over plus a margin, at most
  five minutes, never when no switch is seen (:class:`ProfileSwitch`; pure).
- ``settle``: the audio that follows a switch, held until it is over (:class:`AudioSettle`).
"""

from __future__ import annotations

from omnia.core.intelligence.speech.audio.headset.coreaudio import CoreAudio
from omnia.core.intelligence.speech.audio.headset.headphones import (
    HEADPHONES,
    SPEAKERS,
    SWITCHES,
    UNKNOWN,
    Headphones,
)
from omnia.core.intelligence.speech.audio.headset.probe import HeadsetProbe
from omnia.core.intelligence.speech.audio.headset.settle import AudioSettle
from omnia.core.intelligence.speech.audio.headset.shared import (
    BLUETOOTH_TRANSPORTS,
    AudioEndpoint,
    SharedHeadset,
)
from omnia.core.intelligence.speech.audio.headset.speakers import (
    CALL,
    ELSEWHERE,
    MUSIC,
    OutputProfile,
    OutputState,
)
from omnia.core.intelligence.speech.audio.headset.switch import ProfileSwitch

__all__ = [
    "BLUETOOTH_TRANSPORTS",
    "CALL",
    "ELSEWHERE",
    "HEADPHONES",
    "MUSIC",
    "SPEAKERS",
    "SWITCHES",
    "UNKNOWN",
    "AudioEndpoint",
    "AudioSettle",
    "CoreAudio",
    "Headphones",
    "HeadsetProbe",
    "OutputProfile",
    "OutputState",
    "ProfileSwitch",
    "SharedHeadset",
]
