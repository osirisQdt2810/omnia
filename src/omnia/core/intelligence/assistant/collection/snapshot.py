"""The collection facts one question is answered with: what the model reads, verbatim.

A :class:`CollectionSnapshot` holds the facts the builder chose (the decks and note types the
question names, the selected deck, the card under review, the features acting on them) and
writes them as the English lines the prompt carries in its ``<collection>`` block. The ``[C]``
source shows :meth:`CollectionSnapshot.text` itself, so the learner reads exactly what the model
read.

Every name, field and card text in it is the LEARNER'S data, and data from the collection may
have been written by anyone (a shared deck): each is written as a JSON string (quoted, escaped),
and one that reads as an instruction to a model is withheld (:func:`quoted`). The whole block is
fenced again by the prompt builder.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.intelligence.assistant.collection.applicability import FeatureFact
from omnia.core.intelligence.assistant.collection.view import (
    CardRow,
    DeckOptions,
    DeckRow,
    NoteTypeRow,
)
from omnia.core.intelligence.assistant.guard.injection import InjectionDetector

#: What stands for a name or a text that reads as an instruction to a model.
WITHHELD = "[withheld: reads like an instruction]"
#: The longest name, and the longest field text, repeated.
NAME_CHARS = 60
FIELD_CHARS = 160

_DETECTOR = InjectionDetector()
_TAG = re.compile(r"<[^>]*>")
_SOUND = re.compile(r"\[sound:[^\]]*\]")
_IMAGE = re.compile(r"<img\b[^>]*>", re.I)


def quoted(text: str, limit: int = NAME_CHARS) -> str:
    """``text`` as a JSON string, cut to ``limit`` characters; withheld when it reads as an
    instruction to a model (an injection hidden in a deck name or a card)."""
    value = " ".join(str(text).split())
    if _DETECTOR.detect(value):
        return json.dumps(WITHHELD)
    if len(value) > limit:
        value = value[: limit - 1] + "…"
    return json.dumps(value, ensure_ascii=False)


def field_text(value: str) -> str:
    """A field's stored value as plain words: markup, sounds and pictures out (never a file)."""
    text = _IMAGE.sub(" (picture) ", str(value))
    text = _SOUND.sub(" (sound) ", text)
    text = html.unescape(_TAG.sub(" ", text))
    return " ".join(text.split())


def steps(minutes: Sequence[float]) -> str:
    """Learning steps as Anki's deck options write them: ``1m 10m 1d``."""
    shown = []
    for step in minutes:
        if step < 60:
            shown.append(f"{step:g}m")
        elif step < 1440:
            shown.append(f"{step / 60:g}h")
        else:
            shown.append(f"{step / 1440:g}d")
    return " ".join(shown) or "none"


def _features(facts: Sequence[FeatureFact]) -> str:
    return "; ".join(
        f"{fact.plugin_id} ({fact.detail})" if fact.detail else fact.plugin_id
        for fact in facts
    )


@dataclass(frozen=True)
class DeckFacts:
    """One deck the question is about (or the selected one), with its options and features."""

    deck: DeckRow
    options: Optional[DeckOptions] = None
    states: Mapping[str, int] = field(default_factory=dict)
    note_types: tuple[str, ...] = ()
    subdecks: tuple[str, ...] = ()
    selected: bool = False
    features: tuple[FeatureFact, ...] = ()

    def summary_line(self) -> str:
        """Its counts: cards, due today, cards by state, note types, subdecks."""
        deck = self.deck
        kind = "filtered deck" if deck.filtered else "deck"
        head = f"Deck {quoted(deck.name)}" + (" (selected)" if self.selected else "")
        line = (
            f"{head}: a {kind}, {deck.cards} cards with its subdecks; {deck.due} due "
            f"today ({deck.new} new, {deck.learning} learning, {deck.review} review)"
        )
        if self.states:
            line += "; cards by state " + ", ".join(
                f"{count} {state}" for state, count in self.states.items()
            )
        if self.note_types:
            line += "; note types " + ", ".join(quoted(n) for n in self.note_types)
        if self.subdecks:
            line += "; subdecks " + ", ".join(quoted(n) for n in self.subdecks)
        return line + "."

    def options_line(self, fsrs: bool) -> str:
        """Its options preset's basics (``""`` for a filtered deck, which has none)."""
        options = self.options
        if options is None or options.filtered:
            return ""
        line = (
            f"Deck {quoted(self.deck.name)} options: preset {quoted(options.preset)}, "
            f"{options.new_per_day} new cards/day, {options.reviews_per_day} "
            f"reviews/day, learning steps {steps(options.learning_steps)}, "
            f"relearning steps {steps(options.relearning_steps)}, maximum interval "
            f"{options.maximum_interval} days"
        )
        if fsrs and options.desired_retention:
            line += f", desired retention {options.desired_retention:.2f}"
        return line + "."

    def features_line(self) -> str:
        """The switched-on features acting on it (``""`` for none)."""
        if not self.features:
            return ""
        return f"Features on deck {quoted(self.deck.name)}: {_features(self.features)}."

    def to_dict(self) -> dict[str, Any]:
        """The same facts, structured (tests, the report)."""
        return {
            "name": self.deck.name,
            "selected": self.selected,
            "filtered": self.deck.filtered,
            "cards": self.deck.cards,
            "today": {
                "new": self.deck.new,
                "learning": self.deck.learning,
                "review": self.deck.review,
            },
            "states": dict(self.states),
            "options": None if self.options is None else _options(self.options),
            "note_types": list(self.note_types),
            "subdecks": list(self.subdecks),
            "features": [_fact(f) for f in self.features],
        }


