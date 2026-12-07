"""The JSON a clipper is answered with: cards, fields and regeneration outcomes (:class:`LookupPayloads`)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from omnia.plugins.general.word_lookup.search import LookupCard, LookupField

# Per-field generation states word_lookup adds to the ones smart_notes reports: "there is
# nothing to ask" (no regeneration service at all) and "it knows no rule for this field".
# Wire format: a clipper renders them.
STATE_UNAVAILABLE = "unavailable"
STATE_NO_RULE = "no_rule"


class LookupPayloads:
    """Flattens lookup results into display-ready JSON, so a client never reads Anki's markup."""

    @staticmethod
    def card(card: LookupCard, states: Mapping[str, str]) -> dict[str, Any]:
        """Flatten a :class:`LookupCard` into JSON for the clipper.

        Args:
            card: The hit.
            states: Each field's generation state, by name; a field it does not name reads
                :data:`STATE_UNAVAILABLE`.
        """
        return {
            "note_id": card.note_id,
            "note_type": card.note_type,
            "deck": card.deck,
            "title": card.title,
            "tags": list(card.tags),
            "state": card.state,
            "interval_days": card.interval_days,
            "reps": card.reps,
            "lapses": card.lapses,
            "fields": [
                LookupPayloads.field(f, states.get(f.name, STATE_UNAVAILABLE))
                for f in card.fields
            ],
        }

    @staticmethod
    def field(field: LookupField, state: str) -> dict[str, Any]:
        """One field for the clipper: what it holds, and what could be generated into it."""
        return {
            "name": field.name,
            "text": field.text,
            "kind": field.kind,
            "audio": list(field.audio),
            "images": list(field.images),
            # Kept even when blank (see LookupField.is_empty) — the clipper styles a blank slot
            # differently, and it is the slot most worth generating into.
            "empty": field.is_empty,
            "state": state,
        }

    @staticmethod
    def outcome(outcome: Any, stored: Mapping[str, LookupField]) -> dict[str, Any]:
        """Flatten one smart_notes ``FieldOutcome`` plus the field's stored value into JSON.

        Read defensively off the outcome: it comes from another feature's module, and a lookup
        response is not the place to discover that one attribute was renamed.
        """
        name = str(getattr(outcome, "field", "") or "")
        field = stored.get(name)
        if field is None:
            # Not on the note (renamed or removed between the request and the read-back): fall
            # back to what the generator reported, so the client still sees something.
            field = LookupField.from_raw(name, str(getattr(outcome, "text", "") or ""))
        return {
            "field": name,
            "status": str(getattr(outcome, "status", "") or ""),
            "message": str(getattr(outcome, "message", "") or ""),
            "text": field.text,
            "audio": list(field.audio),
            "images": list(field.images),
        }
