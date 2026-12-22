"""Old shapes of a Memory Stages setup, read as today's (one way only, ADR-010, ADR-024).

Pure: no ``aqt``/``anki`` imports.

:class:`LegacyEntry`: a note-type entry stored before ADR-091 (roles and one overlay per note
type). :class:`LegacySwaps`: a template table's swap keys before ADR-093 (one front swap, three
back audio slots).

The old entry gave each card template a role (Core, Truth, Relation) and set one answer overlay
for the whole note type. It is translated on read, one way only (ADR-010, ADR-024): nothing is
written back until the learner saves the note type in the settings page, and the old keys stay
stored beside the new ones.

* The overlay's keys go to every card template the overlay was drawn on: its own
  ``overlay_templates`` switch, else the default (the Core and Truth templates).
* ``cue_field`` and ``formats`` are dropped: a cue now hints the answer itself, and the form
  follows each card's memory alone.
* Each Relation template opens after the first Truth template (else the first Core one).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

ROLE_KEYS = ("core_templates", "relation_templates", "truth_templates")
#: The old overlay's keys that carry over to each template it was drawn on.
CARRIED_KEYS = (
    "answer_field",
    "answer_mode",
    "choices_field",
    "cue_phrases_field",
    "group_field",
    "distinct_field",
)
#: Every key of the old shape (an entry holding any of them, and no ``templates``, is old).
OLD_KEYS = frozenset(
    {*ROLE_KEYS, *CARRIED_KEYS, "formats", "cue_field", "overlay", "overlay_templates"}
)


def _names(value: Any) -> Optional[list[str]]:
    """The names in a stored list; None when it is not a list ("not configured")."""
    if not isinstance(value, list):
        return None
    return [item for item in value if isinstance(item, str) and item]


class LegacyEntry:
    """Translates an entry of the old shape (see the module docstring)."""

    @staticmethod
    def is_legacy(entry: Mapping[str, Any]) -> bool:
        """``entry`` has no ``templates`` table and holds a key of the old shape."""
        return "templates" not in entry and any(key in entry for key in OLD_KEYS)

    @staticmethod
    def translate(
        entry: Mapping[str, Any], templates: Sequence[str], typed: Sequence[str]
    ) -> dict[str, Any]:
        """``entry`` in today's shape; keys of neither shape are kept as they are.

        Args:
            entry: The old entry.
            templates: The note type's card templates, in order.
            typed: Those that ask to type the answer: the Truth templates of an entry that
                named none.
        """
        relation = _names(entry.get("relation_templates")) or []
        stored_core = _names(entry.get("core_templates"))
        stored_truth = _names(entry.get("truth_templates"))
        truth = [
            t
            for t in (typed if stored_truth is None else stored_truth)
            if t not in relation
        ]
        core = [
            t
            for t in (templates if stored_core is None else stored_core)
            if t not in relation
        ]
        out: dict[str, Any] = {k: v for k, v in entry.items() if k not in OLD_KEYS}
        tables: dict[str, dict[str, Any]] = {}
        answer = entry.get("answer_field")
        if (
            isinstance(answer, str)
            and answer.strip()
            and entry.get("overlay") is not False
        ):
            switches = entry.get("overlay_templates")
            explicit = switches if isinstance(switches, Mapping) else {}
            carried = {
                key: entry[key]
                for key in CARRIED_KEYS
                if isinstance(entry.get(key), str) and entry[key].strip()
            }
            for template in templates:
                switch = explicit.get(template)
                drawn = (
                    switch
                    if isinstance(switch, bool)
                    else template in core or template in truth
                )
                if drawn and template not in relation:
                    tables[template] = dict(carried)
        anchor = next(
            (t for t in templates if t in truth),
            next((t for t in templates if t in core), ""),
        )
        if anchor:
            for template in relation:
                tables.setdefault(template, {})["unlocks_after"] = anchor
        out["templates"] = tables
        return out


class LegacySwaps:
    """A template table's swap keys before ADR-093, read as today's swap lists.

    ``swap_from``/``swap_to`` become one front pair. ``back_audio = [weak, middle, strong]``
    becomes the back pairs weak -> strong and weak -> middle (each when set): the middle tier is
    gone, and at the type level one of them is picked. The old keys stay stored; they are only
    read while the table has no list of its own.
    """

    @staticmethod
    def front(table: Mapping[str, Any]) -> list[dict[str, Any]]:
        """The front pairs the old keys stand for (none when a side is missing)."""
        return [{"from": table.get("swap_from"), "to": table.get("swap_to")}]

    @staticmethod
    def back(table: Mapping[str, Any]) -> list[dict[str, Any]]:
        """The back pairs the old three slots stand for."""
        slots = table.get("back_audio")
        if not isinstance(slots, list) or not slots:
            return []
        names = [*slots[:3], "", ""]
        weak, middle, strong = names[0], names[1], names[2]
        return [{"from": weak, "to": strong}, {"from": weak, "to": middle}]
