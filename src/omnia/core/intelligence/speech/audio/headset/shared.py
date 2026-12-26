"""Whether the microphone and the speakers are one Bluetooth headset (:class:`SharedHeadset`).

A Bluetooth headset plays in its stereo profile (A2DP) and switches to its call profile (HFP:
mono, phone quality) the moment its own microphone opens, then back when it closes. Each switch
takes the better part of a second, and whatever plays meanwhile loses its start. That only
happens when the microphone listened with and the speakers played through are that one
headset, so this tells it from the devices the system lists (:class:`AudioEndpoint`).

Each system names a headset's two ends its own way:

* **macOS**: two CoreAudio devices with the headset's name, whose transport is Bluetooth
  (:data:`BLUETOOTH_TRANSPORTS`) and whose ids share its address (``00-11-22-33-44-55:input``
  and ``…:output``, the UIDs Qt reports);
* **Linux** (PulseAudio, PipeWire): a source and a sink whose ids carry ``bluez`` and the
  address (``bluez_input.00_11_22_33_44_55.0``, ``bluez_sink.00_11_22_33_44_55.a2dp_sink``);
* **Windows**: two endpoints named for their role and profile, "Headset (X Hands-Free AG
  Audio)" and "Headphones (X Stereo)": the same X, and a Bluetooth profile in a name.

The surest sign wins: the transport when CoreAudio gives both, else an address in both ids,
else the names.

Pure: no ``aqt``/``anki`` import; :class:`~.probe.HeadsetProbe` reads the devices.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

#: CoreAudio's transport types of a Bluetooth device, as their four characters
#: (``kAudioDeviceTransportTypeBluetooth``, ``…BluetoothLE``).
BLUETOOTH_TRANSPORTS = frozenset({"blue", "blea"})

#: A Bluetooth address, its six bytes joined by ``-``, ``_`` or ``:``.
_ADDRESS = r"[0-9A-Fa-f]{2}(?:[-_:][0-9A-Fa-f]{2}){5}"
#: The ids that carry a Bluetooth address: macOS's CoreAudio UID, and Linux's PulseAudio (or
#: PipeWire) source and sink names.
_BLUETOOTH_IDS = (
    re.compile(rf"^(?P<address>{_ADDRESS}):(?:input|output)$"),
    re.compile(
        rf"^bluez_(?:input|output|source|sink)\.(?P<address>{_ADDRESS})(?:\.|$)"
    ),
)
#: The ids of a USB sound unit's two ends, the unit's own part named: macOS's CoreAudio UID ends
#: with the stream's number, Linux's ALSA name with its profile.
_USB_IDS = (
    re.compile(r"^(?P<unit>AppleUSBAudioEngine:.+):\d+$"),
    re.compile(r"^alsa_(?:input|output)\.(?P<unit>usb-.+)\.[^.]+$"),
)
#: "Role (Name)", as Windows names an endpoint: the name inside the brackets.
_ROLE = re.compile(r"^[^(]*\((?P<inner>.+)\)\s*$")
#: Windows' "2- " in front of a second device of the same name.
_COPY = re.compile(r"^\d+\s*-\s*")
#: The profile words a device name ends with, lower case, longest first (stripped to compare).
_PROFILE_WORDS = (
    "hands-free ag audio",
    "hands-free",
    "handsfree",
    "hands free",
    "ag audio",
    "stereo",
    "hfp",
    "a2dp",
)
#: Words in a name that say the device is Bluetooth ("Stereo" alone does not: a wired one may).
_BLUETOOTH_WORDS = (
    "hands-free",
    "handsfree",
    "hands free",
    "ag audio",
    "hfp",
    "a2dp",
    "bluetooth",
)


@dataclass(frozen=True)
class AudioEndpoint:
    """One input or output of this computer, as the system lists it.

    Attributes:
        name: What the system calls it ("MacBook Air Microphone", "Headset (X Hands-Free)").
        uid: The system's id for it, as Qt reports it: CoreAudio's UID on macOS, the PulseAudio
            name on Linux, the endpoint id on Windows (``""``: unknown).
        transport: CoreAudio's transport type as four characters (``"blue"``), on macOS only
            (``""``: unknown).
        default: Whether it is the system's default input (or output).
    """

    name: str
    uid: str = ""
    transport: str = ""
    default: bool = False

    @property
    def address(self) -> str:
        """The Bluetooth address its id carries, upper case without separators (``""``: none)."""
        for pattern in _BLUETOOTH_IDS:
            found = pattern.match(self.uid)
            if found:
                return re.sub(r"[-_:]", "", found.group("address")).upper()
        return ""

    @property
    def usb_unit(self) -> str:
        """The USB sound unit its id names, the same for the unit's microphone and output
        (``""``: none)."""
        for pattern in _USB_IDS:
            found = pattern.match(self.uid)
            if found:
                return found.group("unit")
        return ""


class SharedHeadset:
    """Tells the Bluetooth headset that is both a microphone and the speakers."""

    @classmethod
    def among(
        cls,
        inputs: Sequence[AudioEndpoint],
        outputs: Sequence[AudioEndpoint],
        microphone: str = "",
    ) -> Optional[str]:
        """The headset that is both the microphone and the default output, by name.

        Args:
            inputs: Every input connected now.
            outputs: Every output connected now.
            microphone: The chosen microphone's name; ``""``, or one not connected, is the
                default input (as a stream opens it).

        Returns:
            The headset's name; ``""`` when the two are not one Bluetooth headset; None when
            there is no such microphone or no default output.
        """
        candidates = [end for end in inputs if microphone and end.name == microphone]
        candidates += [end for end in inputs if end.default]
        mic = candidates[0] if candidates else None
        speakers = next((end for end in outputs if end.default), None)
        if mic is None or speakers is None:
            return None
        return cls.name_of(mic, speakers)

    @classmethod
    def name_of(cls, microphone: AudioEndpoint, speakers: AudioEndpoint) -> str:
        """The headset ``microphone`` and ``speakers`` both are, by name (``""``: they are not
        one Bluetooth headset)."""
        name = cls.core(speakers.name) or cls.core(microphone.name) or speakers.name
        if microphone.transport and speakers.transport:
            both = {microphone.transport, speakers.transport} <= BLUETOOTH_TRANSPORTS
            return name if both and cls.same(microphone, speakers) else ""
        if microphone.address and speakers.address:
            return name if microphone.address == speakers.address else ""
        mine = cls.core(microphone.name).casefold()
        said = f"{microphone.name} {speakers.name}".casefold()
        if mine and mine == cls.core(speakers.name).casefold():
            return name if any(word in said for word in _BLUETOOTH_WORDS) else ""
        return ""

    @classmethod
    def core(cls, name: str) -> str:
        """``name`` without what only says its role or profile: "Headphones (2- X Stereo)" is
        "X"."""
        text = name.strip()
        found = _ROLE.match(text)
        if found:
            text = found.group("inner").strip()
        text = _COPY.sub("", text)
        stripped = True
        while stripped:
            stripped = False
            lowered = text.casefold()
            for word in _PROFILE_WORDS:
                if lowered == word or lowered.endswith(f" {word}"):
                    text = text[: len(text) - len(word)].rstrip(" -")
                    stripped = True
                    break
        return " ".join(text.split())

    @classmethod
    def same(cls, one: AudioEndpoint, other: AudioEndpoint) -> bool:
        """Whether two Bluetooth devices (or two profiles of one) are one headset: one
        address, else one name."""
        if one.address and other.address:
            return one.address == other.address
        mine = cls.core(one.name).casefold()
        return bool(mine) and mine == cls.core(other.name).casefold()
