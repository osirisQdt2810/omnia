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
* :mod:`.check` — the Pronunciation check both pages run on a take: its state, its panel's
  payload and the voice that reads the expected text.
* :mod:`.modes` — how the check listens: Words, or Sounds (ADR-101).
* :mod:`.phonemes` — Sounds mode's comparison: a phoneme model's IPA against the answer's.
* :mod:`.dictionary` — how an English word is said, looked up offline.

Modules:

- ``alignment``: Lining up what was expected with what was heard, word by word (pure).
- ``confidence``: How sure the model was of a word, in three bands a page can show (pure).
- ``payload``: Transcripts and alignments as JSON rows a page draws, every word already in words
  (pure).
- ``take``: One recording kept for replay, in the system's temp folder and nowhere else (pure,
  stdlib).
- ``verdict``: Is it me or the model? A verdict for each expected word the learner's take got
  wrong (pure).
- ``words``: The words of a transcript or an answer, as units a comparison can line up (pure).
"""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.alignment import (
    EXTRA,
    MATCH,
    MISSING,
    SUBSTITUTED,
    AlignedPair,
    Alignment,
    WordAligner,
)
from omnia.core.intelligence.speech.pronunciation.confidence import (
    DOUBTFUL,
    SURE,
    UNKNOWN,
    UNSURE,
    ConfidenceBands,
)
from omnia.core.intelligence.speech.pronunciation.payload import SpeechPayload
from omnia.core.intelligence.speech.pronunciation.take import TakeFile
from omnia.core.intelligence.speech.pronunciation.verdict import (
    BIGGER_HEARS,
    HARD_FOR_MODEL,
    PRACTISE,
    UNCHECKED,
    PronunciationJudge,
    WordVerdict,
)
from omnia.core.intelligence.speech.pronunciation.words import SpokenWords, Token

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
