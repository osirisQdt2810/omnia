"""How each part of a stepped answer is asked.

- ``forms``: :class:`PartForms`, the form of each part, from Memory Stages' decision.
- ``choices``: :class:`PartChoices`, a choice between this note's part and other notes'.
- ``cue``: :class:`PartCue`, how each of a part's sentences starts.
- ``weak``: :class:`WeakParts`, the parts' last scores on the card, and the weakest one.
- ``plan``: :class:`AskPlan`, every part of a showing asked in its form (:class:`AskedPart`).

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.plugins.samples.sample.interview_speaking.step_through.asking.choices import (
    Choice,
    PartChoices,
    PoolNote,
    first_sentence,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking.cue import (
    PartCue,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking.forms import (
    CHOICE,
    CUE,
    SAY,
    TYPE,
    PartForms,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking.plan import (
    AskedPart,
    AskPlan,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking.weak import (
    KEY,
    WeakParts,
)

__all__ = [
    "CHOICE",
    "CUE",
    "KEY",
    "SAY",
    "TYPE",
    "AskPlan",
    "AskedPart",
    "Choice",
    "PartChoices",
    "PartCue",
    "PartForms",
    "PoolNote",
    "WeakParts",
    "first_sentence",
]
