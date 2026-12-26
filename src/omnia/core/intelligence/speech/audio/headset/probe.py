"""Which Bluetooth headset, if any, is both the chosen microphone and the speakers, and what
the speakers are doing now (glue).

:class:`HeadsetProbe` reads Qt's media devices (``QMediaDevices``: every input and output, its
name and id, and which is the default) and, on macOS, how each is connected
(:class:`~.coreaudio.CoreAudio`); :class:`~.shared.SharedHeadset` decides. The speakers are the
default output: what Anki's player and the card's own audio play through.

What the speakers are doing now (:meth:`HeadsetProbe.output`, an
:class:`~.speakers.OutputState`) is their CoreAudio sample rate on macOS, and the default output
and the outputs listed through Qt elsewhere (Windows' endpoints, Linux's ``bluez`` sinks).

Whether a microphone may listen while the speakers play (:meth:`HeadsetProbe.listen_over`) is
:class:`~.headphones.Headphones`' to say, from the default output (and, on macOS, its data
source) and the headset the two share.

Qt is imported inside the method, so this module imports headless, where it can tell nothing.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.headset.coreaudio import CoreAudio
from omnia.core.intelligence.speech.audio.headset.headphones import Headphones
from omnia.core.intelligence.speech.audio.headset.shared import (
    AudioEndpoint,
    SharedHeadset,
)
from omnia.core.intelligence.speech.audio.headset.speakers import OutputState

logger = get_logger("speech_input")

#: Every input and every output connected now.
DeviceLists = tuple[list[AudioEndpoint], list[AudioEndpoint]]


class HeadsetProbe:
    """Reads this computer's audio devices and tells the headset they share (main thread).

    Args:
        transports: ``{UID: transport}`` of every device (CoreAudio's on macOS, ``{}``
            elsewhere), read at each look.
        rate: The default output's UID and sample rate (CoreAudio's on macOS, None
            elsewhere).
        source: The default output's data source (CoreAudio's on macOS, ``""`` elsewhere).
    """

    def __init__(
        self,
        transports: Callable[[], Mapping[str, str]] = CoreAudio.transports,
        rate: Callable[[], Optional[tuple[str, float]]] = CoreAudio.default_output,
        source: Callable[[], str] = CoreAudio.output_source,
    ) -> None:
        self._transports = transports
        self._rate = rate
        self._source = source

    def shared(self, microphone: str = "") -> Optional[str]:
        """The Bluetooth headset that is both ``microphone`` (``""``: the system default) and
        the default output, by name; ``""`` when they are not one; None when this computer's
        devices cannot be read (headless, or nothing connected)."""
        devices = self.devices()
        if devices is None:
            return None
        inputs, outputs = devices
        return SharedHeadset.among(inputs, outputs, microphone)

    def listen_over(
        self, microphone: str = "", kept_open: bool = False
    ) -> Optional[str]:
        """Why ``microphone`` (``""``: the system default) may not listen while the default
        output plays, read now (``""``: it may; None: the devices cannot be read).

        Args:
            microphone: The chosen microphone's name.
            kept_open: The microphone is kept open all along (no switch when a take opens it).

        Returns:
            ``""``, or :data:`~.headphones.SPEAKERS`, :data:`~.headphones.UNKNOWN` or
            :data:`~.headphones.SWITCHES` (:meth:`~.headphones.Headphones.blocker`).
        """
        devices = self.devices()
        if devices is None:
            return None
        inputs, outputs = devices
        output = next((end for end in outputs if end.default), None)
        if output is None:
            return None
        kind = Headphones.kind(output, self._source(), inputs)
        shared = SharedHeadset.among(inputs, outputs, microphone)
        return Headphones.blocker(kind, shared, kept_open)

    def output(self) -> Optional[OutputState]:
        """What the default output is doing now (None: it cannot be read).

        On macOS its sample rate, which says the profile on its own; elsewhere the default
        output and every output listed, through Qt.
        """
        if sys.platform == "darwin":
            read = self._rate()
            return (
                OutputState(AudioEndpoint("", uid=read[0]), rate=read[1])
                if read
                else None
            )
        devices = self.devices()
        if devices is None:
            return None
        outputs = devices[1]
        default = next((end for end in outputs if end.default), None)
        if default is None:
            return None
        return OutputState(default, listed=frozenset(end.uid for end in outputs))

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
