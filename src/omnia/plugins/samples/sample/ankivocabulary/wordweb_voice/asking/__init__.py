"""The wordweb front's blanks, their walk and their prompts (pure).

- ``blank``: :class:`Blank`, one blank as the page reports it, and the order they are asked.
- ``walk``: :class:`BlankWalk`, one showing's blanks and outcomes, and the mean score.
- ``prompts``: :class:`PromptClips`, the clips said before each blank.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking.blank import (
    FAMILY,
    OPPOSITE,
    ORDER,
    SYNONYM,
    Blank,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking.prompts import (
    PromptClips,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking.walk import (
    BlankWalk,
)

__all__ = [
    "FAMILY",
    "OPPOSITE",
    "ORDER",
    "SYNONYM",
    "Blank",
    "BlankWalk",
    "PromptClips",
]
