"""A plan written to the collection as ONE undo step, and every lock let go: :class:`PathWriter`.

Each card in the plan is loaded once and its custom data edited on that object. Two rules keep a
lock honest:

* a card whose custom data has no room for our mark is left exactly as it is: suspended without
  the mark it would look like the learner's own suspension, and nothing would ever release it;
* the other components' holds are read again on the freshly loaded card, right before the
  write: another component's sweep may have run between our read and now, and a card it holds
  keeps its suspension (only our mark changes).

The write joins the undo step of the answer that caused it while that step is still on top
(:func:`~omnia.core.system.anki_compat.apply_card_changes`), so one Ctrl+Z takes back the answer
and what it opened; otherwise it is a step of its own, "Omnia: Study Path". An empty plan writes
nothing and opens no step.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.components.services import CardHolds, HoldMark
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    LOCKED,
    MARK_KEY,
    OWNER,
    RELEASED,
    PathPlan,
)

logger = get_logger("study_path")

#: The undo step a sweep's writes are merged into when they join no answer.
UNDO_LABEL = "Omnia: Study Path"
#: Study Path's card hold: what every other locking component honours (ADR-107).
HOLD = HoldMark(OWNER, MARK_KEY, LOCKED)


class PathWriter:
    """Writes plans, and lets every lock go when the learner switches Study Path off."""

    def apply(self, col: Any, plan: PathPlan, *, join_step: Optional[int]) -> Any:
        """Write ``plan`` as one undo step; return the ``OpChanges``.

        ``plan`` is trimmed in place to what was written (a card refused for room, or held
        by another component since it was read), so what the caller reports is true.
        """
        edits: dict[int, Optional[str]] = {}
        for cid in plan.lock:
            edits[cid] = LOCKED
        for cid in plan.release:
            edits[cid] = RELEASED
        for cid in plan.clear:
            edits[cid] = None
        updated, refused, held = self._edit(col, edits)
        for ids in (plan.lock, plan.release, plan.clear, plan.unsuspend, plan.front):
            ids[:] = [cid for cid in ids if cid not in refused]
        plan.unsuspend[:] = [cid for cid in plan.unsuspend if cid not in held]
        if refused:
            logger.warning(
                "study_path: %d card(s) have no custom-data room for its mark; left as "
                "they are",
                len(refused),
            )
        return anki_compat.apply_card_changes(
            col,
            undo_label=UNDO_LABEL,
            updated=updated,
            suspend=plan.lock,
            unsuspend=plan.unsuspend,
            to_front=plan.front,
            join_step=join_step,
        )

    def clear_all(self, col: Any) -> Any:
        """Remove every mark of ours, unsuspending what only we held (switched off)."""
        plan = PathPlan()
        holds = CardHolds.now()
        for cid in anki_compat.find_card_ids(f"has-cd:{MARK_KEY}", col):
            card = anki_compat.get_card(cid, col)
            data = anki_compat.card_custom_data(card)
            plan.clear.append(int(cid))
            if (
                data.get(MARK_KEY) == LOCKED
                and anki_compat.card_is_suspended(card)
                and not holds.held_by_others(data, OWNER)
            ):
                plan.unsuspend.append(int(cid))
        return self.apply(col, plan, join_step=None)

    @staticmethod
    def _edit(
        col: Any, edits: dict[int, Optional[str]]
    ) -> tuple[list[Any], set[int], set[int]]:
        """Load each card once and set our mark; ``(cards to save, refused, held)``."""
        holds = CardHolds.now()
        updated: list[Any] = []
        refused: set[int] = set()
        held: set[int] = set()
        for cid, mark in edits.items():
            card = anki_compat.get_card(cid, col)
            data = anki_compat.card_custom_data(card)
            if holds.held_by_others(data, OWNER):
                held.add(cid)
            if mark is None:
                data.pop(MARK_KEY, None)
            else:
                data[MARK_KEY] = mark
            if anki_compat.set_card_custom_data(card, data):
                updated.append(card)
            else:
                refused.add(cid)
        return updated, refused, held
