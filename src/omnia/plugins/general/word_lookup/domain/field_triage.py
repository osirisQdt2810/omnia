"""Which of a note's fields a lookup shows, and which titles the card (:class:`FieldTriage`).

The note type's own field ORDER is the relevance signal — Anki authors put the headword and the
meaning first — so the first non-empty field becomes the title and the rest follow in order,
capped. A field with nothing in it is KEPT but sinks to the bottom, so the cap never spends a
slot on a blank before a field that has something to show (a client needs to SEE a blank field
to offer generating it).
"""

from __future__ import annotations

from omnia.plugins.general.word_lookup.domain.field_text import FieldText
from omnia.plugins.general.word_lookup.domain.lookup_result import (
    DEFAULT_MAX_CHARS,
    LookupField,
)

#: Share of a ``max_fields`` budget kept for blanks when a note type has both, rounded DOWN.
#: One in four, so a budget of eight seats two blanks and a budget of three seats none: below
#: four there is no room to spend without the panel losing something it can actually show.
_BLANK_SHARE = 4


class FieldTriage:
    """Chooses a card's title and the fields worth showing, from its fields in note-type order."""

    @staticmethod
    def triage(
        ordered_fields: list[tuple[str, str]],
        *,
        word: str = "",
        max_fields: int = 8,
        max_chars: int = DEFAULT_MAX_CHARS,
        hidden: tuple[str, ...] = (),
        only: tuple[str, ...] = (),
    ) -> tuple[str, list[LookupField]]:
        """Choose the title and the fields worth showing, from a note's fields IN NOTE-TYPE ORDER.

        Order is the relevance signal (see the module docstring), with two corrections learned from
        real collections:

        * the title is the field whose text IS the looked-up ``word`` when one exists — a note type
          whose first field is bookkeeping (a "Note ID") would otherwise be titled with a UUID;
        * a field that is only an identifier (bare number, UUID, hex blob) can never become the
          title, detected by shape so no field name is hardcoded.

        Everything else follows the note type's authored order until ``max_fields`` is reached, and
        a field that is empty after cleaning sinks to the bottom of that list (see
        :meth:`_display_order`) — which is what keeps a 35-field note type readable while still
        showing the blanks a client can offer to generate.

        Args:
            ordered_fields: ``(field_name, raw_value)`` pairs in the note type's own field order.
            word: The looked-up word; when a field's text matches it, that field titles the card.
            max_fields: How many fields to keep after the title.
            max_chars: Per-field truncation budget for long prose.
            hidden: Field names (case-insensitive) the user chose never to show. This one IS a
                removal: it is the user saying "never show me this", not a ranking rule.
            only: An explicit field order for this note type. When given, ONLY these fields are
                shown and in this order — the automatic pick is bypassed entirely (``max_fields``
                no longer applies, because the list is already the user's deliberate choice).

        Returns:
            ``(title, fields)`` — ``title`` is ``""`` when no field had readable text.
        """
        skip = {name.strip().lower() for name in hidden}
        wanted = [name.strip().lower() for name in only if name and name.strip()]
        needle = word.strip().lower()
        kept = [
            LookupField.from_raw(name, raw, max_chars=max_chars)
            for name, raw in ordered_fields
            if name.strip().lower() not in skip
        ]

        # Title: the field that IS the looked-up word, else the first field carrying real content.
        title_index = -1
        if needle:
            for index, item in enumerate(kept):
                if item.text.strip().lower() == needle:
                    title_index = index
                    break
        if title_index < 0:
            for index, item in enumerate(kept):
                if item.text and not FieldText.looks_like_identifier(item.text):
                    title_index = index
                    break
        if title_index < 0:
            return "", FieldTriage._capped(kept, max_fields)
        title = kept[title_index].text
        rest = [item for index, item in enumerate(kept) if index != title_index]
        if wanted:
            # The explicit list controls the FIELD LIST, not the title — the title is the word
            # itself, already chosen above from every field. Honour the user's order, and never cap
            # it: the list is their deliberate choice, so truncating it would drop what they asked
            # for.
            by_name = {item.name.strip().lower(): item for item in rest}
            return title, [by_name[key] for key in wanted if key in by_name]
        return title, FieldTriage._capped(rest, max_fields)

    @staticmethod
    def _display_order(fields: list[LookupField]) -> list[LookupField]:
        """Order fields for display: content first, then bookkeeping, then blank slots.

        A stable sort, so the note type's authored order survives inside each group. Two demotions,
        neither of them a removal — nothing is ever silently withheld:

        * an identifier-only field (bare number, UUID, hex blob) is bookkeeping noise;
        * an EMPTY field is a slot to generate into, which matters less than a field that already
          has something to show.
        """
        return sorted(
            fields,
            key=lambda item: (
                item.is_empty,
                FieldText.looks_like_identifier(item.text),
            ),
        )

    @staticmethod
    def _capped(fields: list[LookupField], max_fields: int) -> list[LookupField]:
        """Apply ``max_fields`` while keeping room for the blanks.

        Sinking blanks and then truncating is right until the note type is wide: a 35-field type
        with ten filled fields and a budget of eight returns eight filled ones and NO blanks — so
        the field somebody opened the panel to generate is invisible, on exactly the note types
        this was built for. A quarter of the budget is reserved for blanks whenever there are both
        kinds AND the budget can spare it. Rounded down, so a budget under four reserves nothing —
        there, every seat still goes to a field with something in it.
        """
        ordered = FieldTriage._display_order(fields)
        if len(ordered) <= max_fields:
            return ordered
        filled = [item for item in ordered if not item.is_empty]
        blanks = [item for item in ordered if item.is_empty]
        if not filled or not blanks:
            return ordered[:max_fields]
        reserved = min(len(blanks), max_fields // _BLANK_SHARE)
        if not reserved:
            return ordered[:max_fields]
        return filled[: max_fields - reserved] + blanks[:reserved]
