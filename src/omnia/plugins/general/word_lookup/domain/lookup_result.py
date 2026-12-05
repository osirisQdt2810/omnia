"""What one lookup answers: the fields worth showing, the cards they belong to, the result."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dataclass_field

from omnia.plugins.general.word_lookup.domain.field_text import KIND_TEXT, FieldText

# Per-field truncation budget for long prose. One constant because two paths must agree: the
# lookup's triage and the read-back after a regeneration render the same field in the same
# panel, and a field that changed length on regeneration would look like a different field.
DEFAULT_MAX_CHARS = 320


@dataclass(frozen=True)
class LookupField:
    """One field worth showing: its label, cleaned text, and any media it referenced."""

    name: str
    text: str
    kind: str = KIND_TEXT
    audio: tuple[str, ...] = ()
    images: tuple[str, ...] = ()

    @property
    def is_empty(self) -> bool:
        """Whether the field shows nothing at all: no text, no audio, no image.

        Empty fields used to be dropped. They are kept now because a field a client cannot see
        is a field the user cannot ask to have generated — and a never-filled field is exactly
        the one worth generating. This flag is what lets a client render it as a blank slot
        instead of pretending the note type does not have it.
        """
        return not (self.text or self.audio or self.images)

    @classmethod
    def from_raw(
        cls, name: str, raw: str, *, max_chars: int = DEFAULT_MAX_CHARS
    ) -> LookupField:
        """Build a field from a note's RAW value (Anki HTML, ``[sound:…]``, cloze markup).

        The one cleaning path: both the lookup's triage and the read-back after a regeneration
        go through here, so a field looks the same to a client after it was generated as it did
        before.

        Args:
            name: The field's name, as the note type spells it.
            raw: The stored field value, markup and all.
            max_chars: Truncation budget for the cleaned text.
        """
        audio, images = FieldText.media(raw)
        text = FieldText.strip_html(raw)
        return cls(
            name=name,
            text=text[:max_chars],
            kind=FieldText.kind(text, audio, images),
            audio=audio,
            images=images,
        )


@dataclass(frozen=True)
class LookupCard:
    """A search hit, flattened into exactly what a UI needs to render it."""

    note_id: int
    note_type: str
    deck: str
    title: str
    fields: tuple[LookupField, ...] = ()
    tags: tuple[str, ...] = ()
    state: str = "new"
    interval_days: int = 0
    reps: int = 0
    lapses: int = 0


@dataclass
class LookupResult:
    """The whole answer to one lookup: the hits plus why there might be none."""

    word: str
    cards: list[LookupCard] = dataclass_field(default_factory=list)
    truncated: bool = False

    @property
    def found(self) -> bool:
        """Whether anything matched."""
        return bool(self.cards)
