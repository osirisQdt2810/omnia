"""The answer levels: Level 1 asks the card's own answer, Level 2 the note's other answers.

``level`` is the interface (:class:`AnswerLevel`) with what it takes and gives back
(:class:`RoundRequest`, :class:`Round`); each level is its own subpackage: ``level_one``,
``level_two``.

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from omnia.plugins.reviewing.memory_stage.stages.levels.level import (
    AnswerLevel,
    Round,
    RoundRequest,
)
from omnia.plugins.reviewing.memory_stage.stages.levels.level_one import LevelOne
from omnia.plugins.reviewing.memory_stage.stages.levels.level_two import LevelTwo

__all__ = ["AnswerLevel", "LevelOne", "LevelTwo", "Round", "RoundRequest"]
