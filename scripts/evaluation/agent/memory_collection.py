"""A small synthetic collection in memory, for the agent's evaluation (no Anki, no profile).

:class:`MemoryCollection` is a ``CollectionView`` (``core/intelligence/assistant/collection``) over plain rows:
decks "English" (with "English::Vocabulary") and "Spanish Verbs"; a "Vocabulary Plus" note type
whose ``mean2word`` card asks to type the word (``{{type:Word}}``); a few notes, among them
*resilient*, whose two cards have a schedule (one overdue). Its search reads the Anki syntax the
agent writes — words, ``field:value``, ``note:``, ``deck:`` (``::*`` too), ``tag:``, ``is:due``,
``is:new``, ``is:suspended``, ``or`` and parentheses — closely enough to evaluate with; a search
with unbalanced parentheses is refused as Anki refuses it.

Nothing here comes from a real collection.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.intelligence.assistant.collection import (
    CardRow,
    CardSchedule,
    CollectionNames,
    DeckOptions,
    DeckRow,
    NoteDetail,
    NoteRow,
    NoteTypeRow,
    NoteTypeTemplates,
    TemplateRow,
    TemplateText,
)

_DECKS = (
    DeckRow(1, "English", new=5, learning=1, review=12, cards=40),
    DeckRow(2, "English::Vocabulary", new=5, learning=1, review=10, cards=30),
    DeckRow(3, "Spanish Verbs", new=10, learning=0, review=20, cards=60),
)
_VOCAB = NoteTypeTemplates(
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
    css=".card { font-family: serif; }",
    fields=("Word", "Meaning", "Example"),
)
_BASIC = NoteTypeTemplates(
    "Basic",
    templates=(TemplateText("Card 1", 0, front="{{Front}}", back="{{Back}}"),),
    css=".card { font-size: 20px; }",
    fields=("Front", "Back"),
)


def _card(
    template: str, deck: str, state: str = "review", **facts: Any
) -> CardSchedule:
    return CardSchedule(template, deck, state, **facts)


@dataclass(frozen=True)
class _Note:
    note_type: str
    fields: Mapping[str, str]
    cards: tuple[CardSchedule, ...]
    tags: tuple[str, ...] = ()


_VOCAB_DECK = "English::Vocabulary"
_NOTES: dict[int, _Note] = {
    601: _Note(
        "Vocabulary Plus",
        {"Word": "ephemeral", "Meaning": "lasting a very short time", "Example": ""},
        (
            _card("word2mean", _VOCAB_DECK, due_in_days=10, interval_days=20,
                  stability_days=25.0, elapsed_days=10.0, reps=7, lapses=0),
            _card("mean2word", _VOCAB_DECK, state="new"),
        ),
        ("english",),
    ),
    603: _Note(
        "Vocabulary Plus",
        {
            "Word": "resilient",
            "Meaning": "able to recover quickly",
            "Example": "Children are resilient.",
        },
        (
            _card("word2mean", _VOCAB_DECK, due_in_days=3, interval_days=12,
                  stability_days=15.0, elapsed_days=9.0, reps=9, lapses=1),
            _card("mean2word", _VOCAB_DECK, due_in_days=-2, interval_days=5,
                  stability_days=4.0, elapsed_days=7.0, reps=6, lapses=2),
        ),
        ("english", "c1"),
    ),
    701: _Note(
        "Basic",
        {"Front": "hablar", "Back": "to speak"},
        (_card("Card 1", "Spanish Verbs", due_in_days=0, interval_days=4, reps=3),),
    ),
}  # fmt: skip
_TOKEN = re.compile(r'\(|\)|-?[\w:*]+:"[^"]*"|"[^"]*"|[^\s()]+')


@dataclass
class MemoryCollection:
    """The synthetic collection, read as the Assistant reads a real one (module docstring)."""

    notes: dict[int, _Note] = field(default_factory=lambda: dict(_NOTES))
    calls: list[str] = field(default_factory=list)

    # --- names, decks, note types -----------------------------------------------------
    def names(self) -> CollectionNames:
        return CollectionNames(
            tuple(d.name for d in _DECKS), tuple(t.name for t in (_VOCAB, _BASIC))
        )

    def decks(self) -> Sequence[DeckRow]:
        return list(_DECKS)

    def note_types(self) -> Sequence[NoteTypeRow]:
        return [
            NoteTypeRow(
                t.name,
                fields=t.fields,
                templates=tuple(
                    TemplateRow(x.name, "{{type:" in x.front) for x in t.templates
                ),
                notes=sum(1 for n in self.notes.values() if n.note_type == t.name),
            )
            for t in (_VOCAB, _BASIC)
        ]

    def deck_options(self, deck_id: int) -> Optional[DeckOptions]:
        return DeckOptions("Default", 20, 200, (1.0, 10.0), (10.0,), 0.9, 36500)

    def card_states(self, deck_ids: Sequence[int]) -> Mapping[str, int]:
        return {"new": 15, "learning": 1, "review": 80, "suspended": 2}

    def deck_note_types(self, deck_ids: Sequence[int]) -> Sequence[str]:
        return ["Vocabulary Plus"] if set(deck_ids) & {1, 2} else ["Basic"]

    def fsrs(self) -> bool:
        return True

    def selected_deck_id(self) -> Optional[int]:
        return 2

    def current_card(self) -> Optional[CardRow]:
        return None

    def note_fields(self, note_id: int) -> Mapping[str, str]:
        note = self.notes.get(note_id)
        return dict(note.fields) if note else {}

    def example_note(
        self, note_type: str, deck_id: Optional[int]
    ) -> Optional[Mapping[str, str]]:
        return next(
            (dict(n.fields) for n in self.notes.values() if n.note_type == note_type),
            None,
        )

    def note_type_templates(self) -> Sequence[NoteTypeTemplates]:
        return [_VOCAB, _BASIC]

    def note_stamps(self, limit: int) -> Sequence[tuple[int, int]]:
        return [(nid, nid) for nid in sorted(self.notes, reverse=True)][:limit]

    def note_rows(self, note_ids: Sequence[int]) -> Sequence[NoteRow]:
        return [
            NoteRow(nid, self.notes[nid].note_type, nid, dict(self.notes[nid].fields))
            for nid in note_ids
            if nid in self.notes
        ]

    # --- the agent's reads --------------------------------------------------------------
    def find_notes(self, query: str, limit: int) -> tuple[tuple[int, ...], int]:
        self.calls.append(f"find {query}")
        tokens = _TOKEN.findall(query)
        if tokens.count("(") != tokens.count(")"):
            raise ValueError("unbalanced parentheses")
        found = tuple(
            nid for nid, note in self.notes.items() if _Search(tokens).matches(note)
        )
        return found[: max(0, limit)], len(found)

    def note_details(self, note_ids: Sequence[int]) -> Sequence[NoteDetail]:
        self.calls.append(f"details {list(note_ids)}")
        return [
            NoteDetail(nid, n.note_type, dict(n.fields), n.tags, n.cards)
            for nid in note_ids
            if (n := self.notes.get(nid)) is not None
        ]

    def review_retention(self, deck_ids: Sequence[int], days: int) -> tuple[int, int]:
        return (182, 200)


class _Search:
    """One search, read: ``or`` binds looser than the implied ``and``; ``-`` negates."""

    def __init__(self, tokens: Sequence[str]) -> None:
        self._tokens = list(tokens)
        self._at = 0

    def matches(self, note: _Note) -> bool:
        self._at = 0
        return self._any(note) if self._tokens else True

    def _any(self, note: _Note) -> bool:
        result = self._all(note)
        while self._peek().lower() == "or":
            self._at += 1
            result = self._all(note) or result
        return result

    def _all(self, note: _Note) -> bool:
        result = True
        while self._peek() not in ("", ")") and self._peek().lower() != "or":
            result = self._one(note) and result
        return result

    def _one(self, note: _Note) -> bool:
        token = self._tokens[self._at]
        self._at += 1
        if token == "(":
            result = self._any(note)
            self._at += 1  # the ")"
            return result
        negate = token.startswith("-")
        return self._atom(note, token.lstrip("-")) != negate

    def _peek(self) -> str:
        return self._tokens[self._at] if self._at < len(self._tokens) else ""

    @staticmethod
    def _atom(note: _Note, token: str) -> bool:
        key, sep, value = token.partition(":")
        value = value.strip('"').casefold()
        if not sep:
            word = key.strip('"').casefold().replace("*", "")
            return any(word in v.casefold() for v in note.fields.values())
        key = key.casefold()
        if key == "note":
            return note.note_type.casefold() == value
        if key == "deck":
            if value.endswith("::*"):
                return any(c.deck.casefold().startswith(value[:-1]) for c in note.cards)
            return any(c.deck.casefold() == value for c in note.cards)
        if key == "tag":
            return value in (t.casefold() for t in note.tags)
        if key == "is":
            return _Search._state(note, value)
        field_value = next(
            (v for k, v in note.fields.items() if k.casefold() == key), None
        )
        return (
            field_value is not None and value.replace("*", "") in field_value.casefold()
        )

    @staticmethod
    def _state(note: _Note, value: str) -> bool:
        if value == "due":
            return any(
                c.due_in_days is not None and c.due_in_days <= 0 for c in note.cards
            )
        if value == "new":
            return any(c.state == "new" for c in note.cards)
        if value == "suspended":
            return any(c.suspended for c in note.cards)
        return False
