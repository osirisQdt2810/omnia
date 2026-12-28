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
- ``making``: :class:`CannedFilms` and :class:`CannedTapes`, what the windows that make notes
  find in a film and in sounds.
- ``server``: :class:`CannedServer`, no network in a shot, and a canned omnia-infer server
  behind every endpoint.
"""

from __future__ import annotations

from scripts.dev.guide_shots.driver.fakes.audio import (
    CannedLiveInput,
    CannedRecorder,
    silent_wav,
)
from scripts.dev.guide_shots.driver.fakes.making import CannedFilms, CannedTapes
from scripts.dev.guide_shots.driver.fakes.providers import (
    CANNED,
    CannedLLM,
    CannedScript,
    CannedSpeech,
    CannedSTT,
    CannedTTS,
)
from scripts.dev.guide_shots.driver.fakes.runtimes import CannedRuntimes
from scripts.dev.guide_shots.driver.fakes.server import CannedServer
from scripts.dev.guide_shots.driver.fakes.services import CannedServices
from scripts.dev.guide_shots.driver.fakes.sync import CannedSync

__all__ = [
    "CANNED",
    "CannedFilms",
    "CannedLLM",
    "CannedLiveInput",
    "CannedRecorder",
    "CannedRuntimes",
    "CannedSTT",
    "CannedScript",
    "CannedServer",
    "CannedServices",
    "CannedSpeech",
    "CannedSync",
    "CannedTTS",
    "CannedTapes",
    "silent_wav",
]
