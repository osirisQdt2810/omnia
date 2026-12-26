"""Whether the sound goes to headphones, and whether a microphone may listen while it plays
(:class:`Headphones`).

A feature that listens while a card's own audio plays must be sure the microphone cannot hear
that audio: it can when the sound comes out of speakers. It cannot when the output is
headphones, unless opening the microphone switches a Bluetooth headset that is both the
microphone and the headphones into its call profile, which cuts what plays. So listening over
the audio is decided up front, from the devices, never by filtering what was heard:

* **the output is headphones** (:meth:`Headphones.kind`): a Bluetooth output (CoreAudio's
  transport on macOS, a ``bluez`` id on Linux), the Mac's own output while its data source is
  its headphone jack (``hdpn``), or an output whose name says so ("Headphones", "Headset",
  "AirPods"), or a USB unit whose own microphone's name does (a wired headset on a USB adapter:
  "AB17X USB Audio" plays, "Headset" listens); one named a speaker, the Mac's own speakers (``ispk``), a built-in, HDMI or
  DisplayPort output are speakers; anything else is unknown;
* **and opening the microphone switches nothing** (:meth:`Headphones.blocker`): the microphone
  is another device than the headphones, or the caller keeps it open all along, so the switch
  happened once, before.

Pure: no ``aqt``/``anki`` import; :class:`~.probe.HeadsetProbe` reads the devices.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from omnia.core.intelligence.speech.audio.headset.shared import (
    BLUETOOTH_TRANSPORTS,
    AudioEndpoint,
)

#: Where the sound goes: headphones, speakers, or a device that does not say.
HEADPHONES = "headphones"
SPEAKERS = "speakers"
UNKNOWN = "unknown"
#: Why a microphone may not listen while the sound plays, beside :data:`SPEAKERS` and
#: :data:`UNKNOWN`: the microphone and the headphones are one Bluetooth headset, which opening
#: the microphone would switch.
SWITCHES = "switches"
#: The Mac's own output's data sources: its headphone jack, its own speakers.
_JACK = "hdpn"
_INTERNAL_SPEAKERS = "ispk"
#: CoreAudio's transports that are speakers unless a name says otherwise: the Mac's own, HDMI,
#: DisplayPort.
_SPEAKER_TRANSPORTS = frozenset({"bltn", "hdmi", "dprt"})
#: Words in an output's name that say it is worn, lower case.
_WORN = (
    "headphone",
    "headset",
    "earphone",
    "earbud",
    "airpods",
    "buds",
    "hands-free",
    "handsfree",
    "a2dp",
)
#: Words in an output's name that say it is a speaker, lower case.
_SPEAKER_WORDS = ("speaker", "hdmi", "displayport")


class Headphones:
    """Tells headphones from speakers, and whether a microphone may listen over them."""

    @classmethod
    def kind(
        cls,
        output: AudioEndpoint,
        data_source: str = "",
        inputs: Sequence[AudioEndpoint] = (),
    ) -> str:
        """Where ``output`` (the default output) sends the sound: :data:`HEADPHONES`,
        :data:`SPEAKERS` or :data:`UNKNOWN`.

        Args:
            output: The default output as the system lists it.
            data_source: Its CoreAudio data source as four characters (``""``: none).
            inputs: This computer's microphones, for what an output on the same USB unit is.
        """
        if data_source == _JACK:
            return HEADPHONES
        if data_source == _INTERNAL_SPEAKERS:
            return SPEAKERS
        name = output.name.casefold()
        if any(word in name for word in _WORN):
            return HEADPHONES
        if any(word in name for word in _SPEAKER_WORDS):
            return SPEAKERS
        if output.transport in BLUETOOTH_TRANSPORTS or output.uid.startswith("bluez_"):
            return HEADPHONES
        if output.transport in _SPEAKER_TRANSPORTS:
            return SPEAKERS
        unit = output.usb_unit
        if unit and any(
            end.usb_unit == unit and any(word in end.name.casefold() for word in _WORN)
            for end in inputs
        ):
            return HEADPHONES
        return UNKNOWN

    @classmethod
    def blocker(cls, kind: str, shared: Optional[str], kept_open: bool) -> str:
        """Why a microphone may not listen while the output plays (``""``: it may).

        Args:
            kind: Where the sound goes (:meth:`kind`).
            shared: The Bluetooth headset that is both the microphone and the output, by name
                (``""``: they are two devices; None: not known).
            kept_open: The microphone is kept open all along, so opening it for a take
                switches nothing.
        """
        if kind != HEADPHONES:
            return kind if kind == SPEAKERS else UNKNOWN
        if shared is None and not kept_open:
            return UNKNOWN
        if shared and not kept_open:
            return SWITCHES
        return ""
