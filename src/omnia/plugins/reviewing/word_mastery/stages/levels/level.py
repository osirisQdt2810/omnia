"""The answer levels and the interface each of them implements (:class:`AnswerLevel`).

Pure: no ``aqt``/``anki`` imports. A card is asked at one of two levels:

* **Level 1** — its own answer (the card template's answer field), in the form its memory
  calls for (:class:`~..forms.FormPolicy`);
* **Level 2** — once it is strong (by default S ≥ 30 days and R ≥ 90 %), one of the other answers
  its note holds (a synonym, a collocation…), in the form that answer's own ladder has reached.

Each level is one implementation, its own subpackage (``level_one/``, ``level_two/``): from a
:class:`RoundRequest` it makes the :class:`Round` of one showing, or none (Level 2 for a card
that is not strong yet; Level 1 for a card template that asks nothing itself).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.plugins.reviewing.word_mastery.stages.forms.form import AnswerForm

if TYPE_CHECKING:
    from omnia.core.language.notes.items import Item
    from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
    from omnia.plugins.reviewing.word_mastery.stages.forms import FormPolicy
    from omnia.plugins.reviewing.word_mastery.stages.memory import CardMemory
    from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
        TemplateSpec,
    )


@dataclass(frozen=True)
class RoundRequest:
    """What a level needs to make one showing's round.

    Attributes:
        card_id: The card.
        reps: Its review count before this showing.
        spec: Its card template's setup.
        memory: How well it is remembered now.
        fields: The note's fields as stored, by name.
        policy: The note type's thresholds.
        custom_data: The card's custom data (Level 2 keeps its ladders there).
    """

    card_id: int
    reps: int
    spec: TemplateSpec
    memory: CardMemory
    fields: Mapping[str, str]
    policy: FormPolicy
    custom_data: Mapping[str, Any] = field(default_factory=dict)

    @property
    def seed(self) -> str:
        """Seeds everything random about this showing: the same card, the same review."""
        return f"{self.card_id}:{self.reps}"


@dataclass(frozen=True)
class Round:
    """What one showing asks.

    Attributes:
        level: 1 or 2.
        wanted: The form the level calls for, before the card template's ticks.
        answer_field: The field the card's typing box compares with.
        answer: What is asked: Level 1's answer, or Level 2's pinned item.
        answers: Level 2: every answer of the target (typing accepts any of them).
        excluded: Never a wrong option: the note's own right answers.
        written: Level 1: wrong options written on the note (its choices field).
        group: Level 1: the note's group value (its wrong options from the same group first).
        distinct: Level 1: the note's distinct value (never a wrong option sharing it).
        badge: Level 2: the target's label, shown on the card.
        target: The target this round moves on its ladder (Level 2, or a target sent back to
            Level 1 and asked there); ``""`` for none.
        item: Level 2: the item asked (its text and clip, shown and played on the back).
        sound_field: Level 2: the target's Sound field (its uses on the back play the item's
            clip only).
        speak: Level 2: an item with no clip is spoken.
    """

    level: int
    wanted: AnswerForm
    answer_field: str
    answer: AnswerText
    answers: tuple[str, ...] = ()
    excluded: tuple[str, ...] = ()
    written: tuple[str, ...] = ()
    group: str = ""
    distinct: str = ""
    badge: str = ""
    target: str = ""
    item: Optional[Item] = None
    sound_field: str = ""
    speak: bool = False

    def accepted(self, asked: Optional[AnswerForm]) -> tuple[str, ...]:
        """The answers the typing box accepts when the round is asked as ``asked``.

        Typing at Level 2 accepts any of the target's answers; a choice or a cue pins one.
        """
        if self.level == 2 and asked is AnswerForm.TYPE and self.answers:
            return self.answers
        return (self.answer.shown,)

    def declares(self, asked: Optional[AnswerForm]) -> bool:
        """Whether the box's answers are declared, the round asked as ``asked``.

        They are when they are not the box's field as Anki reads it. A Level-2 round asks one
        of its target's items. A Level-1 answer of items asked as a choice gets its pick typed
        into the box as the option shows it (``a · b``), not as the field writes it
        (``a || b``); typed or cued, its box compares the field itself.
        """
        if self.level == 2:
            return True
        return bool(self.answer.items) and asked is AnswerForm.CHOICE


class AnswerLevel(ABC):
    """One answer level: makes the round of a showing, or says it has none."""

    #: 1 or 2.
    number: int

    @abstractmethod
    def round(self, request: RoundRequest) -> Optional[Round]:
        """The round of ``request``'s showing at this level; None: this level asks nothing."""
