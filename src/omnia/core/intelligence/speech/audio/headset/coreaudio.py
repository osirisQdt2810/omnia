"""How each audio device is connected, and the speakers' sample rate, on macOS (:class:`CoreAudio`).

Qt says what a device is called and its id (CoreAudio's UID, on macOS) but not how it is
connected; CoreAudio does (``kAudioDevicePropertyTransportType``): ``blue`` for Bluetooth,
``bltn`` for the Mac's own, ``usb `` for USB. It is read straight from the system's frameworks
with the standard library's :mod:`ctypes`, so nothing is vendored and nothing is compiled, and
only on macOS: anywhere else, or when a call fails, it knows nothing, and
:class:`~.shared.SharedHeadset` goes by ids and names instead.

The default output's nominal sample rate (``kAudioDevicePropertyNominalSampleRate``) tells a
Bluetooth headset's profile: it drops to the call rate while the headset's microphone is open
(:class:`~.speakers.OutputProfile`). It is read every few milliseconds while a switch is
watched, so the frameworks are loaded once.

The default output's data source (``kAudioDevicePropertyDataSource``, in the output scope) says
where the Mac's own output goes: ``hdpn`` for headphones in its jack, ``ispk`` for its own
speakers (:class:`~.headphones.Headphones`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import functools
import struct
import sys
from typing import Any, Optional

from omnia.core.components.logs import get_logger

logger = get_logger("speech_input")

#: ``kAudioObjectSystemObject``: the object every device hangs off.
_SYSTEM = 1
#: ``kCFStringEncodingUTF8``.
_UTF8 = 0x08000100
#: The longest device name or UID read, in bytes.
_TEXT_MAX = 1024


class _Address(ctypes.Structure):
    """``AudioObjectPropertyAddress``: which property, in which scope, of which element."""

    _fields_ = (
        ("selector", ctypes.c_uint32),
        ("scope", ctypes.c_uint32),
        ("element", ctypes.c_uint32),
    )


def _code(four: str) -> int:
    """A four-character code (``"tran"``) as CoreAudio's ``UInt32``."""
    return int(struct.unpack(">I", four.encode("ascii"))[0])


