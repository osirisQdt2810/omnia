"""Level 2: one of the note's other answers, at the form its own ladder has reached (:class:`LevelTwo`).

Pure: no ``aqt``/``anki`` imports. A card is at Level 2 when its template has targets and the
card is strong: not new, not (re)learning nor failed today, and its stability and recall at or
above the template's entry. Each showing then:

1. reads every target's items in the note (:class:`~omnia.core.language.notes.items.ItemReader`), leaving out an
   item that is the card's own answer; a target with none is skipped, and with none left the
   card stays at Level 1;
2. picks one of the targets left, each with the same chance, and one of its items to pin
   (both seeded by the card and its review count: the same review, the same pick);
3. asks it at the form the target's ladder has reached (:mod:`.ladder`): a choice whose wrong
   options are other notes' items (never this note's), a cue on the pinned item, or typing that
   accepts any of the target's items. A target sent back to Level 1 asks the card's own answer
   (:class:`~..level_one.LevelOne`), and a right answer there moves it up again.
"""

from __future__ import annotations

import hashlib
from dataclasses import replace
from typing import Optional

from omnia.core.language.notes.items import Item, ItemReader
from omnia.core.language.notes.text import normalize, strip_markup
from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.stages.levels.level import (
    AnswerLevel,
    Round,
    RoundRequest,
)
from omnia.plugins.reviewing.word_mastery.stages.levels.level_one import LevelOne
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two.ladder import (
    Rung,
    TargetState,
)
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two.spec import (
    AnswerTarget,
    LevelTwoSpec,
)
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two.streaks import (
    LadderRecord,
)


class LevelTwo(AnswerLevel):
    """Asks one of the note's labelled answers (see the module docstring).

    Args:
        reader: Reads a target's items in a note.
        level_one: Asks a target sent back to Level 1.
    """

    number = 2

    def __init__(
        self, reader: Optional[ItemReader] = None, level_one: Optional[LevelOne] = None
    ) -> None:
        self._reader = reader or ItemReader()
        self._level_one = level_one or LevelOne()

    def round(self, request: RoundRequest) -> Optional[Round]:
        """The Level-2 round of ``request``'s showing; None: the card stays at Level 1."""
        spec = request.spec.level_two
        if not spec.active or not self.is_strong(spec, request):
            return None
        targets = self.filled(spec, request)
        if not targets:
            return None
        target, items = targets[_pick(request.seed, "target", len(targets))]
        state = LadderRecord.read(request.custom_data).get(target.id, TargetState())
        if state.rung is Rung.LEVEL_ONE:
            base = self._level_one.round(request)
            return replace(base, target=target.id) if base else None
        item = items[_pick(request.seed, "item", len(items))]
        answers = tuple(i.answer for i in items)
        own = self._own_answer(request)
        return Round(
            level=2,
            wanted=state.rung.form,
            answer_field=request.spec.answer_field or target.field,
            answer=AnswerText(item.answer),
            answers=answers,
            excluded=(*answers, *([own] if own else [])),
            badge=target.label,
            target=target.id,
            item=item,
            sound_field=target.sound_field,
            speak=target.no_clip.speaks,
        )

    @staticmethod
    def is_strong(spec: LevelTwoSpec, request: RoundRequest) -> bool:
        """The card's memory has reached the template's Level-2 entry."""
        memory = request.memory
        if memory.is_new or memory.unsettled:
            return False
        recall = memory.recall
        return (
            recall.stability_days >= spec.entry_stability_days
            and recall.retrievability >= spec.entry_retrievability
        )

    def filled(
        self, spec: LevelTwoSpec, request: RoundRequest
    ) -> list[tuple[AnswerTarget, tuple[Item, ...]]]:
        """Each target with the items it holds in this note, the card's own answer left out."""
        own = normalize(self._own_answer(request))
        found = []
        for target in spec.targets:
            items = tuple(
                item
                for item in self._reader.of_note(
                    request.fields,
                    target.field,
                    target.items,
                    target.answer_part,
                    target.sound_field,
                )
                if normalize(item.answer) != own
            )
            if items:
                found.append((target, items))
        return found

    @staticmethod
    def _own_answer(request: RoundRequest) -> str:
        """The card's Level-1 answer as plain text (``""`` for a template asking nothing)."""
        name = request.spec.answer_field
        return strip_markup(request.fields.get(name, "") or "") if name else ""


def _pick(seed: str, salt: str, count: int) -> int:
    """An index below ``count`` that depends only on ``seed`` and ``salt``."""
    digest = hashlib.sha1(f"{seed}\x1f{salt}".encode()).hexdigest()[:12]
    return int(digest, 16) % count
