"""One note type's Memory Stages setup, read from its stored entry: per card template, and shared.

Pure: no ``aqt``/``anki`` imports.

A note-type entry of Memory Stages' ``note_types`` map holds the thresholds its card templates share and one table
per card template (ADR-091)::

    enabled = true
    choice_below = 0.70               # FormPolicy's keys, the cue penalties, the daily cap
    [templates.mean2word]
    answer_field = "Word"             # what the card asks to recall; absent: a self-asking card
    choices_field = "Word (quiz)"     # wrong options; absent: other notes' answers
    cue_style = "random"              # or a HintStyle value
    group_field = ""                  # wrong options from the same group first
    distinct_field = ""               # never a wrong option sharing this value
    front_swaps = [{from = "Definition", to = "Example 1",   # at the type level, the front
                    with = [{from = "Definition (audio)",   # asks from another field (one
                             to = "Example 1 (audio)"}]}]  # group, at random), the linked
                                      # pairs (``with``) swapped with it ...
    back_swaps = [{from = "Example 1", to = "Example 2", both = true, with = []}]  # ... and
                                      # the back too; ``both``: each takes the other's place
    swap_share = 0.70                 # ... this share of the reviews, each side on its own
    swap_by_type = true               # swaps at the note type's type level (its Type
                                      # thresholds); false: from these two instead
    swap_stability_days = 7.0
    swap_retrievability = 0.85
    swap_mask = true                  # the answer hidden in a front pair's text
    unlocks_after = "word2mean"       # locked until that card of the note is secure
    forms = {choice = true, cue = true, type = false}   # the forms Level 1 may ask in
    [templates.mean2word.level_two]   # its Level 2 (see ``levels/level_two/spec.py``),
                                      # with its own ``forms`` (absent: Level 1's)

Everything is optional; anything unreadable reads as its default and stays stored as written
(ADR-010, ADR-024). Any field may stand in for any other, whatever each holds; the setup check
says when the kinds differ, and blocks it where the template uses the field inside markup
(:mod:`.setup_checks`). A group stored before linked pairs (no ``with`` key) swaps the fields
named like ``<from> (x)`` with it, as it always did (``SwapPair.implied``), until the settings
page saves it with those pairs written out; ``back_audio_swaps``, the back's list before it took
any kind, is read when ``back_swaps`` is absent. ``answer_mode`` and ``cue_phrases_field``, written by an older Omnia (a
spoken answer and its key phrases), stay stored and are ignored: a card with an answer field is
always answered in one box, which Voice Answer may fill. An entry in the shape before ADR-091 is translated on read
(:class:`~.legacy_entry.LegacyEntry`), one way only, and so are a table's swap keys before
ADR-093 (``swap_from``/``swap_to``, ``back_audio``; :class:`~.legacy_entry.LegacySwaps`).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.reviewing.memory_stage.quiz import RANDOM, CuePenalties
from omnia.plugins.reviewing.memory_stage.stages.forms import (
    FORMS_KEY,
    FormPolicy,
    FormTicks,
)
from omnia.plugins.reviewing.memory_stage.stages.legacy_entry import (
    LegacyEntry,
    LegacySwaps,
)
from omnia.plugins.reviewing.memory_stage.stages.levels.level_two import (
    LEVEL_TWO_KEY,
    LevelTwoSpec,
)

TEMPLATES = "templates"
#: Notes a day whose next card may unlock, per note type.
DEFAULT_DAILY_UNLOCK_CAP = 10
_MAX_DAILY_UNLOCK_CAP = 10_000


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _share(value: Any, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(1.0, float(value)))


def _days(value: Any, default: float) -> float:
    """A stored stability in days, clamped; the default when it is not a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(_MAX_DAYS, float(value)))


#: The longest a stored stability may be, in days.
_MAX_DAYS = 36_500.0
#: When a template that does not swap by the type level swaps, until the learner sets it.
DEFAULT_SWAP_STABILITY_DAYS = 7.0
DEFAULT_SWAP_RETRIEVABILITY = 0.85


#: How a group stored before linked pairs swaps the fields named after its own: every
#: ``<from> (x)`` (the front's), or only those holding audio (the back's old audio list).
IMPLIED_ANY = "any"
IMPLIED_AUDIO = "audio"


def _bool(value: Any) -> bool:
    return value is True


