"""The quick asks a sample ships (:class:`SampleQuickAsks`, ADR-146, pure).

``"quick_asks": [{"id": "synonyms", "name": {"en": "…", "vi": "…"}, "text": "… {{Synonyms}} …",
"cards": ["word2mean"]}]``: questions about the card on screen, offered in the Assistant's panel on
the sample's note type, or on the ``cards`` it names; ``"remember": false`` for one whose answer is
not shown again (a quiz). An install adds each once
(:class:`~omnia.core.intelligence.assistant.answering.quick_asks.QuickAskBook`): from then on it is
the learner's, whatever a later version says.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from typing import Any, ClassVar

from omnia.core.intelligence.assistant.answering.quick_asks import (
    SELECTION,
    AskScope,
    QuickAsk,
    QuickAskBook,
)
from omnia.core.language.i18n import Text
from omnia.plugins.samples.library.catalog.validation import ManifestError


class SampleQuickAsks:
    """Reads the manifest's ``quick_asks``, and checks what they name (module docstring)."""

    _ID: ClassVar[re.Pattern[str]] = re.compile(r"^[a-z][a-z0-9_]{0,62}$")

    @classmethod
    def from_value(cls, value: Any) -> tuple[QuickAsk, ...]:
        """The asks ``value`` declares (None: none).

        Raises:
            ManifestError: It is not a list of asks, or two share an id.
        """
        if value is None:
            return ()
        if not isinstance(value, list):
            raise ManifestError("'quick_asks' must be a list of objects")
        asks = tuple(cls._one(item) for item in value)
        if len({ask.id for ask in asks}) != len(asks):
            raise ManifestError("'quick_asks' uses an id twice")
        return asks

    @classmethod
    def _one(cls, item: Any) -> QuickAsk:
        raw = item if isinstance(item, Mapping) else {}
        ask_id, name, text = raw.get("id"), raw.get("name"), raw.get("text")
        if not isinstance(ask_id, str) or not cls._ID.match(ask_id):
            raise ManifestError(f"'quick_asks' id {ask_id!r} must be snake_case")
        names = name if isinstance(name, Mapping) else {}
        en, vi = (str(names.get(half) or "").strip() for half in ("en", "vi"))
        if not (en and vi):
            raise ManifestError(f"'quick_asks' {ask_id!r} needs a name in en and vi")
        if (
            not isinstance(text, str)
            or not 0 < len(text.strip()) <= QuickAskBook.TEXT_CHARS
        ):
            raise ManifestError(
                f"'quick_asks' {ask_id!r} needs a question of at most "
                f"{QuickAskBook.TEXT_CHARS} characters"
            )
        cards = raw.get("cards", [])
        if not isinstance(cards, list) or not all(isinstance(c, str) for c in cards):
            raise ManifestError(f"'quick_asks' {ask_id!r}: 'cards' must be names")
        remember = raw.get("remember", True)
        if not isinstance(remember, bool):
            raise ManifestError(f"'quick_asks' {ask_id!r}: 'remember' is true or false")
        return QuickAsk(
            ask_id,
            Text(en, vi),  # i18n: keep (the sample's own words)
            text.strip(),
            where=tuple(AskScope("", "", card) for card in cards),
            remember=remember,
        )

    @staticmethod
    def strays(
        asks: Sequence[QuickAsk], fields: Sequence[str], templates: Sequence[str]
    ) -> Iterator[str]:
        """What ``asks`` name that the note type has not."""
        for ask in asks:
            for name in ask.names:
                if name != SELECTION and name not in fields:
                    yield f"{ask.id}: field {name!r}"
            for scope in ask.where:
                if scope.card not in templates:
                    yield f"{ask.id}: card {scope.card!r}"
