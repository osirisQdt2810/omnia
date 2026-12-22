"""Memory Stages settings (the plugin's own Pydantic v1 config).

The flat settings apply everywhere (hold-back, releases to the front, the help a spoken answer at
a choice gets, the reward a Level-2 round earns).
Everything else is per note type, in the ``note_types`` MAP: its shared thresholds and one table
per card template (:mod:`.stages.template_spec`, ADR-091), edited by the plugin's own page and
read through :class:`NoteTypeMap`. An entry's ``enabled`` says whether the page lists it;
``running = false`` (:data:`RUNNING_KEY`) switches a listed one off, as ADR-126's scope switch
does a shared override's: its setup is kept, and Memory Stages neither asks nor unlocks on its
cards.

ADR-010: every field is defaulted and unknown keys are kept (``PersistedModel``): the flat keys
of the stages and formats before ADR-091 stay stored and are ignored. The map's values are typed
``Any`` rather than a nested model for the same reason ``note_maintenance``'s are: an entry that
is not a table (a newer Omnia reshaping it, a hand edit) would otherwise fail validation for the
WHOLE section, and the plugin would silently never enable. A malformed entry is skipped where it
is read and written back untouched.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from pydantic import Field, root_validator

from omnia.core.components.config.base import PersistedModel
from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
from omnia.plugins.reviewing.memory_stage.stages.template_spec import (
    TEMPLATES,
    NoteTypeSetup,
)

#: The learner's own Python rules on this computer, under ``user_files`` (the plugin and its
#: settings page read the same folder).
CODE_FOLDER = "memory_stages"
#: A listed note type's on/off switch (ADR-126's semantics, in this plugin's own map): only a
#: stored ``false`` counts, and switching it back on drops the key. Not ``enabled``, which
#: already says whether the page lists the note type (removing one keeps its setup).
RUNNING_KEY = "running"


class MemoryStageSettings(PersistedModel):
    """Settings for the Memory Stages feature."""

    note_types: dict[str, Any] = Field(
        default_factory=dict,
        title="Note types",
        description=(
            "``{note type: {enabled, running, <thresholds>, cue_penalties, "
            "daily_unlock_cap, "
            "templates: {card template: {answer_field, choices_field, cue_style, "
            "group_field, distinct_field, front_swaps, back_swaps, "
            "swap_share, swap_mask, unlocks_after}}}}`` (see ``stages/template_spec.py``). "
            "Empty: Memory Stages asks nothing and locks nothing."
        ),
    )
    release_to_front: bool = Field(
        True,
        title="Unlocked cards go first",
        description=(
            "Move an unlocked card to the front of the new-card queue, so it comes up in your "
            "next session alongside the note's other cards. Off: it keeps its place."
        ),
    )
    hold_below: float = Field(
        0.80,
        ge=0.0,
        le=1.0,
        title="Hold back below",
        description=(
            "An unlocked card whose prerequisite card's chance of recall is lower than this "
            "(say, after a break), or which you just failed, is buried for the day."
        ),
    )
    choice_spoken_penalty: float = Field(
        0.0,
        ge=0.0,
        le=1.0,
        format="percent",
        title="Spoken answer at a choice: penalty",
        description=(
            "The help deduction of an answer SAID at a choice rather than clicked: Voice "
            "Answer's score × (1 − this). 0: none, so a perfect answer can reach Easy. A "
            "click is never charged it."
        ),
    )
    level_two_reward: float = Field(
        0.50,
        ge=0.0,
        le=1.0,
        format="percent",
        title="Level 2 reward",
        description=(
            "What an answer at a Level-2 round earns, as it is a harder question: the "
            "measured score s becomes R + (1 − R) × s (after any penalty). The lowest score "
            "is R, so with 50% a miss is Hard with the default bands; a perfect answer stays "
            "100%. 0: no reward."
        ),
    )
    help_language: str = Field(
        "en",
        title="Settings language",
        description=(
            "Legacy: read once as Omnia's initial language; no longer written. The window "
            "follows Omnia's interface language ([ui] language)."
        ),
    )
    unlock_counter: dict[str, Any] = Field(
        default_factory=dict,
        title="Unlocked today",
        description=(
            "Internal: ``{note type: {day, count}}`` — notes unlocked on that collection day."
        ),
    )
    front_catch_up: dict[str, Any] = Field(
        default_factory=dict,
        title="Unlocked cards moved forward",
        description=(
            "Internal: ``{done: true}`` once the cards unlocked before releases went to the "
            "front were moved there (once per collection)."
        ),
    )

    # pydantic v1's root_validator is untyped, so mypy calls the decorated method untyped.
    @root_validator(pre=True)  # type: ignore[misc]
    @classmethod
    def _drop_retired_keys(cls, values: dict[str, Any]) -> dict[str, Any]:
        """Forget ``slow_answer_ms``: Memory Stages grades no quiz since ADR-094.

        Translated, never refused (ADR-024): a synced section from an older build still loads,
        and the key is not written again.
        """
        if "slow_answer_ms" not in values:
            return values
        return {key: v for key, v in values.items() if key != "slow_answer_ms"}

    def note_type_map(self) -> NoteTypeMap:
        """The per-note-type setups, read leniently."""
        return NoteTypeMap(self.note_types)


class NoteTypeMap:
    """The stored ``note_types`` map: read it leniently, write an edit without losing anything.

    Unticking a note type writes ``enabled: false`` instead of deleting the entry, so its setup
    survives; switching a listed one off writes ``running: false`` (:data:`RUNNING_KEY`). An
    edit merges onto the stored entry — top level, then per template, then per key — so a key,
    a template or a note type a newer Omnia added is written back as it was (CONVENTIONS: a
    map-shaped page never rebuilds the map from what this build knows).
    """

    def __init__(self, stored: Any) -> None:
        self._stored: dict[str, Any] = dict(stored) if isinstance(stored, dict) else {}

    def raw(self) -> dict[str, Any]:
        """The stored map as it stands (a shallow copy), malformed entries included."""
        return dict(self._stored)

    def names(self) -> list[str]:
        """Every stored note type name, including disabled and malformed entries."""
        return list(self._stored)

    def entry(self, name: str) -> dict[str, Any]:
        """``name``'s stored entry (empty when absent or not a table)."""
        entry = self._stored.get(name)
        return dict(entry) if isinstance(entry, dict) else {}

    def is_enabled(self, name: str) -> bool:
        """The entry exists, is a table, and is listed (not removed from the page's list)."""
        entry = self._stored.get(name)
        return isinstance(entry, dict) and entry.get("enabled", True) is not False

    def is_running(self, name: str) -> bool:
        """Memory Stages runs on ``name``: it is listed and not switched off."""
        return (
            self.is_enabled(name)
            and self._stored[name].get(RUNNING_KEY, True) is not False
        )

    def setup(
        self, name: str, templates: Sequence[str], typed: Sequence[str]
    ) -> NoteTypeSetup:
        """``name``'s setup as stored, enabled or not (old-shape entries translated)."""
        return NoteTypeSetup.of(name, self._stored.get(name), templates, typed)

    def setups(
        self,
        templates_of: Callable[[str], Sequence[str]],
        typed_of: Callable[[str], Sequence[str]],
    ) -> dict[str, NoteTypeSetup]:
        """Every running note type's setup: listed, and not switched off.

        Args:
            templates_of: A note type's card templates, in order.
            typed_of: Its card templates that ask to type the answer.
        """
        return {
            name: self.setup(name, templates_of(name), typed_of(name))
            for name in self._stored
            if self.is_running(name)
        }

    def summary(self, name: str) -> str:
        """``name``'s entry in English, for the Assistant (ADR-058): set up or not, and how."""
        if not self.is_enabled(name):
            return (
                "not set up for this note type: Memory Stages asks nothing on its cards and "
                "locks none of them"
            )
        if not self.is_running(name):
            return (
                "switched off for this note type: its setup is kept, but Memory Stages asks "
                "nothing on its cards and locks none of them"
            )
        entry = self.entry(name)
        tables = entry.get(TEMPLATES)
        names = sorted(tables) if isinstance(tables, dict) else []
        setup = NoteTypeSetup.of(name, entry, names, ())
        asking = [t for t, s in setup.templates.items() if s.asks]
        chain = UnlockChain.of(setup.templates)

        def listed(items: Sequence[str]) -> str:
            return ", ".join(json.dumps(i, ensure_ascii=False) for i in items) or "none"

        links = [
            f"{json.dumps(d)} after {json.dumps(p)}" for d, p in chain.after.items()
        ]
        return (
            "set up for this note type: card templates asking for an answer "
            f"{listed(asking)}; unlock chain {', '.join(links) or 'none'}"
        )

    def with_enabled(self, name: str, enabled: bool) -> dict[str, Any]:
        """The whole map with only ``name``'s ``enabled`` flag set (the entry otherwise as is).

        An entry that is not a table cannot carry the flag; it is replaced by one holding only
        the flag, since the user just asked for this note type to be (un)managed.
        """
        merged = self.entry(name)
        merged["enabled"] = enabled
        return {**self._stored, name: merged}

    def with_running(self, name: str, running: bool) -> dict[str, Any]:
        """The whole map with ``name`` switched on or off (the entry otherwise as is).

        Off stores ``running: false``; on drops the key, so an entry that was never switched
        off stays exactly as stored. An entry that is not a table is left alone: the page lists
        only entries it can read.
        """
        if not isinstance(self._stored.get(name), dict):
            return dict(self._stored)
        merged = self.entry(name)
        if running:
            merged.pop(RUNNING_KEY, None)
        else:
            merged[RUNNING_KEY] = False
        return {**self._stored, name: merged}

    def with_note_type(
        self,
        name: str,
        values: Mapping[str, Any],
        templates: Mapping[str, Mapping[str, Any]],
    ) -> dict[str, Any]:
        """The whole map with ``values`` and ``templates`` merged onto ``name``'s entry.

        Only the keys given are written: a top-level key in ``values``, and per template only
        the keys in its mapping. Every other key, template and note type stays as stored; a
        template table that is not a table is replaced only when this edit names it.
        """
        merged = self.entry(name)
        merged.update(values)
        if templates:
            stored = merged.get(TEMPLATES)
            tables = dict(stored) if isinstance(stored, dict) else {}
            for template, keys in templates.items():
                table = tables.get(template)
                tables[template] = {
                    **(table if isinstance(table, dict) else {}),
                    **keys,
                }
            merged[TEMPLATES] = tables
        return {**self._stored, name: merged}
