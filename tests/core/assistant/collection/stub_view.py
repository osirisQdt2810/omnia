"""A synthetic collection for the Assistant's collection tests: plain rows, no Anki.

Two decks (one with a subdeck), three note types (one asks to type the answer, one is cloze), a
card under review when asked for. Nothing here comes from a real profile.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.assistant.collection import (
    CardRow,
    CollectionNames,
    DeckOptions,
    DeckRow,
    NoteRow,
    NoteTypeRow,
    NoteTypeTemplates,
    TemplateRow,
    TemplateText,
)
from omnia.core.plugin import FeaturePlugin, FeatureTarget
from omnia.core.sections import SectionFacility, SectionSetting

LONGMAN = DeckRow(10, "Longman Picture", new=10, learning=3, review=45, cards=1200)
UNIT = DeckRow(11, "Longman Picture::Unit 1", new=5, learning=1, review=20, cards=300)
SPANISH = DeckRow(20, "Spanish Verbs", new=15, learning=4, review=61, cards=420)
DEFAULT = DeckRow(1, "Default")

PICTURE = NoteTypeRow(
    "Longman Picture",
    fields=("Word", "Picture", "Meaning"),
    templates=(TemplateRow("Recognise"), TemplateRow("Spell", typing=True)),
    notes=600,
)
BASIC = NoteTypeRow(
    "Basic", fields=("Front", "Back"), templates=(TemplateRow("Card 1"),), notes=210
)
CLOZE = NoteTypeRow(
    "Spanish Cloze",
    fields=("Text", "Extra"),
    templates=(TemplateRow("Cloze"),),
    cloze=True,
    notes=40,
)
OPTIONS = DeckOptions(
    preset="Longman",
    new_per_day=20,
    reviews_per_day=200,
    learning_steps=(1.0, 10.0),
    relearning_steps=(10.0,),
    desired_retention=0.9,
    maximum_interval=36500,
)
REVIEWING = CardRow(
    note_id=501,
    deck_id=11,
    deck="Longman Picture::Unit 1",
    note_type="Longman Picture",
    template="Spell",
    state="review",
    interval_days=12,
    reviews=8,
    lapses=1,
)


#: Card templates and styling (ADR-069): a vocabulary note type whose cards ask a meaning.
VOCAB_TEMPLATES = NoteTypeTemplates(
    "Vocabulary Plus",
    templates=(
        TemplateText(
            "word2mean",
            0,
            front="<div class=word>{{Word}}</div>",
            back="{{FrontSide}}<hr id=answer>{{Meaning}}",
        ),
        TemplateText(
            "mean2word",
            1,
            front="<div class=meaning>{{Meaning}}</div>{{type:Word}}",
            back="{{FrontSide}}<hr id=answer><div class=word>{{Word}}</div>{{Example}}",
        ),
    ),
    css=".card { font-family: serif; } .meaning { color: teal; }",
)
BASIC_TEMPLATES = NoteTypeTemplates(
    "Basic",
    templates=(TemplateText("Card 1", 0, front="{{Front}}", back="{{Back}}"),),
    css=".card { font-size: 20px; }",
)
#: Notes, by id: ``(note type, modified, fields)``.
NOTE_ROWS = {
    501: ("Longman Picture", 100, {"Word": "cat", "Meaning": "con mèo"}),
    601: (
        "Vocabulary Plus",
        200,
        {"Word": "ephemeral", "Meaning": "lasting a very short time", "Example": ""},
    ),
    602: (
        "Vocabulary Plus",
        300,
        {"Word": "ubiquitous", "Meaning": "found everywhere", "Example": "Phones are."},
    ),
}


@dataclass
class StubView:
    """:class:`~omnia.core.assistant.collection.CollectionView` over the rows above."""

    deck_rows: list[DeckRow] = field(
        default_factory=lambda: [DEFAULT, LONGMAN, UNIT, SPANISH]
    )
    type_rows: list[NoteTypeRow] = field(
        default_factory=lambda: [PICTURE, BASIC, CLOZE]
    )
    selected: Optional[int] = 1
    card: Optional[CardRow] = None
    fsrs_on: bool = True
    notes: dict[int, dict[str, str]] = field(
        default_factory=lambda: {
            501: {
                "Word": "cat",
                "Picture": '<img src="cat.jpg">',
                "Meaning": "con mèo [sound:cat.mp3]",
            }
        }
    )
    templates: list[NoteTypeTemplates] = field(
        default_factory=lambda: [VOCAB_TEMPLATES, BASIC_TEMPLATES]
    )
    note_table: dict[int, tuple[str, int, dict[str, str]]] = field(
        default_factory=lambda: dict(NOTE_ROWS)
    )
    calls: list[str] = field(default_factory=list)

    def names(self) -> CollectionNames:
        self.calls.append("names")
        return CollectionNames(
            tuple(d.name for d in self.deck_rows),
            tuple(t.name for t in self.type_rows),
        )

    def decks(self) -> Sequence[DeckRow]:
        self.calls.append("decks")
        return list(self.deck_rows)

    def note_types(self) -> Sequence[NoteTypeRow]:
        self.calls.append("note_types")
        return list(self.type_rows)

    def deck_options(self, deck_id: int) -> Optional[DeckOptions]:
        return OPTIONS

    def card_states(self, deck_ids: Sequence[int]) -> Mapping[str, int]:
        self.calls.append(f"states {sorted(deck_ids)}")
        return {"new": 500, "learning": 3, "review": 690, "suspended": 7}

    def deck_note_types(self, deck_ids: Sequence[int]) -> Sequence[str]:
        if set(deck_ids) & {10, 11}:
            return ["Longman Picture"]
        if 20 in deck_ids:
            return ["Spanish Cloze", "Basic"]
        return []

    def fsrs(self) -> bool:
        return self.fsrs_on

    def selected_deck_id(self) -> Optional[int]:
        return self.selected

    def current_card(self) -> Optional[CardRow]:
        return self.card

    def note_fields(self, note_id: int) -> Mapping[str, str]:
        self.calls.append(f"fields {note_id}")
        return self.notes.get(note_id, {})

    def example_note(
        self, note_type: str, deck_id: Optional[int]
    ) -> Optional[Mapping[str, str]]:
        self.calls.append(f"example {note_type}")
        return self.notes[501] if note_type == "Longman Picture" else None

    def note_type_templates(self) -> Sequence[NoteTypeTemplates]:
        self.calls.append("templates")
        return list(self.templates)

    def note_stamps(self, limit: int) -> Sequence[tuple[int, int]]:
        self.calls.append(f"stamps {limit}")
        stamps = [(nid, mod) for nid, (_t, mod, _f) in self.note_table.items()]
        return sorted(stamps, key=lambda s: -s[1])[:limit]

    def note_rows(self, note_ids: Sequence[int]) -> Sequence[NoteRow]:
        self.calls.append(f"note rows {sorted(note_ids)}")
        return [
            NoteRow(nid, kind, mod, fields)
            for nid in note_ids
            if nid in self.note_table
            for kind, mod, fields in (self.note_table[nid],)
        ]


class StubRepo:
    """The config slice the applicability reads: switches and raw sections."""

    def __init__(
        self,
        enabled: Sequence[str] = (),
        sections: Optional[dict[str, dict[str, Any]]] = None,
    ) -> None:
        self.enabled = set(enabled)
        self.sections = sections or {}

    def is_enabled(self, plugin_id: str) -> bool:
        return plugin_id in self.enabled

    def raw_section(self, section: str) -> dict[str, Any]:
        return dict(self.sections.get(section, {}))


class PerDeck(FeaturePlugin):
    """A feature with per-deck rows (``per_deck: {deck id: {"on": bool}}``)."""

    id = "per_deck"
    name = "Per Deck"

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        if target.deck_id is None:
            return ""
        row = repo.raw_section(self.id).get("per_deck", {}).get(str(target.deck_id))
        if row is None:
            return "no per-deck row: global settings"
        return "per-deck row: on" if row.get("on") else "per-deck row: off here"


class Typing(FeaturePlugin):
    """A grader that acts on the templates that ask to type the answer."""

    id = "typing"
    name = "Typing"

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        if not target.note_type:
            return ""
        if not target.typing_templates:
            return "grades none of its cards"
        return "grades " + ", ".join(target.typing_templates)


class Plain(FeaturePlugin):
    """A feature with nothing to say per deck or note type."""

    id = "plain"
    name = "Plain"


class Library(SectionFacility):
    """An always-on facility that speaks only about the note types it installed."""

    id = "library"
    name = "Library"

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        if target.note_type == "Longman Picture":
            return 'installed from the Omnia sample "Longman Picture"'
        return ""


class Setting(SectionSetting):
    """A setting of its category (never a feature acting on a deck)."""

    id = "setting"
    name = "Setting"

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        return "should never be asked"


REGISTRY = {
    "per_deck": PerDeck,
    "typing": Typing,
    "plain": Plain,
    "library": Library,
    "setting": Setting,
}
