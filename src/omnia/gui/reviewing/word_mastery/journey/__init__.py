"""Memory Stages' journey preview: one real card, asked as each simulated review would ask it.

A card template's Preview covers the settings window with a page of its own, showing a random
card of the template drawn as reviewing draws it, review after review, each answered with the
grade the learner picks (Again, Hard, Good, Easy), then another random note's journey.

- ``fsrs``: :class:`~.fsrs.FsrsModel`, FSRS-6 for all four grades on a preset's
  :class:`~.fsrs.Scheduling`.
- ``scheduler``: :class:`~.scheduler.CardScheduler`, Anki's scheduler for one simulated card:
  its learning and relearning steps, lapses and intervals.
- ``simulation``: :class:`~.simulation.LearningJourney`, one note's reviews, answer by answer,
  each planned by the plugin's own planner.
- ``caption``: :class:`~.caption.StepCaption`, what the info bar says of a review, and why.
- ``preview``: :class:`~.preview.JourneyPreview`, Preview to Back: Flip, the grades, Undo, the
  notes.
- ``view``: :class:`~.view.JourneyView`, the page itself (Qt).

``fsrs``, ``scheduler``, ``simulation`` and ``caption`` are pure; ``preview`` reaches Anki only
through ``anki_compat``, and ``view`` is only loaded inside Anki.
"""

from omnia.gui.reviewing.word_mastery.journey.caption import StepCaption
from omnia.gui.reviewing.word_mastery.journey.fsrs import (
    FsrsModel,
    Grade,
    MemoryState,
    Scheduling,
)
from omnia.gui.reviewing.word_mastery.journey.preview import JourneyPreview
from omnia.gui.reviewing.word_mastery.journey.scheduler import (
    CardScheduler,
    SimulatedCard,
)
from omnia.gui.reviewing.word_mastery.journey.simulation import (
    JourneyStep,
    LearningJourney,
    Reason,
)

__all__ = [
    "CardScheduler",
    "FsrsModel",
    "Grade",
    "JourneyPreview",
    "JourneyStep",
    "LearningJourney",
    "MemoryState",
    "Reason",
    "Scheduling",
    "SimulatedCard",
    "StepCaption",
]
