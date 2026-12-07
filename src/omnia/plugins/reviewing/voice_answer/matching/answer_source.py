"""Which fields a spoken answer is compared with, on any note type (pure).

Voice Answer reads a card's model answer, transcribes what the learner says, and compares the
two. Which field holds that answer is a question about one note type, so it is answered in this
order, the first that names a field this note has winning:

1. **The note type's own entry** (``note_types[<note type>]``, set in the settings). Its blank
   answer fields mean "detect from the card", which is what the settings offer it as, so a note
   type in the list skips the older global setting below.
2. **The older global setting**, for a note type with no entry, and only when the learner's
   section actually STORES it: anyone who saved Voice Answer's form before keeps what it said,
   wherever the note type has one of those fields.
3. **What the card shows**: on a cloze card, the text its deletions hide; otherwise the first
   field its back shows that its front does not, holding text and no picture on this note
   (``Back`` on Basic, ``Front`` on the reversed card). An empty field says nothing to compare
   with, and a picture's field (a diagram, its caption) is not the answer, so the next is taken.
4. **The older default**, ``Back, Say``, when the card shows nothing to go by.

The key phrases follow the same idea: the entry's field (an explicit "(none)" means none), else
the older global field when stored, else a field whose name reads "key phrases". The language
is the entry's, else the default one.

A field a note type does not have never stops the search: it is skipped, as it always was, and
the next step answers. Nothing here writes a setting.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.notes.card_template import (
    answer_only_fields,
    cloze_answers,
    cloze_fields,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import (
    AnswerFields,
    ModelAnswer,
    field_text,
    parse_field_list,
    split_phrases,
)

if TYPE_CHECKING:
    # Only the annotation: the domain does not load the plugin's settings model.
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

#: The answer fields Voice Answer always read before it could tell them from the card.
LEGACY_ANSWER_FIELDS = ("Back", "Say")
#: How a recording starts and stops (``mode``, globally and per note type): a press each way,
#: or hands-free.
MANUAL = "manual"
AUTO = "auto"
MODES = (MANUAL, AUTO)
_NOT_A_LETTER = re.compile(r"[^0-9a-z]+")
_PICTURE = re.compile(r"<img\b", re.IGNORECASE)


@dataclass(frozen=True)
class CardView:
    """What the resolver needs of one card: its note type, templates, fields and number.

    Attributes:
        note_type: The note type's name.
        front: The front template's source.
        back: The back template's source.
        fields: ``{field name: HTML}`` of the card's note.
        ordinal: The card's ``ord`` (0 for the first card; cloze ``c1`` is 0).
    """

    note_type: str
    front: str = ""
    back: str = ""
    fields: Mapping[str, str] = field(default_factory=dict)
    ordinal: int = 0

    @property
    def cloze_fields(self) -> list[str]:
        """The fields this card's front deletes from (none on a card that is not a cloze)."""
        return [name for name in cloze_fields(self.front) if name in self.fields]


class ModelAnswerResolver:
    """The model answer, key phrases and language of a card, for one settings snapshot.

    Args:
        settings: Voice Answer's settings. Only read: the entries stay raw tables, so one this
            build cannot read is simply no entry.
    """

    def __init__(self, settings: VoiceAnswerSettings) -> None:
        stored = settings.__fields_set__
        self._entries: Mapping[str, Any] = settings.note_types
        self._legacy_answer: Optional[tuple[str, ...]] = (
            parse_field_list(settings.answer_fields)
            if "answer_fields" in stored
            else None
        )
        self._legacy_phrases: Optional[str] = (
            str(settings.key_phrases_field).strip()
            if "key_phrases_field" in stored
            else None
        )
        self._language = str(settings.language or "").strip()
        self._mode = str(settings.mode)

    def answer(self, card: CardView) -> ModelAnswer:
        """What a spoken answer to ``card`` is compared with (see the module docstring)."""
        phrases_field = self.key_phrases_field(card)
        phrases = (
            split_phrases(card.fields.get(phrases_field, "")) if phrases_field else []
        )
        named = self._named_answer_fields(card)
        if named is None and card.cloze_fields:
            texts = [
                field_text(answer)
                for name in card.cloze_fields
                for answer in cloze_answers(card.fields[name], card.ordinal + 1)
            ]
            return ModelAnswer("\n".join(t for t in texts if t), tuple(phrases))
        fields = named or self._shown_answer_fields(card) or LEGACY_ANSWER_FIELDS
        return AnswerFields(fields, phrases_field).read(card.fields)

    def key_phrases_field(self, card: CardView) -> str:
        """The field listing ``card``'s key phrases, or ``""`` for none."""
        entry = self._entry(card.note_type)
        if entry is not None:
            chosen = entry.get("key_phrases_field")
            if isinstance(chosen, str):
                chosen = chosen.strip()
                if not chosen or chosen in card.fields:
                    return chosen
        elif self._legacy_phrases is not None:
            if not self._legacy_phrases or self._legacy_phrases in card.fields:
                return self._legacy_phrases
        return next((name for name in card.fields if _plain(name) == "keyphrases"), "")

    def language_for(self, note_type: str) -> str:
        """The language answers on ``note_type`` are in: its entry's, else the default."""
        entry = self._entry(note_type)
        chosen = entry.get("language") if entry is not None else None
        if isinstance(chosen, str) and chosen.strip():
            return chosen.strip()
        return self._language

    def hands_free(self, note_type: str) -> bool:
        """Whether ``note_type``'s cards listen hands-free: its entry's mode, else the global.

        A mode this build does not know (a newer build's, or a typo) is no choice at all: a
        blank or unknown entry follows the global mode, and an unknown global mode is Manual.
        """
        entry = self._entry(note_type)
        chosen = entry.get("mode") if entry is not None else None
        if chosen in MODES:
            return bool(chosen == AUTO)
        return self._mode == AUTO

    def hands_free_anywhere(self) -> bool:
        """Whether any card can be answered hands-free (the mode, or one note type's)."""
        return self._mode == AUTO or any(
            isinstance(entry, Mapping) and entry.get("mode") == AUTO
            for entry in self._entries.values()
        )

    # --- the steps ----------------------------------------------------------------------
    def _named_answer_fields(self, card: CardView) -> Optional[tuple[str, ...]]:
        """The answer fields a setting names for ``card`` (steps 1 and 2), or None to detect."""
        entry = self._entry(card.note_type)
        if entry is not None:
            chosen = entry.get("answer_fields")
            named = parse_field_list(chosen) if isinstance(chosen, str) else ()
        else:
            named = self._legacy_answer or ()
        return _held(named, card.fields) or None

    @staticmethod
    def _shown_answer_fields(card: CardView) -> tuple[str, ...]:
        """The first field the back shows and the front does not: text, no picture (step 3)."""
        for name in answer_only_fields(card.front, card.back):
            value = card.fields.get(name, "")
            if field_text(value) and not _PICTURE.search(value):
                return (name,)
        return ()

    def _entry(self, note_type: str) -> Optional[Mapping[str, Any]]:
        entry = self._entries.get(note_type) if note_type else None
        return entry if isinstance(entry, Mapping) else None


def _held(names: Sequence[str], fields: Mapping[str, str]) -> tuple[str, ...]:
    """``names`` the note has, in their order."""
    return tuple(name for name in names if name in fields)


def _plain(name: str) -> str:
    """A field name compared loosely: ``Key Phrases`` and ``key_phrases`` read as ``keyphrases``."""
    return _NOT_A_LETTER.sub("", name.casefold())
