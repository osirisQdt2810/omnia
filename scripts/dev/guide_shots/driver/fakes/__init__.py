"""Canned stand-ins for everything a picture must not depend on: no microphone, no network.

- ``audio``: :class:`CannedRecorder` and :class:`CannedLiveInput`, Voice Answer's microphone.
- ``providers``: :class:`CannedSTT`, :class:`CannedLLM`, :class:`CannedTTS`, answering from a
  :class:`CannedScript`.
- ``services``: :class:`CannedServices`, which puts them in place and takes them away.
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
    CannedSTT,
    CannedTTS,
)
from scripts.dev.guide_shots.driver.fakes.services import CannedServices

__all__ = [
    "CANNED",
    "CannedLLM",
    "CannedLiveInput",
    "CannedRecorder",
    "CannedSTT",
    "CannedScript",
    "CannedServices",
    "CannedTTS",
    "silent_wav",
]
