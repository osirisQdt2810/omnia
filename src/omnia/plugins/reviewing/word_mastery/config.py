"""Word-mastery settings (the plugin's own Pydantic v1 config).

The thresholds are flat numbers the settings form renders from this model. The per-note-type
roles are a MAP (``{note type: {enabled, core_templates, relation_templates,
truth_templates, formats, answer_field, cue_field, choices_field, cue_phrases_field,
group_field, distinct_field, answer_mode, overlay, overlay_templates}}``) the flat form cannot
express, so they are edited by the plugin's own
dialog and read through :class:`NoteTypeMap`.

ADR-010: every field is defaulted and unknown keys are kept (``PersistedModel``). The map's
values are typed ``Any`` rather than a nested model for the same reason ``note_maintenance``'s
are: an entry that is not a table (a newer Omnia reshaping it, a hand edit) would otherwise fail
validation for the WHOLE section, and the plugin would silently never enable. A malformed entry
is skipped where it is read and written back untouched.
"""

from __future__ import annotations

import enum
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.plugins.reviewing.word_mastery.domain.formats import SupportedFormats
from omnia.plugins.reviewing.word_mastery.domain.grading import DEFAULT_SLOW_MS
from omnia.plugins.reviewing.word_mastery.domain.overlay.spec import (
    OVERLAY_DEFAULT_ROLES,
    OVERLAY_TEMPLATES,
    OverlaySpec,
)
from omnia.plugins.reviewing.word_mastery.domain.roles import NoteTypeRoles

_MAX_DAYS = 36500.0


