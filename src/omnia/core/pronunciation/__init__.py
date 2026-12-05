"""Speech diagnostics: what a speech model heard, word by word, against what was meant (pure).

Shared by the speech-recognition playground (AI settings) and Voice Answer's Pronunciation
check. No ``aqt``/``anki`` import; nothing here grades a card.

* :mod:`.words` — :class:`SpokenWords`: text and transcripts cut into comparable tokens.
* :mod:`.alignment` — :class:`WordAligner`: expected against heard, word by word (match,
  substituted, missing, extra).
* :mod:`.confidence` — :class:`ConfidenceBands`: a word's probability as sure / unsure /
  doubtful.
* :mod:`.verdict` — :class:`PronunciationJudge`: "is it me or the model?" per mismatched word.
* :mod:`.payload` — :class:`SpeechPayload`: the rows the pages draw, worded.
* :mod:`.take` — :class:`TakeFile`: the latest recording, kept in the temp folder for replay.
"""

from __future__ import annotations

from omnia.core.pronunciation.alignment import (
    EXTRA,
    MATCH,
    MISSING,
    SUBSTITUTED,
    AlignedPair,
    Alignment,
    WordAligner,
)
from omnia.core.pronunciation.confidence import (
    DOUBTFUL,
    SURE,
    UNKNOWN,
    UNSURE,
    ConfidenceBands,
)
from omnia.core.pronunciation.payload import SpeechPayload
from omnia.core.pronunciation.take import TakeFile
from omnia.core.pronunciation.verdict import (
    BIGGER_HEARS,
    HARD_FOR_MODEL,
    PRACTISE,
    UNCHECKED,
    PronunciationJudge,
    WordVerdict,
)
from omnia.core.pronunciation.words import SpokenWords, Token

__all__ = [
    "BIGGER_HEARS",
    "DOUBTFUL",
    "EXTRA",
    "HARD_FOR_MODEL",
    "MATCH",
    "MISSING",
    "PRACTISE",
    "SUBSTITUTED",
    "SURE",
    "UNCHECKED",
    "UNKNOWN",
    "UNSURE",
    "AlignedPair",
    "Alignment",
    "ConfidenceBands",
    "PronunciationJudge",
    "SpeechPayload",
    "SpokenWords",
    "TakeFile",
    "Token",
    "WordAligner",
    "WordVerdict",
]
