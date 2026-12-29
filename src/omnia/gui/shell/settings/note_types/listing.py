"""What a feature's Note types button lists: its note types and cards, its badge, what to add.

A note type, or one card (template) of it, may have settings of its own (ADR-090, ADR-098). The
popover lists each note type with its cards indented under it; a note type with only cards
stored gets a heading row that opens nothing. Each row says how many of its values differ from
the feature's default now (``differs``, counted by the caller's form), not how many it stores:
every stored scope is a full copy.

Pure: no ``aqt``/``anki`` import (the collection's note types and templates are handed in).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import (
    NamedSettingsList,
    NoteTypeOverrides,
    NoteTypeSettings,
    Scope,
)

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository
    from omnia.core.plugin import Component

#: One note type of the collection: ``(id, name, its card template names in order)``.
NoteTypeCards = tuple[int, str, tuple[str, ...]]

#: Between a note type's name and its card's in a label: "Vocabulary › word2mean".
_CARD_MARK = " › "  # i18n: keep (a symbol)


@dataclass(frozen=True)
class NoteTypeRow:
    """One row of the popover: a note type, one card of it, or a note type's heading.

    Attributes:
        id: The note type's id (a string, as stored).
        card: ``""`` for the note type's row, else the card template's name.
        name: The note type's name now: the collection's, else the one stored.
        label: What the row reads: the name, or "name › card".
        missing: The collection lacks the note type, or the note type lacks the card (renamed
            or deleted): its settings are kept, and it can only be removed.
        differs: How many of its rows differ from the feature's default now.
        stored: False only for a heading (the note type is not stored, some of its cards are).
        enabled: Whether the feature runs on the scope (``NoteTypeOverrides.enabled``): a
            switched-off one keeps its settings. True for a heading.
        uses: The name of its settings in use, when it keeps more than one (ADR-173), else ``""``.
    """

    id: str
    card: str
    name: str
    label: str
    missing: bool
    differs: int
    stored: bool
    enabled: bool = True
    uses: str = ""


class NoteTypeListing:
    """The note types and cards one feature gives settings of their own, against the collection.

    Args:
        overrides: The feature's stored override map.
        collection: Every note type of the collection, with its card templates; empty when it
            cannot be read (the popover then lists the stored ones only).
        differs: How many rows of the feature's form differ from its default with these values.
    """

    def __init__(
        self,
        overrides: NoteTypeOverrides,
        collection: Sequence[NoteTypeCards],
        differs: Callable[[Mapping[str, Any]], int] = lambda _values: 0,
    ) -> None:
        self._overrides = overrides
        self._names = {str(ntid): name for ntid, name, _cards in collection}
        self._templates = {str(ntid): tuple(cards) for ntid, _name, cards in collection}
        self._differs = differs

    def rows(self) -> list[NoteTypeRow]:
        """Note types by name; each followed by its cards in template order, then missing ones."""
        rows: list[NoteTypeRow] = []
        for note_type_id in sorted(self._stored_ids(), key=self._sort_key):
            name = self.name_of(note_type_id)
            missing = note_type_id not in self._names
            stored = self._overrides.has(note_type_id)
            values = self._overrides.values_for(note_type_id)
            rows.append(
                NoteTypeRow(
                    note_type_id,
                    "",
                    name,
                    name,
                    missing,
                    self._differs(values) if stored else 0,
                    stored,
                    self._overrides.enabled(note_type_id) if stored else True,
                    self._uses(note_type_id) if stored else "",
                )
            )
            templates = self._templates.get(note_type_id, ())
            cards = self._overrides.cards_of(note_type_id)
            ordered = [c for c in templates if c in cards]
            ordered += [c for c in cards if c not in templates]
            for card in ordered:
                rows.append(
                    NoteTypeRow(
                        note_type_id,
                        card,
                        name,
                        self.label_of(note_type_id, card),
                        missing or card not in templates,
                        self._differs(self._overrides.values_for(note_type_id, card)),
                        True,
                        self._overrides.enabled(note_type_id, card),
                        self._uses(note_type_id, card),
                    )
                )
        return rows

    def _uses(self, note_type_id: str, card: str = "") -> str:
        """The name of the stored scope's settings in use, when it keeps more than one."""
        named = NamedSettingsList(self._overrides, Scope(note_type_id, card))
        return named.in_use if len(named.all()) > 1 else ""

    def addable(self) -> list[dict[str, str]]:
        """What "Add a note type or card…" offers: ``{id, card, label}``, by note type name.

        Every note type not stored, and every card not stored of a note type with two or more
        templates (one with a single template, or a cloze, has nothing to tell apart).
        """
        found: list[dict[str, str]] = []
        for note_type_id in sorted(self._names, key=self._sort_key):
            if not self._overrides.has(note_type_id):
                found.append(
                    {
                        "id": note_type_id,
                        "card": "",
                        "label": self.name_of(note_type_id),
                    }
                )
            templates = self._templates.get(note_type_id, ())
            if len(templates) < 2:
                continue
            for card in templates:
                if not self._overrides.has(note_type_id, card):
                    found.append(
                        {
                            "id": note_type_id,
                            "card": card,
                            "label": self.label_of(note_type_id, card),
                        }
                    )
        return found

    def targets(self, note_type_id: str, card: str = "") -> list[dict[str, Any]]:
        """Where a scope's settings can be copied: ``{id, card, label, stored}``, by name.

        Every note type of the collection and every card of one with two or more templates
        (as :meth:`addable` offers them), but the scope itself; ``stored``: it has settings of
        its own already, which a copy would replace.
        """
        found: list[dict[str, Any]] = []
        for target_id in sorted(self._names, key=self._sort_key):
            templates = self._templates.get(target_id, ())
            cards = ("", *templates) if len(templates) >= 2 else ("",)
            for each in cards:
                if (target_id, each) == (note_type_id, card):
                    continue
                found.append(
                    {
                        "id": target_id,
                        "card": each,
                        "label": self.label_of(target_id, each),
                        "stored": self._overrides.has(target_id, each),
                    }
                )
        return found

    def name_of(self, note_type_id: str) -> str:
        """The note type's name now: the collection's, else the stored one, else its id."""
        stored = next(
            (
                e.name
                for e in self._overrides.entries()
                if e.note_type_id == note_type_id and e.name
            ),
            "",
        )
        return self._names.get(note_type_id) or stored or note_type_id

    def label_of(self, note_type_id: str, card: str = "") -> str:
        """What a scope reads as: the note type's name, or "name › card"."""
        name = self.name_of(note_type_id)
        return f"{name}{_CARD_MARK}{card}" if card else name

    def has_card(self, note_type_id: str, card: str) -> bool:
        """Whether the collection's note type has a card template of that name."""
        return card in self._templates.get(note_type_id, ())

    def note_type_ids(self) -> list[str]:
        """Every note type of the collection, by id (none when it cannot be read)."""
        return list(self._names)

    def templates_of(self, note_type_id: str) -> tuple[str, ...]:
        """The collection's card templates of the note type, in order (none when it lacks it)."""
        return self._templates.get(note_type_id, ())

    def payload(self) -> dict[str, Any]:
        """What the popover draws: its rows, what it can add, the badge count, and whether
        the feature runs on the note types not listed (``runUnlisted``)."""
        rows = self.rows()
        return {
            "rows": [asdict(row) for row in rows],
            "addable": self.addable(),
            "count": sum(1 for row in rows if row.stored),
            "runUnlisted": self._overrides.run_unlisted,
        }

    @staticmethod
    def badge(plugin: Component, repo: ConfigRepository) -> Optional[int]:
        """What ``plugin``'s header button says: how many scopes (note types and cards) have
        settings of their own.

        None when it has no button: the plugin offers nothing per note type, or keeps its note
        types on a page of its own (``own_note_type_page``, Memory Stages), whose own list wins
        over any flagged field.
        """
        if getattr(plugin, "own_note_type_page", False):
            return None
        model = getattr(plugin, "config_model", None)
        if model is None or not NoteTypeSettings.overridable_keys(model):
            return None
        overrides = NoteTypeOverrides.of_section(repo.raw_section(plugin.id))
        return len(overrides.entries())

    def _stored_ids(self) -> list[str]:
        """Every note type with a stored scope (its own, or a card's), in stored order."""
        seen: dict[str, None] = {}
        for entry in self._overrides.entries():
            seen.setdefault(entry.note_type_id, None)
        return list(seen)

    def _sort_key(self, note_type_id: str) -> str:
        return self.name_of(note_type_id).casefold()
