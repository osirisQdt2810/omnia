"""A Bluetooth headset that is both the microphone and the speakers, over one review session.

- ``session``: what the Bluetooth headset setting does (:class:`HeadsetSession`).
- ``quiet_sound``: the sound without a sound that keeps the headset playing between two cards
  (:class:`QuietSound`; pure).
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.reviewer.headset.quiet_sound import QuietSound
from omnia.plugins.reviewing.voice_answer.reviewer.headset.session import (
    PAGE_OWNER,
    HeadsetSession,
)

__all__ = ["PAGE_OWNER", "HeadsetSession", "QuietSound"]