@dataclass(frozen=True)
class SwapLink:
    """One field standing in for another: ``source -> target``, or both ways (``both``).

    Both ways, each takes the other's place where the side shows it, so neither shows twice.
    """

    source: str
    target: str
    both: bool = False

    @classmethod
    def of(cls, item: Any) -> SwapLink | None:
        """A stored ``{from, to, both}`` table, or None when it is not a complete one."""
        if not isinstance(item, Mapping):
            return None
        link = cls(
            _text(item.get("from")), _text(item.get("to")), _bool(item.get("both"))
        )
        return link if link.is_complete else None

    @property
    def is_complete(self) -> bool:
        """Both fields named, and not the same one."""
        return bool(self.source and self.target and self.source != self.target)

    def mapping(self) -> list[tuple[str, str]]:
        """What it replaces: ``source -> target``, and back when ``both``."""
        out = [(self.source, self.target)]
        if self.both:
            out.append((self.target, self.source))
        return out

    def stored(self) -> dict[str, Any]:
        """The link as a stored table (``both`` only when set)."""
        out: dict[str, Any] = {"from": self.source, "to": self.target}
        if self.both:
            out["both"] = True
        return out


@dataclass(frozen=True)
class SwapPair:
    """One swap group of a card's side: its pair (``source -> target``, or both ways) and the
    pairs linked to it (``links``), swapped together whenever the group is drawn.

    Stored as ``{from, to, both, with = [{from, to, both}, …]}`` in a template's
    ``front_swaps`` or ``back_swaps`` list. A field is named once in a group: a link naming one
    the group names already is dropped.

    Attributes:
        implied: Stored before linked pairs (no ``with``): the fields named ``<from> (x)`` swap
            with it, :data:`IMPLIED_ANY` or :data:`IMPLIED_AUDIO` (only those holding audio).
    """

    source: str
    target: str
    both: bool = False
    links: tuple[SwapLink, ...] = ()
    implied: str = ""

    @classmethod
    def read_list(cls, value: Any, implied: str = IMPLIED_ANY) -> tuple[SwapPair, ...]:
        """The complete groups of a stored list, in order, once each.

        A group missing a side, naming one field twice, or that is not a table is skipped; a
        value that is not a list reads as no groups. A group with no ``with`` key reads as
        ``implied`` (stored before linked pairs).
        """
        if not isinstance(value, Sequence) or isinstance(value, str):
            return ()
        pairs: list[SwapPair] = []
        for item in value:
            head = SwapLink.of(item)
            if head is None:
                continue
            stored = item.get("with")
            links: list[SwapLink] = []
            named = {head.source, head.target}
            for each in (
                stored
                if isinstance(stored, Sequence) and not isinstance(stored, str)
                else ()
            ):
                link = SwapLink.of(each)
                if link is None or {link.source, link.target} & named:
                    continue
                named |= {link.source, link.target}
                links.append(link)
            pair = cls(
                head.source,
                head.target,
                head.both,
                tuple(links),
                "" if "with" in item else implied,
            )
            if pair not in pairs:
                pairs.append(pair)
        return tuple(pairs)

    @property
    def is_complete(self) -> bool:
        """Both fields named, and not the same one."""
        return self.head.is_complete

    @property
    def head(self) -> SwapLink:
        """The group's own pair."""
        return SwapLink(self.source, self.target, self.both)

    def rows(self) -> tuple[SwapLink, ...]:
        """The group's pair, then its links, in order."""
        return (self.head, *self.links)

    def fields(self) -> list[str]:
        """Every field the group names, in order."""
        return [name for row in self.rows() for name in (row.source, row.target)]

    def with_links(self, links: Sequence[SwapLink]) -> SwapPair:
        """This group with ``links`` written out (no longer implied)."""
        return SwapPair(self.source, self.target, self.both, tuple(links))

    def stored(self) -> dict[str, Any]:
        """The group as a stored table, its links written out (``with``, empty for none)."""
        return {**self.head.stored(), "with": [link.stored() for link in self.links]}


