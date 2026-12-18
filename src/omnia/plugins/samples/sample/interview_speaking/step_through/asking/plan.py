"""How every part of one showing is asked: :class:`AskPlan` and each part's :class:`AskedPart`.

Each part gets its form (:mod:`.forms`), then what that form shows: a choice its options
(:mod:`.choices`; with too few other parts to choose from, the part is asked as a cue instead),
a cue its hint (:mod:`.cue`); typing and saying show nothing more.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
    AnswerParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking.choices import (
    Choice,
    PartChoices,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking.cue import (
    PartCue,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking.forms import (
    CHOICE,
    CUE,
)


@dataclass(frozen=True)
class AskedPart:
    """How one part is asked.

    Attributes:
        form: ``choice``, ``cue``, ``type`` or ``say``.
        choice: A choice's options (None for any other form).
        cue: A cue's hint (``""`` for any other form).
    """

    form: str
    choice: Optional[Choice] = None
    cue: str = ""


class AskPlan:
    """Asks each part of an answer in its form.

    Args:
        choices: Draws a choice's options from the other notes' parts.
    """

    def __init__(self, choices: PartChoices) -> None:
        self._choices = choices

    def ask(
        self,
        parts: AnswerParts,
        forms: Sequence[str],
        *,
        note_id: int,
        group: str,
        seed: str,
    ) -> tuple[AskedPart, ...]:
        """Each part of ``parts`` asked in its form of ``forms``."""
        texts = [part.text for part in parts.parts]
        asked = []
        for part, form in zip(parts.parts, forms, strict=True):
            if form == CHOICE:
                choice = self._choices.choice(
                    note_id=note_id,
                    group=group,
                    index=part.index,
                    parts=texts,
                    seed=seed,
                )
                if choice is not None:
                    asked.append(AskedPart(CHOICE, choice=choice))
                    continue
                form = CUE
            if form == CUE:
                asked.append(AskedPart(CUE, cue=PartCue.of(part.text)))
                continue
            asked.append(AskedPart(form))
        return tuple(asked)
