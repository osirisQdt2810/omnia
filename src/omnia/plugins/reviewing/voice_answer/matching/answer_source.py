"""Which fields a spoken answer is compared with, on any card (pure).

Voice Answer reads a card's model answer, transcribes what the learner says, and compares the
two. Which field holds that answer is a setting only a note type, or one card of it, has
(Model answer fields, ``scoped_only``: there is no feature-wide value; the settings resolved
for the card, card > note type), so a resolver is built for one card's settings, and answers in
this order, the first that names a field this note has winning:

1. **The fields the card's note type or card names** (blank, or none set: step 2).
2. **What the card shows**: on a cloze card, the text its deletions hide; otherwise the first
   field its back shows that its front does not, holding text and no picture on this note
   (``Back`` on Basic, ``Front`` on the reversed card). An empty field says nothing to compare
   with, and a picture's field (a diagram, its caption) is not the answer, so the next is taken.
   A card that shows nothing to go by has no model answer.

A card whose settings turn off "Answer by voice" is not answered by voice at all
(:attr:`ModelAnswerResolver.runs`).

The key phrases are what a spoken answer is GRADED on, found the same way: the field the note
type or card names, matched loosely (``KeyPhrases`` finds a field called ``Key Phrases`` or
``key_phrases``); with none named, the note's field named like "key phrases"; else none (the
card is heard and shown, and graded only as a short answer). A note type that picks "None"
(:data:`NO_KEY_PHRASES`) has none, whatever its fields are named. The language, the mode and
"Reduce words to their stem" are the settings' too.

A field a note type does not have never stops the answer's search: it is skipped, and the next
step answers. Nothing here writes a setting.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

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

#: The name a key phrases field is detected by when none is named (compared loosely).
KEY_PHRASES_NAME = "KeyPhrases"
#: The key phrases field a note type picks to have none ("None"): braces are never in a field's
#: name, so no note's field is taken for it.
NO_KEY_PHRASES = "{none}"
#: How a recording starts and stops (``mode``): a press each way, or hands-free.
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
    """The model answer, key phrases and language of a card, for the settings it reads.

    Args:
        settings: Voice Answer's settings as resolved for one card (or note type).
    """

    def __init__(self, settings: VoiceAnswerSettings) -> None:
        self._runs = settings.answer_by_voice is not False
        self._answer_fields = parse_field_list(str(settings.answer_fields or ""))
        self._phrases_field = str(settings.key_phrases_field or "").strip()
        self._stem = settings.stem is not False
        self._language = str(settings.language or "").strip()
        self._mode = str(settings.mode)

    @property
    def runs(self) -> bool:
        """Whether Voice Answer answers the card at all ("Answer by voice")."""
        return self._runs

    @property
    def language(self) -> str:
        """The language answers on the card are in (``""``: let the provider detect)."""
        return self._language

    @property
    def stems(self) -> bool:
        """Whether the card's words are reduced to their stem."""
        return self._stem

    @property
    def hands_free(self) -> bool:
        """Whether the card listens hands-free: its mode is Auto (an unknown mode is Manual),
        and it is answered by voice at all."""
        return self._runs and self._mode == AUTO

    def answer(self, card: CardView) -> ModelAnswer:
        """What a spoken answer to ``card`` is compared with (see the module docstring).

        Empty on a card Voice Answer does not run on (:attr:`runs`).
        """
        if not self._runs:
            return ModelAnswer()
        phrases_field = self.key_phrases_field(card)
        phrases = (
            split_phrases(card.fields.get(phrases_field, "")) if phrases_field else []
        )
        named = _held(self._answer_fields, card.fields) or None
        if named is None and card.cloze_fields:
            texts = [
                field_text(answer)
                for name in card.cloze_fields
                for answer in cloze_answers(card.fields[name], card.ordinal + 1)
            ]
            return ModelAnswer(
                "\n".join(t for t in texts if t), tuple(phrases), self._stem
            )
        fields = named or self._shown_answer_fields(card)
        return replace(
            AnswerFields(fields, phrases_field).read(card.fields), stem=self._stem
        )

    def key_phrases_field(self, card: CardView) -> str:
        """The field listing ``card``'s key phrases, or ``""`` for none.

        The field the settings name, when the note has it; else the note's field whose name
        reads the same loosely (``Key Phrases`` for ``KeyPhrases``). With none named, the
        note's field named like :data:`KEY_PHRASES_NAME`. A named field the note lacks is no
        key phrases: it is what the card is graded on, so nothing stands in for it; nor is
        "None" (:data:`NO_KEY_PHRASES`).
        """
        if self._phrases_field == NO_KEY_PHRASES:
            return ""
        chosen = self._phrases_field or KEY_PHRASES_NAME
        if chosen in card.fields:
            return chosen
        wanted = _plain(chosen)
        return next((name for name in card.fields if _plain(name) == wanted), "")

    @staticmethod
    def _shown_answer_fields(card: CardView) -> tuple[str, ...]:
        """The first field the back shows and the front does not: text, no picture (step 2)."""
        for name in answer_only_fields(card.front, card.back):
            value = card.fields.get(name, "")
            if field_text(value) and not _PICTURE.search(value):
                return (name,)
        return ()


def _held(names: Sequence[str], fields: Mapping[str, str]) -> tuple[str, ...]:
    """``names`` the note has, in their order."""
    return tuple(name for name in names if name in fields)


def _plain(name: str) -> str:
    """A field name compared loosely: ``Key Phrases`` and ``key_phrases`` read as ``keyphrases``."""
    return _NOT_A_LETTER.sub("", name.casefold())