@dataclass(frozen=True)
class TemplateSpec:
    """One card template's setup (see the module docstring for each key)."""

    name: str
    answer_field: str = ""
    choices_field: str = ""
    group_field: str = ""
    distinct_field: str = ""
    cue_style: str = RANDOM
    front_swaps: tuple[SwapPair, ...] = ()
    back_swaps: tuple[SwapPair, ...] = ()
    swap_share: float = 0.70
    swap_mask: bool = True
    unlocks_after: str = ""
    forms: FormTicks = field(default_factory=FormTicks)
    level_two: LevelTwoSpec = field(default_factory=LevelTwoSpec)
    #: It swaps at the note type's type level (its Type thresholds); False: by the two below.
    swap_by_type: bool = True
    swap_stability_days: float = DEFAULT_SWAP_STABILITY_DAYS
    swap_retrievability: float = DEFAULT_SWAP_RETRIEVABILITY

    @classmethod
    def of(cls, name: str, entry: Any) -> TemplateSpec:
        """Read a stored template table leniently; anything unreadable is the default."""
        if not isinstance(entry, Mapping):
            return cls(name)
        mask = entry.get("swap_mask")
        by_type = entry.get("swap_by_type")
        return cls(
            name=name,
            answer_field=_text(entry.get("answer_field")),
            choices_field=_text(entry.get("choices_field")),
            group_field=_text(entry.get("group_field")),
            distinct_field=_text(entry.get("distinct_field")),
            cue_style=_text(entry.get("cue_style")) or RANDOM,
            front_swaps=SwapPair.read_list(
                entry["front_swaps"]
                if "front_swaps" in entry
                else LegacySwaps.front(entry)
            ),
            back_swaps=(
                SwapPair.read_list(entry["back_swaps"])
                if "back_swaps" in entry
                else SwapPair.read_list(
                    (
                        entry["back_audio_swaps"]
                        if "back_audio_swaps" in entry
                        else LegacySwaps.back(entry)
                    ),
                    IMPLIED_AUDIO,
                )
            ),
            swap_share=_share(entry.get("swap_share"), 0.70),
            swap_mask=mask if isinstance(mask, bool) else True,
            unlocks_after=_text(entry.get("unlocks_after")),
            forms=FormTicks.of(entry.get(FORMS_KEY)),
            level_two=LevelTwoSpec.of(entry.get(LEVEL_TWO_KEY)),
            swap_by_type=by_type if isinstance(by_type, bool) else True,
            swap_stability_days=_days(
                entry.get("swap_stability_days"), DEFAULT_SWAP_STABILITY_DAYS
            ),
            swap_retrievability=_share(
                entry.get("swap_retrievability"), DEFAULT_SWAP_RETRIEVABILITY
            ),
        )

    @property
    def asks(self) -> bool:
        """The card asks for an answer (choice, cue, type); False: a self-asking card."""
        return bool(self.answer_field)

    @property
    def plans(self) -> bool:
        """A showing of the card may change anything: it asks, swaps, or has a Level 2."""
        return self.asks or self.swaps or self.level_two.active

    def ticks(self, level: int) -> FormTicks:
        """The forms a round at ``level`` may ask in: Level 2's own ticks, else Level 1's."""
        if level == 2 and self.level_two.forms is not None:
            return self.level_two.forms
        return self.forms

    @property
    def swaps(self) -> bool:
        """At the type level the card may show other fields on its front or its back."""
        return bool(self.front_swaps or self.back_swaps)

    def swap_fields(self) -> list[str]:
        """Every field the swap groups name, their links' too, in order, once each."""
        names = [
            name
            for pair in (*self.front_swaps, *self.back_swaps)
            for name in pair.fields()
        ]
        return list(dict.fromkeys(names))

    def fields(self) -> list[str]:
        """Every field the setup names, the answer first (unnamed ones left out)."""
        targets = [
            name
            for target in self.level_two.targets
            for name in (target.field, target.sound_field)
        ]
        named = (
            self.answer_field,
            self.choices_field,
            self.group_field,
            self.distinct_field,
            *targets,
        )
        return list(dict.fromkeys(name for name in named if name))

    def pool_fields(self) -> tuple[str, str, str]:
        """The fields the distractor pool reads per note: answer, group, distinct."""
        return (self.answer_field, self.group_field, self.distinct_field)


@dataclass(frozen=True)
class NoteTypeSetup:
    """One enabled note type's setup: shared thresholds and its card templates' specs."""

    name: str
    policy: FormPolicy = field(default_factory=FormPolicy)
    penalties: CuePenalties = field(default_factory=CuePenalties)
    daily_unlock_cap: int = DEFAULT_DAILY_UNLOCK_CAP
    templates: Mapping[str, TemplateSpec] = field(default_factory=dict)

    @classmethod
    def of(
        cls, name: str, entry: Any, templates: Sequence[str], typed: Sequence[str]
    ) -> NoteTypeSetup:
        """Read a stored entry (translated first when it is in the old shape).

        Args:
            name: The note type.
            entry: Its stored entry.
            templates: Its card templates, in order: each gets a spec (the default when the
                entry names none for it).
            typed: Its card templates that ask to type the answer (the old shape's default
                truth templates).
        """
        values: Mapping[str, Any] = entry if isinstance(entry, Mapping) else {}
        if LegacyEntry.is_legacy(values):
            values = LegacyEntry.translate(values, templates, typed)
        stored = values.get(TEMPLATES)
        tables = stored if isinstance(stored, Mapping) else {}
        cap = values.get("daily_unlock_cap")
        if isinstance(cap, bool) or not isinstance(cap, int):
            cap = DEFAULT_DAILY_UNLOCK_CAP
        return cls(
            name=name,
            policy=FormPolicy.of(values),
            penalties=CuePenalties.of(values.get("cue_penalties")),
            daily_unlock_cap=max(0, min(_MAX_DAILY_UNLOCK_CAP, cap)),
            templates={t: TemplateSpec.of(t, tables.get(t)) for t in templates},
        )

    def spec(self, template: str) -> Optional[TemplateSpec]:
        """``template``'s spec, or None when the note type has no such card template."""
        return self.templates.get(template)
