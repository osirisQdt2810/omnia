"""What a spoken answer is compared against: the model answer and its key phrases (pure).

Both come from the note's own fields (which ones: :mod:`.answer_source`). Field content is
HTML a template renders, so it is reduced to the words a learner would say: tags, ``[sound:]``
references and entities go; ``<br>`` and block ends become line breaks first, so a key-phrase
list written one per line still splits.
"""

from __future__ import annotations

import html
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

#: How a KeyPhrases field separates its items, e.g. ``pay off || in the long run``. Line breaks
#: are accepted too: a field edited by hand in Anki's editor tends to grow one per line.
PHRASE_SEPARATOR = "||"

_CODE = re.compile(r"<(script|style)\b[^>]*>.*?</\1\s*>", re.IGNORECASE | re.DOTALL)
_BREAKS = re.compile(r"<br\s*/?>|</?(?:div|p|li)\b[^>]*>", re.IGNORECASE)
_TAGS = re.compile(r"<[^>]+>")
_SOUND = re.compile(r"\[sound:[^\]]*\]")
_SPACES = re.compile(r"[ \t\r\f\v\xa0]+")


def field_text(value: str) -> str:
    """The readable text of one field's HTML (line breaks kept, everything else flattened)."""
    text = _CODE.sub(" ", value or "")
    text = _SOUND.sub(" ", text)
    text = _BREAKS.sub("\n", text)
    # Inline tags vanish without a space: "<b>pay</b>off" is one word as the learner sees it.
    text = html.unescape(_TAGS.sub("", text))
    lines = (_SPACES.sub(" ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


@dataclass(frozen=True)
class ModelAnswer:
    """The answer a card expects, as text, plus the phrases it should contain.

    Attributes:
        text: The model answer (the answer fields joined), or ``""`` when the note has none.
        key_phrases: The phrases a good answer covers, in the order the note lists them.
        stem: Whether words are reduced to their stem before they are compared (the card's
            "Reduce words to their stem"): on, "resilient" covers "resilience"; off, only the
            word itself does.
    """

    text: str = ""
    key_phrases: tuple[str, ...] = ()
    stem: bool = True

    def is_empty(self) -> bool:
        """Whether there is nothing to check a spoken answer against."""
        return not self.text and not self.key_phrases


@dataclass(frozen=True)
class AnswerFields:
    """Which fields of a note type hold the model answer and the key phrases.

    Attributes:
        answer: Field names whose text, joined, is the model answer (missing ones skipped).
        key_phrases: The field listing the key phrases, or ``""`` for none.
    """

    answer: tuple[str, ...] = ("Back", "Say")
    key_phrases: str = "KeyPhrases"

    def read(self, fields: Mapping[str, str]) -> ModelAnswer:
        """Build the :class:`ModelAnswer` from a note's ``{field name: HTML}``.

        A field named here that the note does not have is skipped, so one setting serves note
        types that have only some of the fields.
        """
        texts = [field_text(fields[name]) for name in self.answer if name in fields]
        phrases = split_phrases(fields.get(self.key_phrases, ""))
        return ModelAnswer("\n".join(text for text in texts if text), tuple(phrases))


def split_phrases(value: str) -> list[str]:
    """Split a KeyPhrases field into its phrases (``||`` or one per line), de-duplicated."""
    seen: set[str] = set()
    phrases: list[str] = []
    for line in field_text(value).splitlines():
        for part in line.split(PHRASE_SEPARATOR):
            phrase = part.strip(" \t-•;,")
            if phrase and phrase.casefold() not in seen:
                seen.add(phrase.casefold())
                phrases.append(phrase)
    return phrases


def parse_field_list(value: str | Sequence[str]) -> tuple[str, ...]:
    """Read a field list as typed in settings (``"Back, Say"``) into names."""
    items = value.split(",") if isinstance(value, str) else list(value)
    return tuple(name.strip() for name in items if name and name.strip())