class WordMasterySettings(PersistedModel):
    """Settings for the word-mastery feature."""

    note_types: dict[str, Any] = Field(
        default_factory=dict,
        title="Note types",
        description=(
            "``{note type: {enabled, core_templates, relation_templates, truth_templates, "
            "formats, answer_field, cue_field, choices_field, cue_phrases_field, "
            "group_field, distinct_field, answer_mode, overlay, overlay_templates}}``; "
            "``formats`` (optional) lists the question formats the note type's templates can "
            "show — absent: all three. The ``answer_field`` / ``cue_field`` / "
            "``choices_field`` / ``cue_phrases_field`` / ``group_field`` / "
            "``distinct_field`` / ``answer_mode`` (``type`` or ``say``) / ``overlay`` / "
            "``overlay_templates`` keys (all optional) set up the answer overlay (see "
            "``overlay_settings.py``). "
            "Empty: the relation-card lifecycle is idle; templates are still told each card's "
            "stage."
        ),
    )
    usage_stability_days: float = Field(
        4.0,
        ge=0.0,
        le=_MAX_DAYS,
        title="Usage from stability (days)",
        description=(
            "A card reaches the USAGE stage (templates show the example instead of the "
            "definition) once its memory stability is at least this many days…"
        ),
    )
    usage_retrievability: float = Field(
        0.80,
        ge=0.0,
        le=1.0,
        title="Usage needs recall of",
        description=(
            "…and the chance you would recall it right now is at least this (0-1). After a "
            "break this chance falls, and the card goes back to the definition."
        ),
    )
    transfer_stability_days: float = Field(
        21.0,
        ge=0.0,
        le=_MAX_DAYS,
        title="Transfer from stability (days)",
        description="A card reaches the TRANSFER stage at this stability…",
    )
    transfer_retrievability: float = Field(
        0.85,
        ge=0.0,
        le=1.0,
        title="Transfer needs recall of",
        description="…and at least this chance of recalling it now.",
    )
    hysteresis_margin: float = Field(
        0.03,
        ge=0.0,
        le=0.5,
        title="Stage change margin",
        description=(
            "Stops a card switching its template back and forth on alternate days. To move UP "
            "a stage, the chance of recall must clear the bar by this much; to move DOWN, it "
            "must fall this much below it. 0 turns it off."
        ),
    )
    demote_below: float = Field(
        0.70,
        ge=0.0,
        le=1.0,
        title="Drop one stage below",
        description=(
            "When the chance of recalling a card falls below this, it drops one stage from "
            "the stage it earned."
        ),
    )
    reset_below: float = Field(
        0.50,
        ge=0.0,
        le=1.0,
        title="Back to meaning below",
        description="When the chance of recalling a card falls below this, it is back to MEANING.",
    )
    cued_from: float = Field(
        0.75,
        ge=0.0,
        le=1.0,
        title="Cued question from recall of",
        description=(
            'The question format templates are told ("format"). Below this chance of recall: '
            '"choice" (one-click multiple choice). From it: "cued" (a hint, or prompt-pause-'
            'answer when studying hands-free). New and learning cards are always "choice".'
        ),
    )
    produce_from: float = Field(
        0.90,
        ge=0.0,
        le=1.0,
        title="Free recall from recall of",
        description='From this chance of recall: "produce" (type it, or say it).',
    )
    unlock_stability_days: float = Field(
        21.0,
        ge=0.0,
        le=_MAX_DAYS,
        title="Unlock relations at stability (days)",
        description=(
            "A word's relation cards (synonyms, antonyms, family, phrasal) unlock once its "
            "truth card (the typed one; the weakest core card until that is reviewed) has "
            "at least this stability…"
        ),
    )
    unlock_retrievability: float = Field(
        0.85,
        ge=0.0,
        le=1.0,
        title="Unlock relations at recall of",
        description="…and at least this chance of being recalled now.",
    )
    daily_unlock_cap: int = Field(
        10,
        ge=0,
        le=10000,
        title="Words unlocked per day",
        description=(
            "At most this many words get their relation cards unlocked per day — the "
            "strongest first — so a first run on a large collection does not flood the "
            "new-card queue. 0 unlocks nothing."
        ),
    )
    release_to_front: bool = Field(
        True,
        title="Unlocked cards go first",
        description=(
            "Move a word's unlocked relation cards to the front of the new-card queue, so "
            "they come up in your next session alongside the word's other cards. Cards added "
            "to notes you already had otherwise wait behind every other new card in the deck. "
            "Off: they keep their place in the queue."
        ),
    )
    hold_below: float = Field(
        0.80,
        ge=0.0,
        le=1.0,
        title="Hold relations back below",
        description=(
            "An unlocked word whose chance of recall is lower than this (say, after a break), "
            "or whose card you just failed, has its relation cards buried for the day. They "
            "come back tomorrow; nothing is rescheduled."
        ),
    )
    slow_answer_ms: int = Field(
        DEFAULT_SLOW_MS,
        ge=0,
        le=600000,
        title="Slow answer (ms)",
        description=(
            "For a card template that reports its own quiz score: all correct grades Good, "
            "or Hard when it took longer than this. 0: speed never matters."
        ),
    )
    expose_to_templates: bool = Field(
        True,
        title="Expose to card templates",
        description=(
            "Give card templates `window.omniaMastery` on both sides: the card's stage "
            '("meaning" / "usage" / "transfer"), the question format, its chance of recall, '
            "and the word's. Off: templates see nothing and use their own fallback."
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
        description="Internal: ``{day, count}`` — words unlocked on that collection day.",
    )
    front_catch_up: dict[str, Any] = Field(
        default_factory=dict,
        title="Unlocked cards moved forward",
        description=(
            "Internal: ``{done: true}`` once the cards unlocked before releases went to the "
            "front were moved there (once per collection)."
        ),
    )

    def note_type_map(self) -> NoteTypeMap:
        """The per-note-type roles, read leniently."""
        return NoteTypeMap(self.note_types)


class NoteTypeMap:
    """The stored ``note_types`` map: read it leniently, write an edit without losing anything.

    One entry's shape is ``{"enabled": bool, "core_templates": [str], "relation_templates":
    [str], "truth_templates": [str], "formats": [str]}``; ``formats`` is optional (absent: every
    question format). Unticking a note type writes ``enabled: false`` instead
    of deleting the entry, so its template lists survive. An edit merges onto the stored entry,
    so a key a newer Omnia added to it is written back as it was (CONVENTIONS: a map-shaped
    dialog never rebuilds the map from what this build knows).
    """

    def __init__(self, stored: Any) -> None:
        self._stored: dict[str, Any] = dict(stored) if isinstance(stored, dict) else {}

    def raw(self) -> dict[str, Any]:
        """The stored map as it stands (a shallow copy), malformed entries included."""
        return dict(self._stored)

    def names(self) -> list[str]:
        """Every stored note type name, including disabled and malformed entries."""
        return list(self._stored)

    def is_enabled(self, name: str) -> bool:
        """The entry exists, is a table, and is not switched off."""
        entry = self._stored.get(name)
        return isinstance(entry, dict) and entry.get("enabled", True) is not False

    def roles(self, name: str) -> NoteTypeRoles | None:
        """``name``'s roles, or None when it is not enabled (or not a readable entry)."""
        if not self.is_enabled(name):
            return None
        return _roles_of(self._stored[name])

    def stored_roles(self, name: str) -> NoteTypeRoles:
        """``name``'s roles as stored, enabled or not (empty when absent or unreadable)."""
        entry = self._stored.get(name)
        return _roles_of(entry) if isinstance(entry, dict) else NoteTypeRoles()

    def formats(self, name: str) -> SupportedFormats:
        """The question formats ``name``'s templates can show (all when unset or unreadable)."""
        entry = self._stored.get(name)
        return SupportedFormats.of(
            entry.get("formats") if isinstance(entry, dict) else None
        )

    def overlay(self, name: str) -> OverlaySpec:
        """``name``'s answer-overlay settings (the defaults when unset or unreadable)."""
        return OverlaySpec.of(self._stored.get(name))

    def summary(self, name: str) -> str:
        """``name``'s entry in English, for the Assistant (ADR-058): set up or not, and how.

        A template list left unset reads as Memory Stages' default for it, as it does in the
        reviewer.
        """
        roles = self.roles(name)
        if roles is None:
            return (
                "not set up for this note type: its stages and relation cards do not act on "
                "it (templates are still told each card's stage)"
            )

        def listed(templates: frozenset[str] | None, default: str) -> str:
            if templates is None:
                return default
            return ", ".join(
                json.dumps(t, ensure_ascii=False) for t in sorted(templates)
            )

        return (
            "set up for this note type: core templates "
            f"{listed(roles.core_templates, 'every non-relation template')}; relation "
            f"templates {listed(roles.relation_templates, 'none') or 'none'}; truth "
            f"templates {listed(roles.truth_templates, 'the typing templates')}"
        )

    def enabled_roles(self) -> dict[str, NoteTypeRoles]:
        """Every enabled note type's roles."""
        out = {}
        for name in self._stored:
            roles = self.roles(name)
            if roles is not None:
                out[name] = roles
        return out

    def with_enabled(self, name: str, enabled: bool) -> dict[str, Any]:
        """The whole map with only ``name``'s ``enabled`` flag set (the entry otherwise as is).

        An entry that is not a table cannot carry the flag; it is replaced by one holding only
        the flag, since the user just asked for this note type to be (un)managed.
        """
        entry = self._stored.get(name)
        merged = dict(entry) if isinstance(entry, dict) else {}
        merged["enabled"] = enabled
        return {**self._stored, name: merged}

    def with_edit(
        self,
        name: str,
        *,
        enabled: bool,
        core: Sequence[str],
        relation: Sequence[str],
        truth: Sequence[str],
        formats: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        """The whole map with ``name``'s entry set — every other entry and key untouched.

        Args:
            formats: The question formats to store, or None to leave the stored list (or its
                absence) as it is. Stored values this version does not know are kept after
                them (ADR-010): a newer Omnia's format survives an edit made here.
        """
        entry = self._stored.get(name)
        merged = dict(entry) if isinstance(entry, dict) else {}
        merged.update(
            enabled=enabled,
            core_templates=list(core),
            relation_templates=list(relation),
            truth_templates=list(truth),
        )
        if formats is not None:
            stored = merged.get("formats")
            known = SupportedFormats().values()
            unknown = [
                v
                for v in (stored if isinstance(stored, list) else [])
                if v not in known
            ]
            merged["formats"] = [*formats, *unknown]
        return {**self._stored, name: merged}

    def with_overlay(self, name: str, values: Mapping[str, Any]) -> dict[str, Any]:
        """The whole map with ``values`` (overlay keys) merged onto ``name``'s entry.

        ``overlay_templates`` is merged per card type onto the stored map, so a card type this
        edit does not mention keeps its stored switch. Every other key and entry is untouched.
        """
        entry = self._stored.get(name)
        merged = dict(entry) if isinstance(entry, dict) else {}
        for key, value in values.items():
            if key == OVERLAY_TEMPLATES and isinstance(value, Mapping):
                stored = merged.get(OVERLAY_TEMPLATES)
                base = dict(stored) if isinstance(stored, dict) else {}
                merged[key] = {**base, **value}
            else:
                merged[key] = value
        return {**self._stored, name: merged}


@dataclass(frozen=True)
class OverlayEdit:
    """What the user changed of one note type's overlay in the dialog, ready to save.

    Attributes:
        values: The changed overlay keys (fields and the ``overlay`` switch).
        switches: The card types whose overlay switch the user clicked, with their state.
    """

    values: Mapping[str, Any] = field(default_factory=dict)
    switches: Mapping[str, bool] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """Nothing was changed."""
        return not self.values and not self.switches

    def merge_onto(
        self, note_types: NoteTypeMap, name: str, *, enabled: bool
    ) -> NoteTypeMap:
        """``note_types`` with this edit merged onto ``name``'s entry (only what changed).

        Args:
            enabled: Whether ``name`` is chosen in the dialog. Written only when the edit
                creates the entry: an entry without ``enabled`` reads as enabled.
        """
        if self.is_empty:
            return note_types
        values = dict(self.values)
        if self.switches:
            values[OVERLAY_TEMPLATES] = dict(self.switches)
        if name not in note_types.names():
            values["enabled"] = enabled
        return NoteTypeMap(note_types.with_overlay(name, values))


class TemplateRole(enum.Enum):
    """What one card template is for — the choice the settings dialog offers per template."""

    CORE = "Core"
    TRUTH = "Truth (typed card)"
    RELATION = "Relation"
    UNUSED = "Not used"

    @property
    def key(self) -> str:
        """The role key :data:`~.overlay_settings.OVERLAY_DEFAULT_ROLES` is written in."""
        return self.name.lower()

    @property
    def overlay_default(self) -> bool:
        """A card type with this role gets the answer overlay unless switched."""
        return self.key in OVERLAY_DEFAULT_ROLES

    @classmethod
    def assign(
        cls,
        templates: Sequence[str],
        roles: NoteTypeRoles,
        *,
        typed: Sequence[str] = (),
        configured: bool = True,
    ) -> dict[str, TemplateRole]:
        """The role of every template, for the editor to show.

        Args:
            templates: The note type's templates, in order.
            roles: Its stored roles.
            typed: Its templates that ask to type the answer — the truth templates offered for a
                note type that was never configured.
            configured: The note type has a stored entry. A new one is offered typed → Truth,
                the rest → Core, nothing as Relation (relation cards are the user's call).

        A template the stored lists name but the note type no longer has is kept at the end
        with its role: renaming a template must not silently drop it from the settings.
        """
        if not configured:
            truth = set(typed)
            return {t: cls.TRUTH if t in truth else cls.CORE for t in templates}
        stale = [name for name in sorted(roles.named()) if name not in templates]
        return {t: cls._role_of(roles, t) for t in [*templates, *stale]}

    @classmethod
    def _role_of(cls, roles: NoteTypeRoles, template: str) -> TemplateRole:
        if roles.is_relation(template):
            return cls.RELATION
        if roles.is_truth(template):
            return cls.TRUTH
        if roles.is_core(template):
            return cls.CORE
        return cls.UNUSED

    @staticmethod
    def to_lists(assigned: Mapping[str, TemplateRole]) -> dict[str, list[str]]:
        """``core`` / ``relation`` / ``truth`` lists for :meth:`NoteTypeMap.with_edit`.

        A truth template is listed as core too: it measures the word, so it is one of the cards
        the word falls back on as well.
        """
        return {
            "core": [
                t
                for t, r in assigned.items()
                if r in (TemplateRole.CORE, TemplateRole.TRUTH)
            ],
            "relation": [t for t, r in assigned.items() if r is TemplateRole.RELATION],
            "truth": [t for t, r in assigned.items() if r is TemplateRole.TRUTH],
        }


def _roles_of(entry: dict[str, Any]) -> NoteTypeRoles:
    """Read one stored entry. An ABSENT list (or one that is not a list) is "not configured"."""
    return NoteTypeRoles.of(
        core=_names(entry.get("core_templates")),
        relation=_names(entry.get("relation_templates")) or [],
        truth=_names(entry.get("truth_templates")),
    )


def _names(value: Any) -> list[str] | None:
    """The strings in ``value`` when it is a list (possibly empty); None otherwise."""
    if not isinstance(value, list):
        return None
    return [item for item in value if isinstance(item, str) and item]