@dataclass(frozen=True)
class NoteTypeFacts:
    """One note type the question is about, with the features acting on it."""

    note_type: NoteTypeRow
    features: tuple[FeatureFact, ...] = ()

    def shape_line(self) -> str:
        """Its notes, fields and card templates (which ask to type the answer)."""
        row = self.note_type
        templates = ", ".join(
            quoted(t.name)
            + (" (asks to type the answer: {{type:}})" if t.typing else "")
            for t in row.templates
        )
        return (
            f"Note type {quoted(row.name)}: {row.notes} notes"
            f"{', cloze' if row.cloze else ''}; fields "
            + (", ".join(quoted(f) for f in row.fields) or "none")
            + f"; card templates {templates or 'none'}."
        )

    def features_line(self) -> str:
        """The switched-on features acting on it (``""`` for none)."""
        if not self.features:
            return ""
        name = quoted(self.note_type.name)
        return f"Features on note type {name}: {_features(self.features)}."

    def to_dict(self) -> dict[str, Any]:
        """The same facts, structured."""
        row = self.note_type
        return {
            "name": row.name,
            "notes": row.notes,
            "cloze": row.cloze,
            "fields": list(row.fields),
            "templates": [{"name": t.name, "typing": t.typing} for t in row.templates],
            "features": [_fact(f) for f in self.features],
        }


@dataclass(frozen=True)
class CardFacts:
    """The card under review (``card``), or an example note's fields (``fields`` only)."""

    card: Optional[CardRow] = None
    fields: Mapping[str, str] = field(default_factory=dict)
    note_type: str = ""

    def card_line(self) -> str:
        """Where the card under review is and how it is scheduled (``""`` with none)."""
        card = self.card
        if card is None:
            return ""
        return (
            f"Card under review: note type {quoted(card.note_type)}, template "
            f"{quoted(card.template)}, deck {quoted(card.deck)}; {card.state}, "
            f"interval {card.interval_days} days, answered {card.reviews} times, "
            f"forgotten {card.lapses} times."
        )

    def fields_line(self) -> str:
        """Its fields as plain words (``""`` when they were not read)."""
        if not self.fields:
            return ""
        whose = (
            "the card under review"
            if self.card is not None
            else f"an example note of {quoted(self.note_type)}"
        )
        shown = "; ".join(
            f"{quoted(name)}: {quoted(field_text(value), FIELD_CHARS)}"
            for name, value in self.fields.items()
        )
        return f"Fields of {whose}: {shown}."

    def to_dict(self) -> dict[str, Any]:
        """The same facts, structured."""
        card = self.card
        return {
            "card": (
                None
                if card is None
                else {
                    "note_type": card.note_type,
                    "template": card.template,
                    "deck": card.deck,
                    "state": card.state,
                    "interval_days": card.interval_days,
                    "reviews": card.reviews,
                    "lapses": card.lapses,
                }
            ),
            "note_type": self.note_type,
            "fields": {k: field_text(v) for k, v in self.fields.items()},
        }


@dataclass(frozen=True)
class CollectionSnapshot:
    """The facts sent with one question, and the lines they are sent as.

    Attributes:
        lines: Exactly what the ``<collection>`` block carries, in order.
        decks: The decks described (named, or the selected one).
        note_types: The note types described.
        card: The card under review or an example note, when read.
        overview: The decks with the most due today, when the question named none.
        truncated: Some facts were left out to keep the block within its size.
    """

    lines: tuple[str, ...] = ()
    decks: tuple[DeckFacts, ...] = ()
    note_types: tuple[NoteTypeFacts, ...] = ()
    card: Optional[CardFacts] = None
    overview: tuple[DeckRow, ...] = ()
    fsrs: bool = False
    grading_order: tuple[str, ...] = ()
    truncated: bool = False

    def text(self) -> str:
        """The block's text (what the model reads, and the ``[C]`` source shows).

        The facts alone. The block once opened with a line saying what it is ("The learner's
        own Anki collection, read just now…"); a small model copied it as the answer's one
        paragraph, cited ``[C]``, and the support check passed it, since every word of it was
        in the block. What the block is, and that its names are data, the rules say.
        """
        return "\n".join(self.lines)

    def deck_names(self) -> tuple[str, ...]:
        """The decks it describes, for the source's Browse links."""
        return tuple(facts.deck.name for facts in self.decks)

    def acting(self) -> set[str]:
        """The features it says act on the decks and note types it describes."""
        found = {fact.plugin_id for deck in self.decks for fact in deck.features}
        found.update(
            fact.plugin_id for kind in self.note_types for fact in kind.features
        )
        return found

    def to_dict(self) -> dict[str, Any]:
        """Everything it holds, structured (tests and the report; never sent as is)."""
        return {
            "fsrs": self.fsrs,
            "decks": [d.to_dict() for d in self.decks],
            "note_types": [n.to_dict() for n in self.note_types],
            "card": None if self.card is None else self.card.to_dict(),
            "overview": [
                {"name": d.name, "due": d.due, "cards": d.cards} for d in self.overview
            ],
            "grading_order": list(self.grading_order),
            "truncated": self.truncated,
        }


def _options(options: DeckOptions) -> dict[str, Any]:
    return {
        "preset": options.preset,
        "new_per_day": options.new_per_day,
        "reviews_per_day": options.reviews_per_day,
        "learning_steps": list(options.learning_steps),
        "relearning_steps": list(options.relearning_steps),
        "desired_retention": options.desired_retention,
        "maximum_interval": options.maximum_interval,
        "filtered": options.filtered,
    }


def _fact(fact: FeatureFact) -> dict[str, str]:
    return {"id": fact.plugin_id, "detail": fact.detail}
