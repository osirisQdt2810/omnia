"""What a lookup searches for (:class:`LookupQuery`, :class:`LookupScope`).

Pure: no ``aqt``/``anki`` import. This module decides WHAT is searched — the word, the note types,
the fields and the whole-word pattern; the collection reader has Anki write it as a search
(``SearchNode``), so the selection and the note-type names are escaped by Anki itself.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from omnia.core.language.notes.word_forms import word_variants, words_boundary_pattern

#: What Anki escapes in a field name: a backslash, and its two wildcards (``"`` and ``:`` never
#: occur, Anki strips them from field names).
_FIELD_NAME_SYNTAX = re.compile(r"([\\*_])")


@dataclass(frozen=True)
class LookupScope:
    """One note type a lookup searches, limited to ``fields`` (none: every field of it)."""

    note_type: str
    fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class LookupQuery:
    """The word a lookup searches for, the note types it is limited to, and how a field holds it.

    ``word`` is the selection as the learner made it (trimmed), NOT escaped: whoever writes the
    search escapes it. ``scopes`` is empty for a collection-wide search. ``pattern`` is the
    whole-word regex a field-limited scope matches, ``""`` when no scope names a field.
    """

    word: str
    scopes: tuple[LookupScope, ...] = ()
    pattern: str = ""

    @classmethod
    def build(
        cls,
        word: str,
        note_types: list[str] | tuple[str, ...] = (),
        search_fields: dict[str, list[str]] | None = None,
        match_word_forms: bool = True,
    ) -> Optional[LookupQuery]:
        """What to search for ``word``, limited to ``note_types`` and their fields.

        Each note type is one scope, the scopes OR-ed together. A note type with configured
        ``search_fields`` is matched only inside those fields, and the word must appear there as
        a WHOLE WORD — so "port" finds "port" and "port of call" but not "important" (see
        :func:`~omnia.core.language.notes.word_forms.word_boundary_pattern`). A note type
        without configured fields is matched across all its fields. With no note types at all,
        the word is searched collection-wide.

        Case is not handled here on purpose: Anki folds case itself, so ``LEVEL``/``Level``/
        ``level`` are already the same search (verified against a real collection).

        Args:
            word: The word/phrase to look up.
            note_types: Note type names to restrict the search to (empty = search everything).
            search_fields: ``{note type: [field, …]}`` limiting where the word may match.
            match_word_forms: Also match plausible base forms ("loved" finds "love").

        Returns:
            The query, or ``None`` when ``word`` is blank.
        """
        term = word.strip()
        if not term:
            return None
        fields_for = search_fields or {}
        scopes = tuple(
            LookupScope(
                name,
                tuple(f.strip() for f in fields_for.get(name, []) if f and f.strip()),
            )
            for name in (n.strip() for n in note_types if n and n.strip())
        )
        pattern = ""
        if any(scope.fields for scope in scopes):
            terms = word_variants(term) if match_word_forms else (term,)
            pattern = words_boundary_pattern(terms)
        return cls(term, scopes, pattern)

    def field_clause(self, field: str) -> str:
        """The search for :attr:`pattern` inside ``field``: ``"Field:re:pattern"``.

        The one part of a lookup written here and not by Anki. Anki 25.09 writes a regex
        ``SearchNode`` with its backslashes doubled and reads it back without undoing that, so
        ``\\b`` stops being a word boundary and the search finds nothing (checked against the
        real backend). Inside quotes, Anki's ``re:`` reader takes the regex as it stands but for
        ``\\"``, which it reads as ``"``: so a ``"`` in the selection — the one that broke the
        search with a ``SearchError`` — is written ``\\"``, and nothing else needs escaping
        (``re.escape`` already paired every backslash). The field name is escaped as Anki writes
        one. Quoted, so a name with spaces and parentheses — "Word (part of speech)" — parses.
        """
        name = _FIELD_NAME_SYNTAX.sub(r"\\\1", field)
        pattern = self.pattern.replace('"', '\\"')
        return f'"{name}:re:{pattern}"'
