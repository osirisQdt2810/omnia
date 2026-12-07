"""Finding the word's surface forms in a sentence and wrapping them (:class:`ClozeRewriter`)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Optional

from omnia.core.language.notes.word_forms import (
    UNAMBIGUOUS_IRREGULAR,
    Deinflector,
    word_variants,
    words_boundary_pattern,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze.params import (
    FORMAT_ANKI_HINT,
    FORMAT_DEFAULT,
    FORMAT_LETTERS_FIRST_LAST,
    cloze_format,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze.spans import (
    FUNCTION_WORDS,
    OPAQUE_RE,
    TOKEN_RE,
    is_block_tag,
    is_marked,
    plain_spans,
)

if TYPE_CHECKING:

    pass


# The probe built from the HEADWORD drops the irregular forms whose base is a different word
# ("left" -> "leave", "rose" -> "rise"): resolving those would hide an unrelated word, and this
# tool writes its output back to the note. The SENTENCE's tokens keep the full table, so a
# "leave" card still hides the "left" in its example — the safe direction.
_HEADWORD_DEINFLECTOR = Deinflector(irregular=UNAMBIGUOUS_IRREGULAR)


class ClozeRewriter:
    """Hides every occurrence of one word in a field value, in one chosen format.

    Owns the whole surgery for one (word, format) pair: which surface forms count as the word,
    where they sit in the ORIGINAL markup, and what each hit becomes. Constructed per run and
    reusable across values, so the caller never has to re-derive the word's forms.
    """

    def __init__(
        self,
        word: str,
        *,
        mask: str = FORMAT_DEFAULT,
        separate_cards: bool = False,
    ) -> None:
        """Build a rewriter for ``word``.

        Args:
            word: The headword to hide (plain text; markup is the caller's problem).
            mask: Which of :data:`FORMATS` to emit; resolved through :func:`cloze_format`, so a
                legacy or unknown value lands on a working format rather than raising.
            separate_cards: Number each occurrence (c1, c2, …) instead of reusing c1. Only the
                Anki formats have cards to number; it is ignored by the letter ones.
        """
        self._word = word.strip()
        self._mask = cloze_format(mask)
        self._separate_cards = separate_cards

    def occurrences(self, value: str) -> list[tuple[int, int, str]]:
        """Return each occurrence of the word in ``value`` as ``(start, end, surface)``.

        Offsets index the ORIGINAL value, markup included, so a caller can cut it up without
        re-deriving anything. Public because
        :mod:`~omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio` needs the same spans
        for a different surgery (replacing them with silence instead of wrapping them): the
        matcher here handles markup projection, the two-way de-inflection and the function-word
        filter, and a second copy of that would drift from this one.

        Args:
            value: The raw sentence field value (markup included).

        Returns:
            The hits in document order; empty when the word does not occur.
        """
        pattern = self._pattern(value, plain_spans(value))
        if pattern is None:
            return []
        return self._matches(value, pattern)

    def rewrite(self, value: str) -> Optional[str]:
        """Return ``value`` with every occurrence of the word clozed, or None when it has none.

        Args:
            value: The raw sentence field value (markup included).

        Returns:
            The rewritten value, or ``None`` when nothing matched (the caller turns that into a
            :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.NotApplicable`, so a chain can
            fall through to the next tool).
        """
        hits = self.occurrences(value)
        if not hits:
            return None
        pieces: list[str] = []
        cursor = 0
        for occurrence, (match_start, match_end, surface) in enumerate(hits, start=1):
            pieces.append(value[cursor:match_start])
            pieces.append(self._wrap(surface, occurrence))
            cursor = match_end
        pieces.append(value[cursor:])
        return "".join(pieces)

    def _matches(
        self, value: str, pattern: re.Pattern[str]
    ) -> list[tuple[int, int, str]]:
        """Return each whole-word hit as ``(start, end, surface)`` offsets into ``value``.

        Matching happens on a PROJECTION of the value rather than on its raw spans, because
        ``finditer(value, start, end)`` treats ``end`` as a truncation — re behaves "as if the
        string is end characters long" — so ``\\b`` matches at a span's right edge even when a
        word character sits just past it behind a tag. ``She was <b>run</b>ning fast.`` would
        then cloze the fragment ``run``.

        In the projection an INLINE tag is TRANSPARENT (it contributes nothing and joins what
        is on either side of it, so ``<b>run</b>ning`` reads as the single word ``running`` and
        no longer matches ``run``), while an entity, a media reference, an existing cloze — and
        a BLOCK tag — become one separator character, so a match can never read through them.

        The block/inline split is not decoration. With every tag transparent,
        ``<div>the cat</div><div>another cat</div>`` projected to ``...the catanother cat...``:
        the word boundary the pattern needs was gone and the FIRST "cat" was never a candidate,
        so it stayed unmasked with nothing reported. The old round-trip property could not see
        it, because unwrapping a half-wrapped value still gave the input back.

        A hit is then rejected if its original range is not contiguous — i.e. the match reads
        across a tag. That keeps ``sur<b>vived</b>`` declining, as its own test requires, while
        the rewrite still edits the ORIGINAL markup.
        """
        plain_chars: list[str] = []
        offsets: list[int] = []
        cursor = 0
        for opaque in OPAQUE_RE.finditer(value):
            for index in range(cursor, opaque.start()):
                plain_chars.append(value[index])
                offsets.append(index)
            markup = opaque.group(0)
            if not markup.startswith("<") or is_block_tag(markup):
                # A real barrier: an entity, a media reference, an existing cloze — or a BLOCK
                # tag, which ends the text around it. Nothing may match across one.
                plain_chars.append("\x00")
                offsets.append(opaque.start())
            cursor = opaque.end()
        for index in range(cursor, len(value)):
            plain_chars.append(value[index])
            offsets.append(index)

        hits: list[tuple[int, int, str]] = []
        plain = "".join(plain_chars)
        for match in pattern.finditer(plain):
            start, end = match.start(), match.end()
            first, last = offsets[start], offsets[end - 1]
            # Contiguous in the original == the match did not read through a tag.
            if last - first != end - start - 1:
                continue
            hits.append((first, last + 1, value[first : last + 1]))
        return hits

    def _pattern(
        self, value: str, spans: list[tuple[int, int]]
    ) -> Optional[re.Pattern[str]]:
        """Compile the whole-word alternation to search for, or None when there is nothing to."""
        terms = self._surface_terms(value, spans)
        source = words_boundary_pattern(terms)
        return re.compile(source) if source else None

    def _surface_terms(self, value: str, spans: list[tuple[int, int]]) -> list[str]:
        """Return every spelling that counts as the word, longest first.

        Two directions, because the de-inflector only walks one way (INFLECTED → base):

        * the word's own variants, which catch a base form in the sentence when the FIELD holds
          an inflected one ("survived" in the field, "survive" in the sentence);
        * the sentence's tokens whose variants meet the word's, which catch the far more common
          opposite case ("survive" in the field, "survived" in the sentence).

        Longest-first ordering keeps the alternation from settling for a shorter form when a
        longer one starts at the same place.

        The word's own variants are used ONLY as a probe, never as match terms. ``word_variants``
        is deliberately generous because a spurious candidate costs nothing in an Anki search —
        but here a candidate is compiled straight into the cloze regex, where a stem that happens
        to be a real word rewrites the note. ``toes`` yields the stem ``to``, which would hide
        every "to" in the sentence; ``bees``/``ones``/``uses`` do the same with ``be``/``on``/
        ``us``. The token loop below already covers the direction those stems were meant to
        serve: a sentence token counts when ITS variants meet the word's.
        """
        primary = self._word.lower()
        targets = set(_HEADWORD_DEINFLECTOR.variants(self._word))
        terms = {primary}
        for start, end in spans:
            for token in TOKEN_RE.findall(value[start:end]):
                lowered = token.lower()
                if lowered in terms:
                    continue
                # The two must meet on a base that carries meaning. Without this the probe's
                # own speculative stems come back in through the token: "toes" offers the stem
                # "to", the sentence's "to" shares it, and every "to" gets clozed. The headword
                # itself is always a valid meeting point, however common it is.
                shared = targets.intersection(word_variants(token))
                if any(
                    base == primary or base not in FUNCTION_WORDS for base in shared
                ):
                    terms.add(lowered)
        return sorted((term for term in terms if term), key=lambda t: (-len(t), t))

    def _wrap(self, surface: str, occurrence: int) -> str:
        """Render one matched surface form in the chosen format.

        Args:
            surface: The text as the author wrote it — what gets hidden, and what a hint is
                built from, so an inflected form hints at its own letters and not the lemma's.
            occurrence: Its 1-based position among the hits, which numbers the Anki cards when
                ``separate_cards`` is on.

        Returns:
            The replacement for that stretch of the sentence.
        """
        if not is_marked(self._mask):
            return self._hint(surface, self._mask)
        index = occurrence if self._separate_cards else 1
        body = surface
        if self._mask == FORMAT_ANKI_HINT:
            # Anki's own "answer::hint" syntax: the hint shows on the QUESTION side in place of
            # the usual [...], and the answer is what the card reveals.
            body = f"{surface}::{self._hint(surface, FORMAT_LETTERS_FIRST_LAST)}"
        return "{{c" + str(index) + "::" + body + "}}"

    @staticmethod
    def _hint(surface: str, mask: str) -> str:
        """Mask ``surface``, keeping one letter or two.

        ``"survive"`` becomes ``"s______"`` under :data:`FORMAT_LETTERS_FIRST` and
        ``"s_____e"`` under :data:`FORMAT_LETTERS_FIRST_LAST` (the style the ``anki_hint``
        format puts after the ``::`` too). The underscore count is the letter count, so the
        length of the word is itself part of the hint.

        Only letters and digits are masked; a space, hyphen or apostrophe is kept. A multi-word
        headword therefore stays visibly multi-word — ``"give up"`` becomes ``"g___ __"``, not
        ``"g______"`` — which the reader needs, and which is also what lets ``cloze_audio``
        recognise each masked word as its own hole.

        A hint never leaves fewer than two letters hidden. A one- or two-letter word is masked
        completely, and a THREE-letter one falls back to the first letter alone even when both
        ends were asked for: ``"cat"`` shown as ``"c_t"`` is not a cloze, it is the answer with
        one letter missing.
        """
        letters = [index for index, char in enumerate(surface) if char.isalnum()]
        both_ends = mask == FORMAT_LETTERS_FIRST_LAST and len(letters) >= 4
        if len(letters) <= 2:
            # Mask every letter and keep everything else: a two-letter word gives itself away
            # if either of its letters is shown, whichever mode was asked for.
            keep = set()
        elif both_ends:
            keep = {letters[0], letters[-1]}
        else:
            keep = {letters[0]}
        return "".join(
            char if (not char.isalnum() or index in keep) else "_"
            for index, char in enumerate(surface)
        )
