"""Read an Anki card template's source: which fields it asks for, shows, or hides as clozes.

A ``{{type:Field}}`` tag is where Anki itself checks recall character by character, so several
places need the same answer to "does this card have a typing box, and for which field?":
the truth-template default (``anki_compat``), Memory Stages' setup check and its answer overlay
(which must not draw a second box). One reader here, so they cannot disagree.

The same reading answers "what is this card's answer?" when nothing says so: the fields the back
shows that the front does not (:func:`answer_only_fields`), or, on a cloze card, the text its
deletions hide (:func:`cloze_fields`, :func:`cloze_answers`).

Pure stdlib, no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re

# One template tag: ``{{Field}}``, ``{{type:Field}}``, ``{{type:cloze:Text}}``, ``{{#Field}}``.
_TAG = re.compile(r"\{\{([^{}]+?)\}\}")
_TYPE = "type"


def type_answer_fields(source: str) -> list[str]:
    """The fields the template's typing boxes ask for, in order (``[]``: no typing box).

    ``{{type:Word}}`` asks for Word; ``{{type:cloze:Text}}`` and ``{{type:nc:Word}}`` ask for the
    last part (the modifiers come first, as in every Anki tag).
    """
    fields = []
    for tag in _TAG.findall(source):
        parts = [part.strip() for part in tag.split(":")]
        if len(parts) > 1 and parts[0] == _TYPE and parts[-1]:
            fields.append(parts[-1])
    return fields


def asks_typing(source: str) -> bool:
    """The template has at least one ``{{type:...}}`` box."""
    return bool(type_answer_fields(source))


#: Fields Anki fills in itself: never a note's own field.
_SPECIAL = frozenset(
    {"FrontSide", "Tags", "Type", "Deck", "Subdeck", "Card", "CardFlag", "CardID"}
)
#: The filters whose tag does not SHOW its field as text: a typing box, a cloze, speech.
_NOT_SHOWN = ("type", "cloze", "tts")
_CLOZE_OPEN = re.compile(r"\{\{c(\d+)::")


def _shown_fields(source: str) -> list[str]:
    """The note fields ``source`` shows as text, in order of first appearance."""
    shown: list[str] = []
    for tag in _TAG.findall(source):
        if tag[:1] in "#^/!":
            continue  # a section marker or a comment shows nothing
        *filters, name = (part.strip() for part in tag.split(":"))
        if any(f.split(" ")[0] in _NOT_SHOWN for f in filters):
            continue
        if name and name not in _SPECIAL and name not in shown:
            shown.append(name)
    return shown


def answer_only_fields(front: str, back: str) -> list[str]:
    """The fields the back template shows that the front does not, in the back's order.

    On a Basic card that is ``Back``; on the reversed card of "Basic (and reversed card)" it is
    ``Front``. ``{{FrontSide}}`` and Anki's own fields, section markers, typing boxes, clozes
    and spoken (``tts``) fields are not counted as shown.
    """
    on_front = set(_shown_fields(front))
    return [name for name in _shown_fields(back) if name not in on_front]


def cloze_fields(source: str) -> list[str]:
    """The fields a template turns into clozes (``{{cloze:Text}}``), in order."""
    fields: list[str] = []
    for tag in _TAG.findall(source):
        parts = [part.strip() for part in tag.split(":")]
        if len(parts) > 1 and "cloze" in parts[:-1] and parts[-1] not in fields:
            fields.append(parts[-1])
    return fields


def cloze_answers(text: str, number: int) -> list[str]:
    """What the deletions numbered ``number`` (``{{c<number>::…}}``) hide, in order.

    A hint (``{{c1::answer::hint}}``) is not part of the answer; a deletion inside another
    (``{{c1::a {{c2::b}}}}``) reads as its own text, so the outer answer is ``a b``.
    """
    found: list[str] = []
    open_: list[tuple[int, list[str]]] = []
    at = 0
    while at < len(text):
        opened = _CLOZE_OPEN.match(text, at)
        if opened:
            open_.append((int(opened.group(1)), []))
            at = opened.end()
            continue
        if open_ and text.startswith("}}", at):
            cloze, pieces = open_.pop()
            answer = "".join(pieces).split("::", 1)[0]
            if cloze == number and answer.strip():
                found.append(answer)
            if open_:
                open_[-1][1].append(answer)
            at += 2
            continue
        if open_:
            open_[-1][1].append(text[at])
        at += 1
    return found
