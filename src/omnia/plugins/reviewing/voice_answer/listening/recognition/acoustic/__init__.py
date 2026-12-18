"""Hint strength Acoustic check: no prompt; once heard, the take is scored against the answer.

- ``acoustic_check``: :class:`AcousticCheck`, the level.
- ``candidates``: :class:`AcousticCandidates`, what is scored (the transcript as heard, the
  answer written as the transcript is, and, for a long answer, each missed key phrase put in
  where the transcript has something like it, each a :class:`Candidate`) and what the scores
  accept.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.acoustic_check import (
    AcousticCheck,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.candidates import (
    AcousticCandidates,
    AcousticVerdict,
    Candidate,
)

__all__ = ["AcousticCandidates", "AcousticCheck", "AcousticVerdict", "Candidate"]
