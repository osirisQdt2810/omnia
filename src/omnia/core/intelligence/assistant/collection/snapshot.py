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

Two sections: the facts and their lines, then :class:`SnapshotBuilder`, which gathers them.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.assistant.collection.applicability import (
    FeatureApplicability,
    FeatureFact,
)
from omnia.core.intelligence.assistant.collection.name_resolver import NameResolver
from omnia.core.intelligence.assistant.collection.view import (
    CardRow,
    CollectionView,
    DeckOptions,
    DeckRow,
    NoteTypeRow,
)
from omnia.core.intelligence.assistant.guard.injection import InjectionDetector
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import fold
from omnia.core.plugin import FeatureTarget

# --- The facts and their lines ----------------------------------------------------------------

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


# --- The builder ------------------------------------------------------------------------------
# Builds the collection facts for one question, within a size: targeted first, then an overview.
#
# Two steps, on two threads:
#
# 1. :meth:`SnapshotBuilder.gather`, on Anki's collection thread: the reads. The decks and note
#    types the question names (:class:`~.name_resolver.NameResolver`) — or, when it names no
#    deck, the deck selected in the deck list ("my deck") — and the card under review; for each
#    deck its options, its cards by state, its note types and subdecks; for each note type its
#    fields and templates. When the question names nothing, an
#    overview instead: the decks with the most due today and the note types most in use. A card's
#    field contents are read only when the learner allows them AND the question asks about a
#    card's contents ("this card", "an example", "thẻ này"…).
# 2. :meth:`SnapshotBuilder.compose`, on the answer's worker: which switched-on features act on
#    each deck and note type (:class:`~.applicability.FeatureApplicability`, from config only),
#    and the lines, kept within :attr:`SnapshotBuilder.max_chars`: the most useful facts first
#    (the named decks and note types, the card under review, the features on them), the overview
#    last. A fact that does not fit is left out, and the block says something was.
#
# Pure: no ``aqt``/``anki``; the reads go through a :class:`~.view.CollectionView`.

#: Phrases (folded, lowercase) that ask about what a card holds: only then are fields read.
_CARD_CONTENT = (
    "this card",
    "current card",
    "the card i",
    "my card say",
    "on my card",
    "on the card",
    "on this card",
    "sample card",
    "example card",
    "an example",
    "example note",
    "field content",
    "card content",
    "fields say",
    "field say",
    "the nay",
    "vi du",
    "noi dung",
)
#: What is left at the end of a block that had to leave facts out.
_MORE = "(Some facts were left out to keep this short.)"


@dataclass(frozen=True)
class GatheredDeck:
    """One deck's reads."""

    deck: DeckRow
    options: Optional[DeckOptions]
    states: Mapping[str, int]
    note_types: tuple[str, ...]
    subdecks: tuple[str, ...]
    selected: bool


@dataclass(frozen=True)
class Gathered:
    """Everything read from the collection for one question (plain values, any thread)."""

    fsrs: bool = False
    decks: tuple[GatheredDeck, ...] = ()
    note_types: tuple[NoteTypeRow, ...] = ()
    card: Optional[CardRow] = None
    fields: Mapping[str, str] = field(default_factory=dict)
    fields_of: str = ""
    overview: tuple[DeckRow, ...] = ()
    overview_types: tuple[NoteTypeRow, ...] = ()


