"""The Anki search a lookup runs (:class:`LookupQuery`)."""

from __future__ import annotations

import re

from omnia.core.language.notes.word_forms import word_variants, words_boundary_pattern

# Anki search syntax characters that must be escaped inside a quoted term.
_SEARCH_ESCAPE_RE = re.compile(r'(["\\*_])')


class LookupQuery:
    """Builds the search string for a word, scoped to the note types and fields a profile names."""

    @staticmethod
    def escape(term: str) -> str:
        """Escape ``term`` for use inside a quoted Anki search phrase.

        Anki treats ``"``, ``*``, ``_`` and ``\\`` as syntax; a word containing them would either
        break the query or silently widen it (``_`` is a single-character wildcard).

        Args:
            term: The raw user text to search for.

        Returns:
            The escaped term, safe to wrap in double quotes.
        """
        return _SEARCH_ESCAPE_RE.sub(r"\\\1", term.strip())

    @staticmethod
    def build(
        word: str,
        note_types: list[str] | tuple[str, ...] = (),
        search_fields: dict[str, list[str]] | None = None,
        match_word_forms: bool = True,
    ) -> str:
        """Build the Anki search string for ``word``, scoped to ``note_types`` and their fields.

        Each note type becomes one OR-ed clause. A note type with configured ``search_fields`` is
        matched only inside those fields, and the term must appear there as a WHOLE WORD
        (``note:"T" ("F1:re:…" OR "F2:re:…")``) — so "port" finds "port" and "port of call" but not
        "important" (see :func:`~omnia.core.language.notes.word_forms.word_boundary_pattern`). A note type without configured fields is
        matched across all its fields. With no note types at all, the term is searched
        collection-wide.

        Case is not handled here on purpose: Anki folds case itself, so ``LEVEL``/``Level``/``level``
        are already the same search (verified against a real collection).

        Args:
            word: The word/phrase to look up.
            note_types: Note type names to restrict the search to (empty = search everything).
            search_fields: ``{note type: [field, …]}`` limiting where the term may match.
            match_word_forms: Also match plausible base forms ("loved" finds "love").

        Returns:
            An Anki search string, or ``""`` if ``word`` is blank.
        """
        term = LookupQuery.escape(word)
        if not term:
            return ""
        names = [name.strip() for name in note_types if name and name.strip()]
        if not names:
            return f'"{term}"'
        fields_for = search_fields or {}
        clauses = []
        for name in names:
            scope = f'note:"{LookupQuery.escape(name)}"'
            fields = [f.strip() for f in fields_for.get(name, []) if f and f.strip()]
            if fields:
                # WHOLE-WORD match inside the field (see word_boundary_pattern for why neither exact
                # nor substring is right). The clause is quoted so field names with spaces and
                # parentheses — "Word (part of speech)" — parse correctly.
                terms = word_variants(word) if match_word_forms else (word.strip(),)
                pattern = words_boundary_pattern(terms)
                matches = " OR ".join(f'"{field}:re:{pattern}"' for field in fields)
                clauses.append(f"({scope} ({matches}))")
            else:
                clauses.append(f'({scope} "{term}")')
        return clauses[0] if len(clauses) == 1 else "(" + " OR ".join(clauses) + ")"
