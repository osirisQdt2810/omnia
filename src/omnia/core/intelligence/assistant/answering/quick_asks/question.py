"""One saved question about the card on screen (:class:`QuickAsk`).

Its words may name the note's fields, ``{{Synonyms}}``, and what the learner selected on the card,
``{{Selection}}`` (which wins over a field of that name). :meth:`QuickAsk.expand` puts them in: a
field as plain words, no picture or sound; an empty one reads "(empty)"; one that reads as an
instruction to a model is withheld, as it is wherever a note is sent. The scope guard reads the
words as saved, never the expanded ones (:class:`~...collection.CardQuestion`).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.assistant.collection.card_on_screen import CardOnScreen
from omnia.core.intelligence.assistant.collection.snapshot import (
    WITHHELD,
    field_text,
)
from omnia.core.intelligence.assistant.guard.injection import InjectionDetector
from omnia.core.language.i18n import Text

#: The placeholder of what the learner selected on the card.
SELECTION = "Selection"
#: What an empty field reads as.
EMPTY = "(empty)"

_PLACEHOLDER = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
#: What :func:`field_text` writes for a file: nothing a question is about.
_MEDIA = re.compile(r"\((?:picture|sound)\)")
_DETECTOR = InjectionDetector()


@dataclass(frozen=True)
class AskScope:
    """Cards an ask is offered on: a note type's, or one card template's of it.

    Attributes:
        note_type_id: The note type's id, as text (it survives a rename).
        name: The note type's name when it was chosen. Matched only when there is no id: a
            sample installed again gives its asks the new id (:meth:`~.book.QuickAskBook.rebind`).
        card: The card template's name (``""``: every card of the note type).
    """

    note_type_id: str
    name: str
    card: str = ""

    def covers(self, card: CardOnScreen) -> bool:
        """Whether ``card`` is one of its cards."""
        if self.note_type_id:
            same = self.note_type_id == card.note_type_id
        else:
            same = self.name == card.note_type
        return same and self.card in ("", card.template)

    def to_value(self) -> dict[str, str]:
        """As stored."""
        return {
            "note_type_id": self.note_type_id,
            "name": self.name,
            "card": self.card,
        }

    @classmethod
    def from_value(cls, raw: object) -> Optional[AskScope]:
        """Read back from :meth:`to_value`'s; None when it names no note type."""
        if not isinstance(raw, Mapping):
            return None
        found = cls(*(str(raw.get(k) or "") for k in ("note_type_id", "name", "card")))
        return found if found.note_type_id or found.name else None


@dataclass(frozen=True)
class QuickAsk:
    """One saved question (see the module docstring).

    Attributes:
        id: Its id: what a chip, a shortcut and the merge of an edit go by.
        name: What its chip says; a shipped one's is an EN/VI pair.
        text: The question, with its placeholders.
        shortcut: The key that asks it at once in the reviewer (``""``: none).
        where: The cards it is offered on (none: every card).
        remember: Whether its answer about a card is kept and shown again (a quiz asks anew).
    """

    #: The most of a field a question holds (a longer one is named, and read in the card sent
    #: beside it), and of a selection (characters).
    FIELD_CHARS: ClassVar[int] = 1500
    SELECTION_CHARS: ClassVar[int] = 500

    id: str
    name: str
    text: str
    shortcut: str = ""
    where: tuple[AskScope, ...] = ()
    remember: bool = True

    @property
    def names(self) -> tuple[str, ...]:
        """What its placeholders name, each once, in order."""
        return tuple(dict.fromkeys(_PLACEHOLDER.findall(self.text)))

    @property
    def needs_selection(self) -> bool:
        """Whether it asks about something selected on the card."""
        return SELECTION in self.names

    def applies_to(self, card: CardOnScreen) -> bool:
        """Whether it is offered on ``card``."""
        return not self.where or any(scope.covers(card) for scope in self.where)

    def problem(self, card: CardOnScreen, selection: str = "") -> Text:
        """Why it cannot be asked about ``card`` now (an empty pair: it can)."""
        for name in self.names:
            if name != SELECTION and name not in card.fields:
                return Text(
                    "This note type has no field “{field}”.",
                    "Note type này không có field “{field}”.",
                ).format(field=name)
        if self.needs_selection and not selection.strip():
            return Text(
                "Select a word on the card first.",
                "Hãy bôi chọn một từ trên thẻ trước.",
            )
        return Text("", "")  # i18n: keep (nothing to say)

    def expand(self, card: CardOnScreen, selection: str = "") -> str:
        """Its words with the fields of ``card`` and ``selection`` in them."""

        def one(match: re.Match[str]) -> str:
            name = match.group(1)
            if name == SELECTION:
                return self._screened(selection)[: self.SELECTION_CHARS]
            words = self._screened(card.fields.get(name, ""))
            if len(words) > self.FIELD_CHARS:
                # The card is sent beside the question: a long field is not sent twice.
                return f"(the note's field “{name}”)"
            return words

        return _PLACEHOLDER.sub(one, self.text)

    @staticmethod
    def _screened(value: str) -> str:
        words = " ".join(_MEDIA.sub(" ", field_text(value)).split())
        if not words:
            return EMPTY
        return WITHHELD if _DETECTOR.detect(words) else words

    def to_value(self) -> dict[str, Any]:
        """As stored (a name that is a pair, as both its halves)."""
        name = self.name
        vi = name.vi if isinstance(name, Text) else ""
        paired = vi and vi != str(name)
        return {
            "id": self.id,
            "name": {"en": str(name), "vi": vi} if paired else str(name),
            "text": self.text,
            "shortcut": self.shortcut,
            "where": [scope.to_value() for scope in self.where],
            "remember": self.remember,
        }

    @classmethod
    def from_value(cls, raw: object) -> Optional[QuickAsk]:
        """Read back from :meth:`to_value`'s; None when it is not one."""
        if not isinstance(raw, Mapping):
            return None
        ask_id, text = raw.get("id"), raw.get("text")
        name = raw.get("name")
        if isinstance(name, Mapping):
            english = str(name.get("en") or "")
            name = Text(english, str(name.get("vi") or english))  # i18n: keep
        if not (
            isinstance(ask_id, str)
            and ask_id
            and isinstance(name, str)
            and isinstance(text, str)
            and text.strip()
        ):
            return None
        where = raw.get("where")
        scopes = [
            AskScope.from_value(item)
            for item in (where if isinstance(where, list) else ())
        ]
        return cls(
            ask_id,
            name,
            text,
            str(raw.get("shortcut") or ""),
            tuple(scope for scope in scopes if scope is not None),
            raw.get("remember") is not False,
        )
