"""This computer's microphones, by name, through Qt's media devices.

The learner can pick a microphone instead of the system default (Voice Answer's "Microphone"):
a Mac's built-in microphone, say, so that a Bluetooth headset does not switch to its call
profile the moment its own microphone opens. A choice is stored by the device's description,
the name the system shows; :meth:`Microphones.find` looks it up again each time a stream opens,
and an empty name, or one that is not connected now, is the system default.

Not re-exported from :mod:`omnia.core.intelligence.speech.audio` (whose modules are
stdlib-only): Qt is imported inside the methods, so this module still imports headless, where it
lists no microphone.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.components.logs import get_logger

logger = get_logger("speech_input")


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

    @classmethod
    def choices(cls) -> dict[str, str]:
        """``{name: name}`` of the connected microphones, after ``""`` (the system default)."""
        return {"": "", **{name: name for name in cls.names()}}
