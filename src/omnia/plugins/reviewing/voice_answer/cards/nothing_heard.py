"""What a hands-free card does when nothing is heard (pure).

"Nothing heard" is the listener's verdict, not a wrong answer: no speech before the start
timeout, or a take the recogniser found no words in. A card's setup ("When nothing is heard",
under Advanced in Fields per note type) picks one of:

* **Show the answer anyway** (the default, the behaviour before the setting): an empty answer,
  delivered like any other, so the card flips;
* **Stay on the question**: no flip and no listen again; the learner presses to answer.

A take recorded by presses (Manual mode, or a hands-free take that fell back to press-to-stop)
that heard nothing has always stayed on its question, whatever the setting.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text

SHOW = "show"
STAY = "stay"
CHOICES = (SHOW, STAY)
LABELS = {
    SHOW: Text("Show the answer anyway", "Vẫn hiện đáp án"),
    STAY: Text("Stay on the question", "Ở lại câu hỏi"),
}


@dataclass(frozen=True)
class NothingHeard:
    """One card's answer to "nothing was heard".

    Attributes:
        choice: One of :data:`CHOICES`.
    """

    choice: str = SHOW

    @classmethod
    def of(cls, setup: Mapping[str, Any]) -> NothingHeard:
        """A card setup's choice; anything this build does not know reads as the default."""
        choice = setup.get("on_silence")
        return cls(choice if choice in CHOICES else SHOW)

    @property
    def flips(self) -> bool:
        """Whether an empty answer is delivered (and the card turned over)."""
        return self.choice == SHOW
