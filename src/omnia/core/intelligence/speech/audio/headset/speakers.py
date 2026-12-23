"""Which profile the speakers are in now, music or call (:class:`OutputProfile`).

A Bluetooth headset plays in its music profile (A2DP: stereo, 44.1 or 48 kHz) until its own
microphone opens, then in its call profile (HFP: mono, 8, 16 or 24 kHz) until it closes. The
system shows the switch its own way, and :class:`OutputState` carries what is read of it:

* **macOS**: the output stays one CoreAudio device whose nominal sample rate drops to the call
  rate and comes back up (``rate``);
* **Windows**: the "Headphones (X Stereo)" endpoint gives way to "Headset (X Hands-Free AG
  Audio)", as the default output or by leaving the list (``endpoint``, ``listed``);
* **Linux** (PulseAudio): the card's sink changes from ``bluez_sink.<address>.a2dp_sink`` to
  ``….headset_head_unit``, one address in both.

The music profile is what the output was while the microphone was closed
(:meth:`OutputProfile.remember`), so "back" means that rate, or that endpoint, again.

Pure: no ``aqt``/``anki`` import; :class:`~.probe.HeadsetProbe` reads the state.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.core.intelligence.speech.audio.headset.shared import (
    AudioEndpoint,
    SharedHeadset,
)

#: What the speakers are doing now: in their music profile, in their call profile, or another
#: device altogether (the output changed: no switch of the headset to wait for).
MUSIC = "music"
CALL = "call"
ELSEWHERE = "elsewhere"
#: The lowest rate a music profile plays at; a call profile plays below it (8, 16 or 24 kHz).
MUSIC_MIN_HZ = 32_000.0


@dataclass(frozen=True)
class OutputState:
    """The default output as it is now.

    Attributes:
        endpoint: The default output (its UID, and its name where the system names it).
        rate: Its nominal sample rate in Hz, read from CoreAudio on macOS (0: not read).
        listed: The UIDs of every output listed now (empty: not read).
    """

    endpoint: AudioEndpoint
    rate: float = 0.0
    listed: frozenset[str] = frozenset()


class OutputProfile:
    """Tells the speakers' profile now from what they were in their music profile."""

    def __init__(self) -> None:
        self._music: Optional[OutputState] = None

    @property
    def known(self) -> bool:
        """Whether the music profile has been seen, so a profile can be told."""
        return self._music is not None

    def remember(self, state: Optional[OutputState]) -> None:
        """``state`` is the output in its music profile (the microphone is closed); a rate
        below a music one, or nothing read, leaves what was remembered."""
        if state is None or (state.rate and state.rate < MUSIC_MIN_HZ):
            return
        self._music = state

    def of(self, state: Optional[OutputState]) -> Optional[str]:
        """:data:`MUSIC`, :data:`CALL` or :data:`ELSEWHERE` for ``state`` (None: nothing was
        read, or the music profile is not known)."""
        music = self._music
        if state is None or music is None:
            return None
        if music.rate and state.rate:
            if state.endpoint.uid != music.endpoint.uid:
                return ELSEWHERE
            if state.rate == music.rate:
                return MUSIC
            return CALL if state.rate < MUSIC_MIN_HZ else ELSEWHERE
        if state.endpoint.uid == music.endpoint.uid:
            return MUSIC
        gone = bool(state.listed) and music.endpoint.uid not in state.listed
        if gone or SharedHeadset.same(state.endpoint, music.endpoint):
            return CALL
        return ELSEWHERE