class CoreAudio:
    """Reads CoreAudio's devices, on macOS only."""

    @classmethod
    def transports(cls) -> dict[str, str]:
        """``{UID: transport}`` of every audio device, the transport as its four characters
        (``{}`` off macOS, or when CoreAudio cannot be read)."""
        if sys.platform != "darwin":
            return {}
        try:
            return cls._read()
        # Boundary: a framework that cannot be loaded or read costs the transports (the names
        # still tell), never the caller.
        except (OSError, AttributeError, ValueError, struct.error):
            logger.exception("speech_input: could not read CoreAudio's devices")
            return {}

    @classmethod
    def default_output(cls) -> Optional[tuple[str, float]]:
        """The default output's UID and nominal sample rate in Hz (None off macOS, or when
        CoreAudio cannot be read)."""
        if sys.platform != "darwin":
            return None
        try:
            audio, foundation = cls._frameworks()
            device = cls._number(audio, _SYSTEM, "dOut")
            if not device:
                return None
            uid = cls._text(audio, foundation, device, "uid ")
            rate = cls._rate(audio, device)
        # Boundary: an output that cannot be read costs the watch (the audio waits a fixed
        # time), never the caller.
        except (OSError, AttributeError, ValueError, struct.error):
            logger.exception("speech_input: could not read the default output")
            return None
        return (uid, rate) if uid and rate else None

    @classmethod
    def output_source(cls) -> str:
        """The default output's data source as its four characters (``"hdpn"``: headphones in
        the Mac's jack, ``"ispk"``: its own speakers; ``""``: it has none, off macOS, or when
        CoreAudio cannot be read)."""
        if sys.platform != "darwin":
            return ""
        try:
            audio, _foundation = cls._frameworks()
            device = cls._number(audio, _SYSTEM, "dOut")
            source = cls._number(audio, device, "ssrc", "outp") if device else None
        # Boundary: an output that cannot be read is an unknown one (nothing listens over
        # it), never the caller's failure.
        except (OSError, AttributeError, ValueError, struct.error):
            logger.exception("speech_input: could not read the output's data source")
            return ""
        return cls.four_chars(source) if source else ""

    @staticmethod
    def four_chars(code: int) -> str:
        """A ``UInt32`` four-character code as its characters (``0x626C7565`` is ``"blue"``)."""
        return struct.pack(">I", code).decode("ascii", "replace")

    @classmethod
    def _read(cls) -> dict[str, str]:
        audio, foundation = cls._frameworks()
        found: dict[str, str] = {}
        for device in cls._devices(audio):
            uid = cls._text(audio, foundation, device, "uid ")
            transport = cls._number(audio, device, "tran")
            if uid and transport is not None:
                found[uid] = cls.four_chars(transport)
        return found

    @staticmethod
    @functools.cache
    def _frameworks() -> tuple[Any, Any]:
        """CoreAudio and CoreFoundation, loaded and typed once."""
        audio = CoreAudio._library("CoreAudio")
        foundation = CoreAudio._library("CoreFoundation")
        audio.AudioObjectGetPropertyDataSize.restype = ctypes.c_int32
        audio.AudioObjectGetPropertyData.restype = ctypes.c_int32
        foundation.CFStringGetCString.restype = ctypes.c_bool
        foundation.CFStringGetCString.argtypes = (
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_long,
            ctypes.c_uint32,
        )
        foundation.CFRelease.argtypes = (ctypes.c_void_p,)
        return audio, foundation

    @staticmethod
    def _library(name: str) -> Any:
        path = ctypes.util.find_library(name)
        if not path:
            raise OSError(f"{name} is not on this system")
        return ctypes.CDLL(path)

    @staticmethod
    def _address(selector: str, scope: str = "glob") -> _Address:
        # The global scope (unless another is named) and the main element: what a whole
        # device says of itself.
        return _Address(_code(selector), _code(scope), 0)

    @classmethod
    def _devices(cls, audio: Any) -> list[int]:
        """The ids of every audio device (``kAudioHardwarePropertyDevices``)."""
        address = cls._address("dev#")
        size = ctypes.c_uint32(0)
        if audio.AudioObjectGetPropertyDataSize(
            _SYSTEM, ctypes.byref(address), 0, None, ctypes.byref(size)
        ):
            return []
        ids = (ctypes.c_uint32 * (size.value // ctypes.sizeof(ctypes.c_uint32)))()
        if audio.AudioObjectGetPropertyData(
            _SYSTEM, ctypes.byref(address), 0, None, ctypes.byref(size), ids
        ):
            return []
        return list(ids)

    @classmethod
    def _number(
        cls, audio: Any, device: int, selector: str, scope: str = "glob"
    ) -> int | None:
        """A ``UInt32`` property of ``device`` in ``scope`` (None: it has none)."""
        value = ctypes.c_uint32(0)
        size = ctypes.c_uint32(ctypes.sizeof(value))
        address = cls._address(selector, scope)
        if audio.AudioObjectGetPropertyData(
            device,
            ctypes.byref(address),
            0,
            None,
            ctypes.byref(size),
            ctypes.byref(value),
        ):
            return None
        return int(value.value)

    @classmethod
    def _rate(cls, audio: Any, device: int) -> float:
        """``device``'s nominal sample rate in Hz (0: it has none)."""
        value = ctypes.c_double(0.0)
        size = ctypes.c_uint32(ctypes.sizeof(value))
        address = cls._address("nsrt")
        if audio.AudioObjectGetPropertyData(
            device,
            ctypes.byref(address),
            0,
            None,
            ctypes.byref(size),
            ctypes.byref(value),
        ):
            return 0.0
        return float(value.value)

    @classmethod
    def _text(cls, audio: Any, foundation: Any, device: int, selector: str) -> str:
        """A ``CFString`` property of ``device`` (``""``: it has none); the string the call
        hands over is released here."""
        value = ctypes.c_void_p(None)
        size = ctypes.c_uint32(ctypes.sizeof(value))
        address = cls._address(selector)
        if (
            audio.AudioObjectGetPropertyData(
                device,
                ctypes.byref(address),
                0,
                None,
                ctypes.byref(size),
                ctypes.byref(value),
            )
            or not value.value
        ):
            return ""
        buffer = ctypes.create_string_buffer(_TEXT_MAX)
        try:
            if not foundation.CFStringGetCString(value.value, buffer, _TEXT_MAX, _UTF8):
                return ""
        finally:
            foundation.CFRelease(value.value)
        return buffer.value.decode("utf-8", "replace")