class SnapshotBuilder:
    """Gathers and composes the collection facts (see the module docstring).

    Args:
        resolver: Finds the names a question uses.
        applicability: The features acting on a deck or note type.
        max_chars: The most the block's lines may hold, all together.
    """

    MAX_DECKS: ClassVar[int] = 3
    MAX_NOTE_TYPES: ClassVar[int] = 3
    MAX_SUBDECKS: ClassVar[int] = 5
    MAX_FIELDS: ClassVar[int] = 8
    OVERVIEW_DECKS: ClassVar[int] = 5
    OVERVIEW_NOTE_TYPES: ClassVar[int] = 5

    def __init__(
        self,
        resolver: NameResolver,
        applicability: FeatureApplicability,
        *,
        max_chars: int = 2000,
    ) -> None:
        self._resolver = resolver
        self._applicability = applicability
        self.max_chars = max_chars

    @property
    def resolver(self) -> NameResolver:
        """Finds the names a question uses (the scope guard asks it too)."""
        return self._resolver

    # --- 1. the reads (collection thread) -------------------------------------------------
    def gather(
        self, view: CollectionView, question: str, *, include_cards: bool
    ) -> Gathered:
        """Read what ``question`` needs from ``view`` (see the module docstring)."""
        decks = list(view.decks())
        types = {row.name: row for row in view.note_types()}
        named_decks = self._resolver.find(
            question, [d.name for d in decks], limit=self.MAX_DECKS
        )
        named_types = self._resolver.find(
            question, list(types), limit=self.MAX_NOTE_TYPES
        )
        by_name = {d.name: d for d in decks}
        selected = view.selected_deck_id()
        chosen = [by_name[name] for name in named_decks]
        current = next((d for d in decks if d.id == selected), None)
        if current is not None and not chosen:
            # "my deck" with no name is most likely the one selected in the deck list.
            chosen = [current]
        gathered = tuple(self._deck(view, deck, decks, selected) for deck in chosen)
        card = view.current_card()
        described = self._described(named_types, gathered, card, types)
        fields, fields_of = self._fields(
            view, question, include_cards, card, described, gathered
        )
        overview: tuple[DeckRow, ...] = ()
        overview_types: tuple[NoteTypeRow, ...] = ()
        if not named_decks and not named_types:
            overview = tuple(
                sorted(decks, key=lambda d: (-d.due, d.name))[: self.OVERVIEW_DECKS]
            )
            overview_types = tuple(
                sorted(
                    (t for t in types.values() if t.notes),
                    key=lambda t: (-t.notes, t.name),
                )[: self.OVERVIEW_NOTE_TYPES]
            )
        return Gathered(
            fsrs=view.fsrs(),
            decks=gathered,
            note_types=tuple(types[name] for name in described),
            card=card,
            fields=fields,
            fields_of=fields_of,
            overview=overview,
            overview_types=overview_types,
        )

    def _deck(
        self,
        view: CollectionView,
        deck: DeckRow,
        decks: Sequence[DeckRow],
        selected: Optional[int],
    ) -> GatheredDeck:
        ids = [
            d.id
            for d in decks
            if d.name == deck.name or d.name.startswith(deck.name + "::")
        ]
        return GatheredDeck(
            deck=deck,
            options=view.deck_options(deck.id),
            states=view.card_states(ids),
            note_types=tuple(view.deck_note_types(ids))[: self.MAX_NOTE_TYPES],
            subdecks=tuple(d.name for d in decks if d.parent == deck.name)[
                : self.MAX_SUBDECKS
            ],
            selected=deck.id == selected,
        )

    def _described(
        self,
        named: Sequence[str],
        decks: Sequence[GatheredDeck],
        card: Optional[CardRow],
        types: Mapping[str, NoteTypeRow],
    ) -> list[str]:
        """The note types to describe: named ones, the card's, then each deck's main one."""
        wanted = list(named)
        if card is not None:
            wanted.append(card.note_type)
        wanted += [d.note_types[0] for d in decks if d.note_types]
        found = [name for name in dict.fromkeys(wanted) if name in types]
        return found[: self.MAX_NOTE_TYPES]

    def _fields(
        self,
        view: CollectionView,
        question: str,
        include_cards: bool,
        card: Optional[CardRow],
        described: Sequence[str],
        decks: Sequence[GatheredDeck],
    ) -> tuple[Mapping[str, str], str]:
        if not include_cards or not self.asks_card_contents(question):
            return {}, ""
        if card is not None:
            fields = view.note_fields(card.note_id)
            return self._first(fields), card.note_type
        if not described:
            return {}, ""
        deck_id = decks[0].deck.id if decks and not decks[0].deck.filtered else None
        example = view.example_note(described[0], deck_id)
        return (self._first(example) if example else {}), described[0]

    def _first(self, fields: Mapping[str, str]) -> dict[str, str]:
        return dict(list(fields.items())[: self.MAX_FIELDS])

    @staticmethod
    def asks_card_contents(question: str) -> bool:
        """Whether the question asks what a card holds (EN or VI, with or without accents)."""
        text = " ".join(fold(question or "").casefold().split())
        return any(phrase in text for phrase in _CARD_CONTENT)

    # --- 2. the facts and their lines (any thread) ----------------------------------------
    def compose(self, gathered: Gathered) -> CollectionSnapshot:
        """The snapshot: which features act where, and the lines, within the size."""
        decks = tuple(
            DeckFacts(
                deck=d.deck,
                options=d.options,
                states=d.states,
                note_types=d.note_types,
                subdecks=d.subdecks,
                selected=d.selected,
                features=tuple(
                    self._applicability.for_target(
                        FeatureTarget(
                            deck_id=d.deck.id,
                            deck=d.deck.name,
                            deck_note_types=d.note_types,
                        )
                    )
                ),
            )
            for d in gathered.decks
        )
        # A note type lists only the features that act on it in a way of their own: every
        # switched-on feature is already on the deck's line and in the setup.
        types = tuple(
            NoteTypeFacts(
                row,
                tuple(
                    fact
                    for fact in self._applicability.for_target(
                        FeatureTarget(
                            note_type=row.name,
                            typing_templates=row.typing_templates,
                        )
                    )
                    if fact.detail
                ),
            )
            for row in gathered.note_types
        )
        card = None
        if gathered.card is not None or gathered.fields:
            card = CardFacts(gathered.card, gathered.fields, gathered.fields_of)
        acting = {f.plugin_id for deck in decks for f in deck.features}
        acting.update(f.plugin_id for kind in types for f in kind.features)
        order = tuple(
            pid for pid in self._applicability.grading_order() if pid in acting
        )
        ranked = self._ranked(gathered, decks, types, card, order)
        lines, truncated = self._fit(ranked)
        return CollectionSnapshot(
            lines=tuple(lines),
            decks=decks,
            note_types=types,
            card=card,
            overview=gathered.overview,
            fsrs=gathered.fsrs,
            grading_order=order,
            truncated=truncated,
        )

    def _ranked(
        self,
        gathered: Gathered,
        decks: Sequence[DeckFacts],
        types: Sequence[NoteTypeFacts],
        card: Optional[CardFacts],
        order: Sequence[str],
    ) -> list[tuple[int, int, str]]:
        """Every line with its rank (lower is kept first) and its place in the block."""
        ranked: list[tuple[int, str]] = [
            (0, f"Scheduler: FSRS {'on' if gathered.fsrs else 'off (SM-2)'}.")
        ]
        for deck in decks:
            ranked += [
                (1, deck.summary_line()),
                (3, deck.options_line(gathered.fsrs)),
                (2, deck.features_line()),
            ]
        for note_type in types:
            ranked += [(1, note_type.shape_line()), (2, note_type.features_line())]
        if order:
            ranked.append(
                (
                    2,
                    "Graders acting here, the first decides first: "
                    + ", then ".join(order)
                    + ".",
                )
            )
        if card is not None:
            ranked += [(1, card.card_line()), (4, card.fields_line())]
        if gathered.overview:
            ranked.append(
                (
                    5,
                    "Decks with the most due today: "
                    + "; ".join(
                        f"{quoted(d.name)} ({d.due} due: {d.new} new, {d.learning} "
                        f"learning, {d.review} review; {d.cards} cards)"
                        for d in gathered.overview
                    )
                    + ".",
                )
            )
        if gathered.overview_types:
            ranked.append(
                (
                    5,
                    "Note types most in use: "
                    + "; ".join(
                        f"{quoted(t.name)} ({t.notes} notes"
                        + (", asks to type the answer" if t.typing_templates else "")
                        + ")"
                        for t in gathered.overview_types
                    )
                    + ".",
                )
            )
        return [
            (rank, place, line) for place, (rank, line) in enumerate(ranked) if line
        ]

    def _fit(self, ranked: Sequence[tuple[int, int, str]]) -> tuple[list[str], bool]:
        """The lines that fit, most useful first, written back in the block's order."""
        budget = self.max_chars - len(_MORE) - 1
        kept: list[tuple[int, str]] = []
        used = 0
        for _rank, place, line in sorted(ranked):
            if used + len(line) + 1 > budget:
                continue
            kept.append((place, line))
            used += len(line) + 1
        lines = [line for _place, line in sorted(kept)]
        truncated = len(kept) < len(ranked)
        if truncated:
            lines.append(_MORE)
        return lines, truncated
