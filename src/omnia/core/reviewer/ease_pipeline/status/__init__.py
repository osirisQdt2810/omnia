"""What the graders say about the card on screen, and where each sits in the pipeline.

Modules:

- ``description``: :class:`GraderStatus`, one feature's words about the card, and its
  describer.
- ``slot``: :class:`GraderSlot`, one feature's place in the order.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.reviewer.ease_pipeline.status.description import (
    GraderDescriber,
    GraderStatus,
)
from omnia.core.reviewer.ease_pipeline.status.slot import GraderSlot

__all__ = ["GraderDescriber", "GraderSlot", "GraderStatus"]
