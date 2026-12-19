"""Where the Acoustic check's candidates come from: one :class:`CandidateSource` per kind.

- ``source``: :class:`CandidateSource`, the interface, and :data:`MIN_LIKENESS`.
- ``weighed``: :class:`Candidate`, one transcript the Scoring model weighs.
- ``take``: :class:`HeardTake`, the transcript every candidate is written from, in its style.
- ``whole``: :class:`WholeAnswerSource`, each accepted answer, whole.
- ``key_phrase``: :class:`KeyPhraseSource`, each key phrase the transcript missed, put where
  something like it was heard.
- ``aligned_stretch``: :class:`AlignedStretchSource`, each stretch of the answer aligned with
  the transcript yet heard otherwise, put in place (a long answer without key phrases).

The Acoustic check composes them
(:class:`~omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.AcousticCandidates`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.aligned_stretch import (
    MAX_STRETCH,
    AlignedStretchSource,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.key_phrase import (
    KeyPhraseSource,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.source import (
    MIN_LIKENESS,
    CandidateSource,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.take import (
    END_MARKS,
    HeardTake,
    TranscriptStyle,
    fold,
    put_in,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.weighed import (
    Candidate,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.whole import (
    WholeAnswerSource,
)

__all__ = [
    "END_MARKS",
    "MAX_STRETCH",
    "MIN_LIKENESS",
    "AlignedStretchSource",
    "Candidate",
    "CandidateSource",
    "HeardTake",
    "KeyPhraseSource",
    "TranscriptStyle",
    "WholeAnswerSource",
    "fold",
    "put_in",
]
