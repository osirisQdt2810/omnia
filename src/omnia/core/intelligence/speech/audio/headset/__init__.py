"""A Bluetooth headset that is both the microphone and the speakers: telling one, and holding
the audio while it switches profile.

Such a headset switches to its call profile when its own microphone opens and back when it
closes, and whatever plays during a switch loses its start. A feature that listens decides what
to do about it; this is what it is built with:

- ``shared``: whether a microphone and the speakers are one Bluetooth headset
  (:class:`SharedHeadset`, over :class:`AudioEndpoint`; pure).
- ``coreaudio``: how each device is connected, on macOS (:class:`CoreAudio`, ``ctypes``).
- ``probe``: this computer's devices read through Qt, and the headset they share
  (:class:`HeadsetProbe`).
- ``settle``: the audio that follows a switch, held until it is over (:class:`AudioSettle`).
"""

from __future__ import annotations

from omnia.core.intelligence.speech.audio.headset.coreaudio import CoreAudio
from omnia.core.intelligence.speech.audio.headset.probe import HeadsetProbe
from omnia.core.intelligence.speech.audio.headset.settle import AudioSettle
from omnia.core.intelligence.speech.audio.headset.shared import (
    BLUETOOTH_TRANSPORTS,
    AudioEndpoint,
    SharedHeadset,
)

__all__ = [
    "BLUETOOTH_TRANSPORTS",
    "AudioEndpoint",
    "AudioSettle",
    "CoreAudio",
    "HeadsetProbe",
    "SharedHeadset",
]
