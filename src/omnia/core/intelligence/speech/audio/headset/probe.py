"""Which Bluetooth headset, if any, is both the chosen microphone and the speakers (glue).

:class:`HeadsetProbe` reads Qt's media devices (``QMediaDevices``: every input and output, its
name and id, and which is the default) and, on macOS, how each is connected
(:class:`~.coreaudio.CoreAudio`); :class:`~.shared.SharedHeadset` decides. The speakers are the
default output: what Anki's player and the card's own audio play through.

Qt is imported inside the method, so this module imports headless, where it can tell nothing.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.headset.coreaudio import CoreAudio
from omnia.core.intelligence.speech.audio.headset.shared import (
    AudioEndpoint,
    SharedHeadset,
)

logger = get_logger("speech_input")

#: Every input and every output connected now.
DeviceLists = tuple[list[AudioEndpoint], list[AudioEndpoint]]


class HeadsetProbe:
    """Reads this computer's audio devices and tells the headset they share (main thread).

    Args:
        transports: ``{UID: transport}`` of every device (CoreAudio's on macOS, ``{}``
            elsewhere), read at each look.
    """

    def __init__(
        self, transports: Callable[[], Mapping[str, str]] = CoreAudio.transports
    ) -> None:
        self._transports = transports

    def shared(self, microphone: str = "") -> Optional[str]:
        """The Bluetooth headset that is both ``microphone`` (``""``: the system default) and
        the default output, by name; ``""`` when they are not one; None when this computer's
        devices cannot be read (headless, or nothing connected)."""
        devices = self.devices()
        if devices is None:
            return None
        inputs, outputs = devices
        return SharedHeadset.among(inputs, outputs, microphone)

    def devices(self) -> Optional[DeviceLists]:
        """Every input and output connected now (None: they cannot be read)."""
        try:
            from PyQt6.QtMultimedia import QMediaDevices
        except ImportError:
            return None
        try:
            transports = self._transports()
            inputs = [
                self._endpoint(device, transports)
                for device in QMediaDevices.audioInputs()
            ]
            outputs = [
                self._endpoint(device, transports)
                for device in QMediaDevices.audioOutputs()
            ]
        # Boundary: an audio backend that cannot list its devices costs the answer, never
        # the review or the form that asked.
        except Exception:
            logger.exception("speech_input: could not read the audio devices")
            return None
        return inputs, outputs

    @staticmethod
    def _endpoint(device: Any, transports: Mapping[str, str]) -> AudioEndpoint:
        """A ``QAudioDevice`` as an :class:`AudioEndpoint`."""
        uid = bytes(device.id()).decode("utf-8", "replace")
        return AudioEndpoint(
            name=str(device.description()),
            uid=uid,
            transport=transports.get(uid, ""),
            default=bool(device.isDefault()),
        )
