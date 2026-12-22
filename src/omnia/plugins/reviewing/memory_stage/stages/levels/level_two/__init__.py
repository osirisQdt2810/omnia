"""Level 2: one of the note's other answers, each on a ladder of its own.

``spec`` reads a card template's Level 2 (:class:`LevelTwoSpec`, :class:`AnswerTarget`);
``ladder`` moves a target up and down (:class:`Ladder`, :class:`Rung`); ``streaks`` keeps the
ladders in the card's custom data (:class:`LadderRecord`); ``answers`` makes the round
(:class:`LevelTwo`). What a Level-2 answer is graded is the graders' (the plugin declares the
round's reward on the ease pipeline, ADR-112).

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from omnia.plugins.reviewing.memory_stage.stages.levels.level_two.answers import (
    LevelTwo,
)
from omnia.plugins.reviewing.memory_stage.stages.levels.level_two.ladder import (
    Ladder,
    Rung,
    TargetState,
    is_right,
)
from omnia.plugins.reviewing.memory_stage.stages.levels.level_two.spec import (
    LEVEL_TWO_KEY,
    MAX_STREAK,
    MAX_TARGETS,
    AnswerTarget,
    LevelTwoSpec,
)
from omnia.plugins.reviewing.memory_stage.stages.levels.level_two.streaks import (
    LADDER_KEY,
    LadderRecord,
)

__all__ = [
    "LADDER_KEY",
    "LEVEL_TWO_KEY",
    "MAX_STREAK",
    "MAX_TARGETS",
    "AnswerTarget",
    "Ladder",
    "LadderRecord",
    "LevelTwo",
    "LevelTwoSpec",
    "Rung",
    "TargetState",
    "is_right",
]
