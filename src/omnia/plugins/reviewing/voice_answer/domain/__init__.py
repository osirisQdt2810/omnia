"""Voice Answer's domain: what a spoken answer is compared with, and what it earns (pure).

No ``aqt``/``anki`` import, so every rule here tests headless:

* :mod:`.answer` — the model answer and its key phrases, read out of a note's fields.
* :mod:`.answer_source` — which fields those are, on any note type: its own setting, else what
  the card shows.
* :mod:`.transcript` — what a speech model heard, cleaned into what a learner would type.
* :mod:`.check` — the three tiers of the check: key phrases, meaning, AI feedback.
* :mod:`.grading` — the measured grade a speaking card earns from its key-phrase coverage.
* :mod:`.shortcut` — whether the record key is free among the reviewer's own keys.
* :mod:`.recheck_choice` — the model the Pronunciation check re-checks with, always explicit.
* :mod:`.spoken_typing` — a spoken answer as it is typed into a card's box (a number written the
  way the card writes it).

When a hands-free answer starts and ends is the speech input seam's (``core/speech_input``),
which the Assistant's microphone shares.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.domain.answer import (
    PHRASE_SEPARATOR,
    AnswerFields,
    ModelAnswer,
    field_text,
    parse_field_list,
    split_phrases,
)
from omnia.plugins.reviewing.voice_answer.domain.answer_source import (
    CardView,
    ModelAnswerResolver,
)
from omnia.plugins.reviewing.voice_answer.domain.grading import CoverageGrader
from omnia.plugins.reviewing.voice_answer.domain.recheck_choice import RecheckChoice
from omnia.plugins.reviewing.voice_answer.domain.shortcut import (
    ReviewerShortcut,
    normalise_shortcut,
)
from omnia.plugins.reviewing.voice_answer.domain.spoken_typing import SpokenTyping
from omnia.plugins.reviewing.voice_answer.domain.transcript import TranscriptCleaner

__all__ = [
    "PHRASE_SEPARATOR",
    "AnswerFields",
    "CardView",
    "CoverageGrader",
    "ModelAnswer",
    "ModelAnswerResolver",
    "RecheckChoice",
    "ReviewerShortcut",
    "SpokenTyping",
    "TranscriptCleaner",
    "field_text",
    "normalise_shortcut",
    "parse_field_list",
    "split_phrases",
]
