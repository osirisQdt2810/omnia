"""Memory Stages' journey preview: one real card, asked as each simulated review would ask it.

A card template's Preview covers the settings window with a page of its own, showing a random
card of the template drawn as reviewing draws it, review after review as if every answer were
Good, then the next random note's journey.

- ``fsrs``: :class:`~.fsrs.FsrsModel`, FSRS for Good answers on a preset's :class:`~.fsrs.Scheduling`.
- ``simulation``: :class:`~.simulation.LearningJourney`, one note's reviews, forward only, each
  planned by the plugin's own planner.
- ``caption``: :class:`~.caption.StepCaption`, what the info bar says of a review, and why.
- ``preview``: :class:`~.preview.JourneyPreview`, Preview to Back: Flip, Next, the notes.
- ``view``: :class:`~.view.JourneyView`, the page itself (Qt).

``fsrs``, ``simulation`` and ``caption`` are pure; ``preview`` reaches Anki only through
``anki_compat``, and ``view`` is only loaded inside Anki.
"""

from omnia.gui.reviewing.word_mastery.journey.caption import StepCaption
from omnia.gui.reviewing.word_mastery.journey.fsrs import (
    FsrsModel,
    MemoryState,
    Scheduling,
)
from omnia.gui.reviewing.word_mastery.journey.preview import JourneyPreview
from omnia.gui.reviewing.word_mastery.journey.simulation import (
    MAX_STEPS,
    JourneyStep,
    LearningJourney,
    Reason,
)

__all__ = [
    "MAX_STEPS",
    "FsrsModel",
    "JourneyPreview",
    "JourneyStep",
    "LearningJourney",
    "MemoryState",
    "Reason",
    "Scheduling",
    "StepCaption",
]
