"""This computer's microphones, by name, through Qt's media devices.

The learner can pick a microphone instead of the system default (Voice Answer's "Microphone"):
a Mac's built-in microphone, say, so that a Bluetooth headset does not switch to its call
profile the moment its own microphone opens. A choice is stored by the device's description,
the name the system shows; :meth:`Microphones.find` looks it up again each time a stream opens,
and an empty name, or one that is not connected now, is the system default.

When one sends no sound (ADR-117), :meth:`Microphones.instead_of` names another to offer: the
computer's own built-in microphone first (:data:`BUILT_IN_WORDS`), never a headset's.

Not re-exported from :mod:`omnia.core.intelligence.speech.audio` (whose modules are
stdlib-only): Qt is imported inside the methods, so this module still imports headless, where it
lists no microphone.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.components.logs import get_logger

logger = get_logger("speech_input")

#: Words in the name of a computer's own microphone, as macOS and Windows show it ("MacBook Air
#: Microphone", "Built-in Microphone", "Microphone Array (Realtek(R) Audio)"), lower case.
BUILT_IN_WORDS = ("macbook", "imac", "built-in", "internal", "array")


class Microphones:
    """Lists and finds this computer's audio inputs (main thread)."""

    @staticmethod
    def names() -> tuple[str, ...]:
        """Every connected microphone's name, in the system's order (none headless)."""
        try:
            from PyQt6.QtMultimedia import QMediaDevices
        except ImportError:
            return ()
        try:
            found = [
                str(device.description()) for device in QMediaDevices.audioInputs()
            ]
        # Boundary: an audio backend that cannot list its devices costs the list, not the form.
        except Exception:
            logger.exception("speech_input: could not list the microphones")
            return ()
        return tuple(dict.fromkeys(name for name in found if name))

    @staticmethod
    def find(name: str) -> Optional[Any]:
        """The connected ``QAudioDevice`` called ``name``; None for the system default (an
        empty name, or one not connected now)."""
        if not name:
            return None
        from PyQt6.QtMultimedia import QMediaDevices

        for device in QMediaDevices.audioInputs():
            if str(device.description()) == name:
                return device
        logger.info("speech_input: microphone %r is not connected: the default", name)
        return None

    @staticmethod
    def default_name() -> str:
        """The system default microphone's name (``""`` headless, or with none)."""
        try:
            from PyQt6.QtMultimedia import QMediaDevices
        except ImportError:
            return ""
        device = QMediaDevices.defaultAudioInput()
        return "" if device.isNull() else str(device.description())

    @classmethod
    def instead_of(cls, name: str) -> str:
        """Another connected microphone to offer in place of ``name`` (``""``: none)."""
        return cls.pick_other(cls.names(), name)

    @staticmethod
    def pick_other(names: tuple[str, ...], name: str) -> str:
        """Of ``names``, the one to offer instead of ``name``: a built-in microphone first,
        then the first other one; ``""`` when there is none."""
        others = [other for other in names if other and other != name]
        for other in others:
            if any(word in other.lower() for word in BUILT_IN_WORDS):
                return other
        return others[0] if others else ""

    @classmethod
    def choices(cls) -> dict[str, str]:
        """``{name: name}`` of the connected microphones, after ``""`` (the system default)."""
        return {"": "", **{name: name for name in cls.names()}}
