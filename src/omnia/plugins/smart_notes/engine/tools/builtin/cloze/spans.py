"""Which parts of a field's markup are plain text: where a cloze match may start, and the words it skips."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from omnia.plugins.smart_notes.engine.tools.builtin.cloze.params import (
    FORMAT_ANKI,
    FORMAT_ANKI_HINT,
)

if TYPE_CHECKING:

    pass


def is_marked(mask: str) -> bool:
    """Whether ``mask`` emits Anki's ``{{cN::…}}`` markup (rather than bare letters)."""
    return mask in (FORMAT_ANKI, FORMAT_ANKI_HINT)


# What the matcher must treat as OPAQUE: a match may never start, end, or run inside one of
# these. HTML tags and Anki's media/AV references are not words; an HTML entity would otherwise
# read as the word "nbsp"; and an EXISTING cloze must be left alone rather than nested inside a
# new one (re-running the tool on an already-clozed field is then a no-op for those spans).
OPAQUE_RE = re.compile(
    r"<[^>]*>"
    r"|\[sound:[^\]]*\]"
    r"|\[/?anki:[^\]]*\]"
    r"|&(?:#\d+|#x[0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]*);"
    r"|\{\{c\d+::.*?\}\}",
    re.IGNORECASE | re.DOTALL,
)


# Tags that END a run of text. An INLINE tag is transparent in the projection below, so
# `<b>run</b>ning` reads as one word and `run` does not match a fragment of it. A BLOCK tag has
# to be a barrier instead, or the same transparency glues two separate words together:
# `<div>the cat</div><div>another cat</div>` read as "...the catanother cat...", the boundary
# `\bcat\b` needs vanished, and the first occurrence was silently left unmasked.
#
# The list is HTML's own block-level set plus the flow containers Anki's editor emits, and the
# question to ask of a candidate is only ever "does a browser start a new line at it?" — not
# whether it is common in a note. Anything left out is merely transparent, which is the safe
# default for the tags that matter here (`b`, `i`, `u`, `span`, `ruby`, `font`): a word wrapped
# in one still reads as that word. `option`, `caption` and `legend` are absent for that reason
# — they cannot occur in a field this tool rewrites without the table or form that carries
# them, whose own tags are here.
_BLOCK_TAGS = frozenset(
    [
        "br",
        "div",
        "p",
        "hr",
        "li",
        "ul",
        "ol",
        "dl",
        "dt",
        "dd",
        "table",
        "thead",
        "tbody",
        "tfoot",
        "tr",
        "td",
        "th",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "section",
        "article",
        "aside",
        "nav",
        "header",
        "footer",
        "main",
        "blockquote",
        "pre",
        "figure",
        "figcaption",
        "form",
        "fieldset",
        "address",
        "details",
        "summary",
    ]
)


_TAG_NAME_RE = re.compile(r"^</?\s*([a-zA-Z][a-zA-Z0-9]*)")


def is_block_tag(markup: str) -> bool:
    """Whether an HTML tag ends the run of text around it."""
    found = _TAG_NAME_RE.match(markup)
    return bool(found) and found.group(1).lower() in _BLOCK_TAGS


# Word-ish runs used to harvest the sentence's own tokens for the inverse de-inflection.
TOKEN_RE = re.compile(r"\w+")


# Function words that must never be clozed just because they happen to be a SPECULATIVE stem of
# the headword. Stripping "es" turns "toes" into "to" and "ones" into "on" — legitimate guesses
# for widening an Anki search, ruinous when compiled into a rewrite: the tool would hide every
# "to" in the sentence and stop the chain, so `ai` never gets to correct it.
#
# Length alone cannot separate these ("goes" -> "go" is the same shape as "toes" -> "to"), so
# the distinction has to be lexical. The list is deliberately tiny — only words no vocabulary
# deck studies on their own — and it never filters the headword itself: if the user's word field
# really is "to", "to" is still clozed.
FUNCTION_WORDS = frozenset(
    [
        "a",
        "an",
        "the",
        "and",
        "or",
        "but",
        "if",
        "of",
        "to",
        "in",
        "on",
        "at",
        "by",
        "for",
        "with",
        "from",
        "as",
        "is",
        "am",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "he",
        "she",
        "we",
        "they",
        "you",
        "i",
        "me",
        "my",
        "his",
        "her",
        "our",
        "your",
        "their",
        "them",
        "us",
        "him",
        "do",
        "does",
        "did",
        "so",
        "no",
        "not",
        "up",
        "out",
        "off",
        "over",
        "under",
        "then",
        "than",
        "there",
        "here",
        "when",
        "where",
        "who",
        "whom",
        "which",
    ]
)


def plain_spans(value: str) -> list[tuple[int, int]]:
    """Return the ``(start, end)`` offsets of ``value``'s plain-text runs, in order.

    The complement of :data:`OPAQUE_RE`: everything that is NOT markup, a media reference, an
    entity or an existing cloze. Matching span-by-span (rather than on a stripped copy plus an
    offset map) is what guarantees both halves of the contract at once — offsets are already the
    original value's, and a match can never span markup because the spans stop at it.

    Args:
        value: The raw field value.

    Returns:
        Non-empty ``(start, end)`` pairs into ``value``.
    """
    spans: list[tuple[int, int]] = []
    cursor = 0
    for match in OPAQUE_RE.finditer(value):
        if match.start() > cursor:
            spans.append((cursor, match.start()))
        cursor = match.end()
    if cursor < len(value):
        spans.append((cursor, len(value)))
    return spans
