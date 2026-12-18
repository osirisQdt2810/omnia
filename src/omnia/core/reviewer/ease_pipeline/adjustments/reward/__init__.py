"""Rewards: adjustments that lift a grader's score (:class:`DifficultyReward`).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.reviewer.ease_pipeline.adjustments.reward.difficulty import (
    DifficultyReward,
)

__all__ = ["DifficultyReward"]
