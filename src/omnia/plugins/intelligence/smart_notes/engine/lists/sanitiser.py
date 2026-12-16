"""Cleaning a generated word list after the model wrote it (:class:`ListSanitiser`).

Pure: no ``aqt``/``anki`` import.

A prompt can ask a model never to list the head word, never to repeat itself and never to give
an antonym that is also a synonym; a model still does all three now and then — the head word as
its own first synonym, the head word third in its list, a phrase built on the head word among
its synonyms. Those are rule violations a program can see, so a program removes them, every
time, at no cost: no second request, no judgement.

What the sanitiser removes from a ``<ul><li>…</li></ul>`` list, keeping every other item exactly
as written (its IPA, its markup, its order):

* an item that is the head word, a simple variant of it (an inflection: *scattered* for
  *scatter*), or a phrase containing one as a whole word (*daytime hours* for *daytime*,
  *look up to* for *look up*);
* an item already listed (the same word or a variant of it, in any case);
* an item that is in the EXCLUDED list — the note's synonyms, when the list is its antonyms;
* an item that is a placeholder instead of a word (*No antonyms found*, *N/A*, *none*, *-*);
* an item that is the model's own prose instead of a dictionary item: more than 12 words before
  its ``:``, an opener such as *Wait, …*, *Note: …*, *Let me …*, *Here are …*, or no IPA while
  every other item has one;
* every item past the fifth (:attr:`ListSanitiser.MAX_ITEMS`): a list holds at most 5.

A list of 1 or 2 good items is kept as it is: the prompt asks for 3 to 5, but a word with only
one or two true synonyms has only those.

A row asks for it with ``list_cleanup`` (:class:`~omnia.plugins.intelligence.smart_notes.config.ListCleanup`):
``head_field`` names the head word's field (blank: the note type's base field) and
``exclude_field`` the other list (blank: none) — give the row a dependency on that field, so the
other list is made first.

An item's word is what :class:`~omnia.plugins.intelligence.smart_notes.engine.lists.relations.
RelationList` reads: the text before its first ``(`` or ``:``, so ``calm (kɑm) (bình tĩnh): stays
relaxed`` is *calm*. A value with no list items is returned unchanged, unless all of it is
a placeholder or an item-less list (``<ul>`` and ``</ul>`` with only blank space between, as a
model writes "none"), which comes back empty; a list that loses every item comes back empty too,
which is what "no real synonym / antonym in this sense" looks like.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from omnia.core.language.notes.word_forms import word_variants
from omnia.plugins.intelligence.smart_notes.engine.lists.relations import (
    RelationItem,
    RelationList,
)

_ITEM_RE = re.compile(r"<li\b[^>]*>.*?</li>", re.IGNORECASE | re.DOTALL)
_LIST_RE = re.compile(r"<(ul|ol)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_OPENING_RE = re.compile(r"<[^>]+>")
_TAG_RE = re.compile(r"<!--.*?-->|<[^>]+>", re.DOTALL)
_TOKEN_RE = re.compile(r"[a-z][a-z'-]*")
# What a model writes instead of an empty answer; matched against a whole item (or value).
_PLACEHOLDER_RE = re.compile(
    r"n/?a|none|not applicable|[-\u2013\u2014]+"
    r"|(?:there (?:is|are) )?no (?:[\w-]+ ){0,3}?"
    r"(?:synonyms?|antonyms?|opposites?|equivalents?)\b.*"
)
# How the model's reasoning starts when it leaks into an item (matched at the item's start).
_PROSE_OPENER_RE = re.compile(
    r"(?:wait|i|as an?|let me|let's|here)\b|note\s*:", re.IGNORECASE
)
_PARENS_RE = re.compile(r"\([^()]*\)")
#: More words than this before an item's ``:`` (its parentheses aside) is a sentence, not a word.
_MAX_LEAD_WORDS = 12


@dataclass(frozen=True)
class _Entry:
    """One word or phrase, with the simple variants of each of its words."""

    phrase: str
    tokens: tuple[str, ...]
    forms: frozenset[str]

    @classmethod
    def of(cls, word: str) -> _Entry:
        """The entry of a word or phrase (HTML allowed)."""
        text = html.unescape(_TAG_RE.sub(" ", word or "")).replace("\xa0", " ")
        phrase = re.sub(r"\s+", " ", text).strip().lower()
        tokens = tuple(_TOKEN_RE.findall(phrase))
        forms = frozenset(form for token in tokens for form in word_variants(token))
        return cls(phrase, tokens, forms)

    @property
    def single(self) -> bool:
        """Whether it is one word (not a phrase)."""
        return len(self.tokens) == 1

    def same_as(self, other: _Entry) -> bool:
        """The same word (sharing a simple variant), or the same phrase."""
        if not self.phrase or not other.phrase:
            return False
        if self.single and other.single:
            return bool(self.forms & other.forms)
        return self.phrase == other.phrase

    def contains(self, word: _Entry) -> bool:
        """Whether this entry holds ``word`` as a whole word (a single word: or a variant of it)."""
        if not word.single:
            size = len(word.tokens)
            return bool(size) and any(
                self.tokens[at : at + size] == word.tokens
                for at in range(len(self.tokens) - size + 1)
            )
        return any(set(word_variants(token)) & word.forms for token in self.tokens)


class ListSanitiser:
    """Drops the head word, repeats, excluded words and placeholders, and keeps at most 5.

    Args:
        head: The head word (the note's word, HTML allowed); blank means no head-word rule.
        excluded: Another list's value (HTML) whose words may not appear here; blank for none.
    """

    MAX_ITEMS = 5

    def __init__(self, head: str = "", excluded: str = "") -> None:
        self._head = _Entry.of(head)
        self._excluded = [_Entry.of(i.word) for i in RelationList(excluded).items]

    def clean(self, value: str) -> str:
        """``value`` with the offending items taken out (unchanged when it holds no list)."""
        if not _ITEM_RE.search(value or ""):
            phrase = _Entry.of(value or "").phrase
            if _placeholder(phrase) or (not phrase and _LIST_RE.search(value or "")):
                return ""
            return value
        kept: list[str] = []
        seen: list[_Entry] = []
        items = RelationList(value).items
        for item in items:
            entry = _Entry.of(item.word)
            if not entry.phrase or _is_placeholder_item(item):
                continue
            if _is_prose_item(item, [other for other in items if other is not item]):
                continue
            if self._drops(entry, seen):
                continue
            seen.append(entry)
            kept.append(item.html)
            if len(kept) == self.MAX_ITEMS:
                break
        if not kept:
            return ""
        return _rebuilt(value, kept)

    def _drops(self, entry: _Entry, seen: list[_Entry]) -> bool:
        if self._head.phrase and entry.contains(self._head):
            return True
        if any(entry.same_as(other) for other in self._excluded):
            return True
        return any(entry.same_as(earlier) for earlier in seen)


def _is_placeholder_item(item: RelationItem) -> bool:
    """Whether an item says "nothing here" (``N/A``, ``none (no antonym)``, ``No …: …``)."""
    lead = item.text.split(":", 1)[0]
    return any(_placeholder(text.lower()) for text in (item.text, item.word, lead))


def _is_prose_item(item: RelationItem, others: list[RelationItem]) -> bool:
    """Whether an item is the model's prose (reasoning, a note) rather than a dictionary item.

    An opener alone is not enough for a dictionary-shaped item: *here* is a fair antonym of
    *there*, *wait* of *hurry*, and *as a rule (æz ə ˈrul)* of *usually*; so past *Note:* an
    opener counts only on a phrase with no IPA.
    """
    lead = item.text.split(":", 1)[0]
    if len(_PARENS_RE.sub(" ", lead).split()) > _MAX_LEAD_WORDS:
        return True
    opener = _PROSE_OPENER_RE.match(item.text)
    if opener and "note" in opener.group(0).lower():
        return True
    if opener and not item.ipa and len(item.word.split()) > 1:
        return True
    return not item.ipa and len(others) >= 2 and all(other.ipa for other in others)


def _placeholder(text: str) -> bool:
    """Whether ``text`` (lower case, one line) is a placeholder instead of a word."""
    return bool(_PLACEHOLDER_RE.fullmatch(text.strip().strip(" .!\"'")))


def _rebuilt(value: str, kept: list[str]) -> str:
    """The list in ``value`` holding only ``kept`` items, anything around it untouched."""
    match = _LIST_RE.search(value)
    if match is None:
        return "".join(kept)
    opening = _OPENING_RE.match(match.group(0))
    head = opening.group(0) if opening else f"<{match.group(1)}>"
    closing = f"</{match.group(1)}>"
    return (
        value[: match.start()] + head + "".join(kept) + closing + value[match.end() :]
    )
