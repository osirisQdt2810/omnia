"""Reading a synonym / antonym list into its words (:class:`RelationList`).

Pure: no ``aqt``/``anki`` import.

A relation list is an HTML list, one word per ``<li>``, each item written as

    word (US IPA) (Vietnamese gloss): one short English explanation

for example ``<li>scared (skɛrd) (sợ hãi): more informal</li>``. Every part after the word may
be missing: ``scared``, ``scared (skɛrd)``, ``scared (sợ hãi): more informal`` and
``scared: more informal`` all read as the word *scared*. A lone ``(…)`` is the gloss when it
holds a Vietnamese letter, and the IPA otherwise.

Every reader of these lists uses this one parser — the relation picker that fills the ≈ / ≠
words, the audio pack that voices every word, and the sanitiser that cleans a new list — so
they all agree on what a list's words are.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Optional

_ITEM_RE = re.compile(r"<li\b[^>]*>(.*?)</li>", re.IGNORECASE | re.DOTALL)
_TAG_RE = re.compile(r"<!--.*?-->|<[^>]+>", re.DOTALL)
_PAREN_RE = re.compile(r"\(([^()]*)\)")
# Letters Vietnamese writes and US IPA never does: the tone and vowel marks, and đ.
_VIETNAMESE_RE = re.compile(
    "[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RelationItem:
    """One ``<li>`` of a relation list, split into its parts ("" for a part it lacks).

    Attributes:
        html: The whole ``<li>…</li>`` as written.
        text: Its visible text, on one line.
        word: The word (or phrase): the text before the first ``(`` or ``:``.
        ipa: The US IPA, without its parentheses.
        vi: The Vietnamese gloss, without its parentheses.
        explanation: What follows the first ``:`` after the parentheses.
    """

    html: str
    text: str
    word: str
    ipa: str = ""
    vi: str = ""
    explanation: str = ""

    @classmethod
    def parse(cls, li_html: str, inner: str) -> RelationItem:
        """The item of one ``<li>`` (``li_html``) whose inner HTML is ``inner``."""
        text = _plain(inner)
        lead, explanation = _split_lead(text)
        word = re.split(r"\s*\(", lead, maxsplit=1)[0].strip()
        parens = [p.strip() for p in _PAREN_RE.findall(lead[len(word) :])]
        ipa = vi = ""
        if len(parens) >= 2:
            ipa, vi = parens[0], parens[-1]
        elif parens and _VIETNAMESE_RE.search(parens[0]):
            vi = parens[0]
        elif parens:
            ipa = parens[0]
        return cls(li_html, text, word, ipa, vi, explanation)


class RelationList:
    """The items of one relation list value (HTML); a value with no ``<li>`` has none.

    Args:
        value: A field's value, normally ``<ul><li>…</li>…</ul>``.
    """

    def __init__(self, value: str) -> None:
        self._items = tuple(
            RelationItem.parse(match.group(0), match.group(1))
            for match in _ITEM_RE.finditer(value or "")
            if _plain(match.group(1))
        )

    @property
    def items(self) -> tuple[RelationItem, ...]:
        """Every non-blank item, in the list's order."""
        return self._items

    def words(self) -> list[str]:
        """Each item's word, in order, a word listed twice (in any case) only once."""
        words: list[str] = []
        for item in self._items:
            if item.word and item.word.lower() not in {w.lower() for w in words}:
                words.append(item.word)
        return words

    def find(self, word: str) -> Optional[RelationItem]:
        """The first item whose word is ``word`` (case-insensitive), or None."""
        wanted = word.strip().lower()
        return next((i for i in self._items if i.word.lower() == wanted), None)


def _plain(value: str) -> str:
    """``value``'s visible text on one line (tags and comments out, entities decoded)."""
    text = html.unescape(_TAG_RE.sub(" ", value or "")).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def _split_lead(text: str) -> tuple[str, str]:
    """``text`` split at its first ``:`` outside parentheses: (lead, explanation)."""
    depth = 0
    for index, char in enumerate(text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(depth - 1, 0)
        elif char == ":" and depth == 0:
            return text[:index].strip(), text[index + 1 :].strip()
    return text, ""
