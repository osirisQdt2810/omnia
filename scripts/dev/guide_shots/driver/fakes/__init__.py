"""Canned stand-ins for everything a picture must not depend on: no microphone, no network.

- ``audio``: :class:`CannedRecorder` and :class:`CannedLiveInput`, the microphone.
- ``providers``: the canned speech-to-text, text model and voice, and the shadows of every
  registered provider, answering from a :class:`CannedScript`.
- ``services``: :class:`CannedServices`, which puts the microphone and providers in place and
  takes them away.
- ``runtimes``: :class:`CannedRuntimes`, native runtimes shown installed and omnia-infer
  running, with nothing installed.
- ``sync``: :class:`CannedSync`, the Sync pane's world: addresses, Tailscale, the sharing
  socket, the other computer.
"""

from __future__ import annotations

from scripts.dev.guide_shots.driver.fakes.audio import (
    CannedLiveInput,
    CannedRecorder,
    silent_wav,
)
from scripts.dev.guide_shots.driver.fakes.providers import (
    CANNED,
    CannedLLM,
    CannedScript,
    CannedSpeech,
    CannedSTT,
    CannedTTS,
)
from scripts.dev.guide_shots.driver.fakes.runtimes import CannedRuntimes
from scripts.dev.guide_shots.driver.fakes.services import CannedServices
from scripts.dev.guide_shots.driver.fakes.sync import CannedSync

__all__ = [
    "CANNED",
    "CannedLLM",
    "CannedLiveInput",
    "CannedRecorder",
    "CannedRuntimes",
    "CannedSTT",
    "CannedScript",
    "CannedServices",
    "CannedSpeech",
    "CannedSync",
    "CannedTTS",
    "silent_wav",
]
