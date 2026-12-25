"""What the speech model is told before it hears an answer ("Bias recognition"), and its settings.

Modules:

- ``strength``: the seven levels, by increasing hint (:data:`STRENGTHS`), reading a stored one and
  the switch it replaced (:class:`HintStrength`), and which the chosen models cannot use
  (:class:`HintAvailability`).
- ``hint``: :class:`RecognitionHint`, the interface every level implements: one take heard with
  the level's prompt and its retry (:class:`Hearing`), from what it reads of the card
  (:class:`HintCard`) and what it may ask (:class:`HintAids`).
- ``echo``: :class:`PromptEcho`, a transcript that repeats its prompt (heard again without it).
- ``registry``: :data:`HINTS`, the levels by the id the setting stores.
- ``aids``: :class:`HintAids`, what a level may ask beyond the speech model (sound-alikes, the
  Scoring model).
- ``catalogs``: :class:`SpeechCatalogs`, the speech endpoints' catalogs read once as
  Voice Answer turns on, so scoring by default is known.
- ``fields``: Voice Answer's recognition settings (under Recognition), declared once.

One subpackage per level: ``off`` (no prompt), ``acoustic`` (no prompt, the take scored against
the answer after), ``light`` (the card's context, the answer masked), ``lead_in`` (an example
sentence cut right before the answer) and ``full`` (the expected answer); ``among_words`` holds
the two that hide a one-word answer among others: Sound-alikes, and Word list, which ends with
the Acoustic check. Importing this package registers every one.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic import (
    AcousticCheck,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.aids import (
    HintAids,
    TranscriptScoring,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words import (
    ItemsHint,
    SoundAlikeHint,
    WordListHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.catalogs import (
    SpeechCatalogs,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.full import AnswerHint
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    Acceptance,
    Hearing,
    HintCard,
    HintPrompt,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.lead_in import (
    LeadInFields,
    LeadInHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.light import (
    ContextFields,
    ContextHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.off import NoHint
from omnia.plugins.reviewing.voice_answer.listening.recognition.registry import (
    HINTS,
    HintRegistry,
    register_hint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    PROMPTED,
    STRENGTHS,
    HintAvailability,
    HintStrength,
)

__all__ = [
    "HINTS",
    "PROMPTED",
    "STRENGTHS",
    "Acceptance",
    "AcousticCheck",
    "AnswerHint",
    "ContextFields",
    "ContextHint",
    "Hearing",
    "HintAids",
    "HintAvailability",
    "HintCard",
    "HintPrompt",
    "HintRegistry",
    "HintStrength",
    "ItemsHint",
    "LeadInFields",
    "LeadInHint",
    "NoHint",
    "RecognitionHint",
    "SoundAlikeHint",
    "SpeechCatalogs",
    "TranscriptScoring",
    "WordListHint",
    "register_hint",
]
