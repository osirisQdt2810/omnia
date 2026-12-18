"""What the conversation panel shows: the steps, their progress, a mock's view, a practice run.

Pure: no ``aqt``/``anki`` import anywhere in this package.

Modules:

- ``steps``: :class:`Conversation`, its :class:`Step` and :class:`Answer`: a conversation as
  the panel lists it.
- ``progress``: :class:`NoteProgress`: where the learner is with a note (status dot, R, a Study
  Path lock and why, its topics), merged per step.
- ``panel``: :class:`PanelView` and :class:`PanelOptions`: what is shown for the card on screen
  and what waits behind "Show the rest".
- ``mock``: :class:`MockView`: a mock interview's scenario, rubric and pushbacks.
- ``practice``: :class:`PracticeTurn`: one step of "Practise the whole conversation", its
  missed key phrases and whether it started slowly.
"""

from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript.mock import (
    MockView,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript.panel import (
    PanelOptions,
    PanelView,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript.practice import (
    SLOW_START_MS,
    PracticeTurn,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript.progress import (
    LEARNING,
    NEW,
    SECURE,
    NoteProgress,
    Topic,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript.steps import (
    Answer,
    Conversation,
    Step,
)

__all__ = [
    "LEARNING",
    "NEW",
    "SECURE",
    "SLOW_START_MS",
    "Answer",
    "Conversation",
    "MockView",
    "NoteProgress",
    "PanelOptions",
    "PanelView",
    "PracticeTurn",
    "Step",
    "Topic",
]
