"""Which fields a spoken answer is compared with, on any note type and card (pure).

Voice Answer reads a card's model answer, transcribes what the learner says, and compares the
two. Which field holds that answer is a question about one note type and card template, so it
is answered in this order, the first that names a field this note has winning:

1. **The card's own setup** (``note_types[<note type>].cards[<card template>]``, or its "All
   cards" setup, set in the settings; ADR-095). Its blank answer fields mean "detect from the
   card", which is what the settings offer it as, so a configured note type skips the older
   global setting below. An entry written before entries had cards reads as "All cards".
2. **The older global setting**, for a note type with no entry, and only when the learner's
   section actually STORES it: anyone who saved Voice Answer's form before keeps what it said,
   wherever the note type has one of those fields.
3. **What the card shows**: on a cloze card, the text its deletions hide; otherwise the first
   field its back shows that its front does not, holding text and no picture on this note
   (``Back`` on Basic, ``Front`` on the reversed card). An empty field says nothing to compare
   with, and a picture's field (a diagram, its caption) is not the answer, so the next is taken.
4. **The older default**, ``Back, Say``, when the card shows nothing to go by.

A note type with an entry runs Voice Answer only on its ticked cards: a card whose template has
no setup there (and no All cards setup) is not answered by voice at all (:meth:`runs_on`).

The key phrases are what a spoken answer is GRADED on, so a ticked card names its field and
nothing stands in for it: a field the note lacks, or "(none)", is no key phrases (the card is
heard and shown, never graded). Only a note type with no entry looks further: the older global
field when stored, else a field whose name reads "key phrases". The language, the mode and
"Reduce words to their stem" are the card's setup's, else the defaults.

A field a note type does not have never stops the answer's search: it is skipped, as it always
was, and the next step answers. Nothing here writes a setting.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import CardSetups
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
#: The key phrases field a card's setup names when it names none (the form's default).
DEFAULT_KEY_PHRASES_FIELD = "KeyPhrases"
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
        template: The card template's name (``""`` when it cannot be read).
    """

    note_type: str
    front: str = ""
    back: str = ""
    fields: Mapping[str, str] = field(default_factory=dict)
    ordinal: int = 0
    template: str = ""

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
        """What a spoken answer to ``card`` is compared with (see the module docstring).

        Empty on a card Voice Answer does not run on (:meth:`runs_on`).
        """
        if not self.runs_on(card.note_type, card.template):
            return ModelAnswer()
        phrases_field = self.key_phrases_field(card)
        phrases = (
            split_phrases(card.fields.get(phrases_field, "")) if phrases_field else []
        )
        stem = self.stems(card.note_type, card.template)
        named = self._named_answer_fields(card)
        if named is None and card.cloze_fields:
            texts = [
                field_text(answer)
                for name in card.cloze_fields
                for answer in cloze_answers(card.fields[name], card.ordinal + 1)
            ]
            return ModelAnswer("\n".join(t for t in texts if t), tuple(phrases), stem)
        fields = named or self._shown_answer_fields(card) or LEGACY_ANSWER_FIELDS
        return replace(AnswerFields(fields, phrases_field).read(card.fields), stem=stem)

    def runs_on(self, note_type: str, template: str = "") -> bool:
        """Whether Voice Answer answers a card of ``note_type`` / ``template`` at all.

        Every card of a note type with no entry; on a note type with one, only a ticked card
        (its template's own setup, or All cards).
        """
        entry = self._entry(note_type)
        return entry is None or CardSetups.of(entry).for_template(template) is not None

    def key_phrases_field(self, card: CardView) -> str:
        """The field listing ``card``'s key phrases, or ``""`` for none.

        A ticked card's own choice, a field the note has or none (no fallback: it is what the
        card is graded on). A note type with no entry: the stored global, else the field whose
        name reads "key phrases".
        """
        if self._entry(card.note_type) is not None:
            setup = self._setup(card.note_type, card.template) or {}
            chosen = setup.get("key_phrases_field", DEFAULT_KEY_PHRASES_FIELD)
            chosen = chosen.strip() if isinstance(chosen, str) else ""
            return chosen if chosen in card.fields else ""
        legacy = self._legacy_phrases
        if legacy is not None and (not legacy or legacy in card.fields):
            return legacy
        return next((name for name in card.fields if _plain(name) == "keyphrases"), "")

    def language_for(self, note_type: str, template: str = "") -> str:
        """The language answers on the card are in: its setup's, else the default."""
        setup = self._setup(note_type, template)
        chosen = setup.get("language") if setup is not None else None
        if isinstance(chosen, str) and chosen.strip():
            return chosen.strip()
        return self._language

    def stems(self, note_type: str, template: str = "") -> bool:
        """Whether the card's words are reduced to their stem: its setup's switch, else on."""
        setup = self._setup(note_type, template)
        chosen = setup.get("stem") if setup is not None else None
        return chosen if isinstance(chosen, bool) else True

    def hands_free(self, note_type: str, template: str = "") -> bool:
        """Whether the card listens hands-free: its setup's mode, else the global.

        A mode this build does not know (a newer build's, or a typo) is no choice at all: a
        blank or unknown setting follows the global mode, and an unknown global mode is Manual.
        A card Voice Answer does not run on never listens.
        """
        if not self.runs_on(note_type, template):
            return False
        setup = self._setup(note_type, template)
        chosen = setup.get("mode") if setup is not None else None
        if chosen in MODES:
            return bool(chosen == AUTO)
        return self._mode == AUTO

    def setup_for(self, note_type: str, template: str = "") -> Mapping[str, Any]:
        """The card's own setup as stored (``{}`` without one): a value read by its owner."""
        return self._setup(note_type, template) or {}

    def hands_free_anywhere(self) -> bool:
        """Whether any card can be answered hands-free (the mode, or one card's setup)."""
        return self._mode == AUTO or any(
            setup.get("mode") == AUTO
            for entry in self._entries.values()
            for setup in CardSetups.of(entry).values()
        )

    # --- the steps ----------------------------------------------------------------------
    def _named_answer_fields(self, card: CardView) -> Optional[tuple[str, ...]]:
        """The answer fields a setting names for ``card`` (steps 1 and 2), or None to detect."""
        if self._entry(card.note_type) is not None:
            setup = self._setup(card.note_type, card.template) or {}
            chosen = setup.get("answer_fields")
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

    def _setup(self, note_type: str, template: str) -> Optional[Mapping[str, Any]]:
        """The card's own setup: its template's, else All cards; None without one."""
        entry = self._entry(note_type)
        if entry is None:
            return None
        return CardSetups.of(entry).for_template(template)


def _held(names: Sequence[str], fields: Mapping[str, str]) -> tuple[str, ...]:
    """``names`` the note has, in their order."""
    return tuple(name for name in names if name in fields)


def _plain(name: str) -> str:
    """A field name compared loosely: ``Key Phrases`` and ``key_phrases`` read as ``keyphrases``."""
    return _NOT_A_LETTER.sub("", name.casefold())
