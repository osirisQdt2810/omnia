"""The learner's order of the graders and rules: :class:`GraderOrder` (ADR-094, ADR-104).

The pipeline folds a card's grade in priority order, top to bottom: a grader that measured
replaces the grade so far (the last measuring one wins), and a rule (Overdue Guard) folds over
the running grade at its own place. Grading Status lets the learner
reorder them, and stores the order as ``{plugin id: priority}`` (its ``grader_order`` key, and a
note type's own under its override entry); the pipeline reads only that map
(``EasePipeline.set_order_overrides``).

Only what is registered now is listed: a feature switched off has no row, and a stored entry of
one is kept by the page that writes (it merges onto what is stored).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from omnia.core.language.i18n import Text
from omnia.core.reviewer.ease_pipeline import GraderSlot

#: Where the first entry of a new order starts, and how far apart the entries are: today's
#: scale (Answer Grading 100, Voice Answer 105), so a stored order reads like the defaults.
FIRST_PRIORITY = 100
STEP = 5
#: A rule left after every grader keeps its place on the default scale (Overdue Guard 200).
RULE_PRIORITY = 200

_RULE_FIRST = Text(
    "{rule} runs before {graders}: on an overdue card the measured grade replaces the capped "
    "one, so the card loses its protection.",
    "{rule} chạy trước {graders}: trên thẻ quá hạn, điểm đo được sẽ thay điểm đã bị hạ, nên "
    "thẻ mất sự bảo vệ của nó.",
)


@dataclass(frozen=True)
class OrderRow:
    """One feature on the order page.

    Attributes:
        plugin_id: The feature.
        name: Its display name.
        rule: A rule of thumb (folds over the grade); False: a grader.
        measures: What a grader measures, as stored source values (``"typed"``), sorted.
        priority: Where it runs now.
        default_priority: Where it registered itself to run.
    """

    plugin_id: str
    name: str
    rule: bool
    measures: tuple[str, ...]
    priority: int
    default_priority: int


class GraderOrder:
    """The order page's rows, and what a new order stores.

    Args:
        slots: The pipeline's order now (``EasePipeline.grader_order``); features that only
            describe themselves (Auto Flip) are not part of it.
        names: Plugin id -> display name.
    """

    def __init__(self, slots: Sequence[GraderSlot], names: Mapping[str, str]) -> None:
        self._slots = [slot for slot in slots if slot.transforms]
        self._by_id = {slot.plugin_id: slot for slot in self._slots}
        self._names = names

    def with_overrides(self, overrides: Mapping[str, int]) -> GraderOrder:
        """This order with ``overrides`` over each feature's place (a note type's own order).

        ``overrides`` is a stored ``{plugin id: priority}``; an entry that is not a whole
        number is ignored, as the pipeline ignores it.
        """
        slots = [
            (
                dataclasses.replace(slot, priority=value)
                if isinstance(value := overrides.get(slot.plugin_id), int)
                and not isinstance(value, bool)
                else slot
            )
            for slot in self._slots
        ]
        slots.sort(key=lambda slot: (slot.priority, slot.plugin_id))
        return GraderOrder(slots, self._names)

    def ids(self) -> list[str]:
        """The features in the order the grade is decided now."""
        return [slot.plugin_id for slot in self._slots]

    def rows(self) -> list[OrderRow]:
        """Every grader and rule, in the order the grade is decided now."""
        return [
            OrderRow(
                slot.plugin_id,
                self._names.get(slot.plugin_id, slot.plugin_id),
                slot.rule,
                tuple(sorted(source.value for source in slot.measures)),
                slot.priority,
                slot.default_priority,
            )
            for slot in self._slots
        ]

    def moved(self, ids_in_order: Sequence[str]) -> dict[str, int]:
        """The priorities that put the features in ``ids_in_order``, one apart each.

        Graders get 100, 105, 110…; a rule after every grader keeps 200 or more, so moving the
        graders among themselves leaves the rule where the defaults have it. An id with no row
        is skipped.
        """
        known = [pid for pid in dict.fromkeys(ids_in_order) if pid in self._by_id]
        values: dict[str, int] = {}
        value = FIRST_PRIORITY
        for index, plugin_id in enumerate(known):
            if all(self._by_id[pid].rule for pid in known[index:]):
                value = max(value, RULE_PRIORITY)
            values[plugin_id] = value
            value += STEP
        return values

    def warnings(self, ids_in_order: Sequence[str]) -> list[Text]:
        """One warning per rule placed before a grader: it then protects nothing."""
        known = [pid for pid in dict.fromkeys(ids_in_order) if pid in self._by_id]
        found = []
        for index, plugin_id in enumerate(known):
            if not self._by_id[plugin_id].rule:
                continue
            later = [pid for pid in known[index + 1 :] if not self._by_id[pid].rule]
            if later:
                found.append(
                    _RULE_FIRST.format(
                        rule=self._name(plugin_id),
                        graders=", ".join(self._name(pid) for pid in later),
                    )
                )
        return found

    @staticmethod
    def reset() -> dict[str, int]:
        """The stored order that gives every feature its own place back: none."""
        return {}

    def _name(self, plugin_id: str) -> str:
        return self._names.get(plugin_id, plugin_id)
