"""Hiding the answer inside a hint (:class:`CueMasker`), or key phrases inside the answer (:class:`PhraseCue`)."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Optional

from omnia.core.language.notes.word_forms import (
    DEFAULT_DEINFLECTOR,
    UNAMBIGUOUS_IRREGULAR,
    Deinflector,
)
from omnia.plugins.reviewing.word_mastery.quiz.text import (
    APOSTROPHES,
    JOINER,
    TOKEN,
    AnswerText,
    letters_hint,
    normalize,
)


@dataclass(frozen=True)
class CueMasker:
    """Hides the answer inside a hint that contains it — in any inflection.

    A cue field is often a definition or an example that names the answer itself ("to give up:
    she gave up smoking"). Shown as is, the hint is the answer. Every run of the hint's words
    that is the answer, word for word up to inflection, is replaced by its letter hint
    (``gave up`` → ``g___ u_``): the surface the author wrote is what gets masked, so the
    number of letters still matches.

    Words are read with their apostrophes (``don't`` is one word, as in :func:`normalize`). A
    word with an elided article or pronoun in front (``l'homme``, ``d'accord``) also matches
    by what follows the apostrophe, and only that part is masked: ``l'h____``.

    Inflection is the shared de-inflector's (``core.language.notes.word_forms``), used in both
    directions as smart-notes' cloze tool does: the answer's words through the table WITHOUT the
    ambiguous irregulars (an answer "left" must not hide every "leave"), the hint's words
    through the full one (a "leave" answer still hides "left").
    """

    answer_forms: Deinflector = field(
        default_factory=lambda: Deinflector(irregular=UNAMBIGUOUS_IRREGULAR)
    )
    hint_forms: Deinflector = DEFAULT_DEINFLECTOR
    #: Mask a one-character word whole instead of showing it as its own first letter.
    hide_single: bool = False
    #: How a found run of words is hidden; None: the letter hint (``gave up`` → ``g___ u_``).
    #: A cue style (:class:`~.hints.HintMaker`) or the answer mask passes its own.
    hinter: Optional[Callable[[str], str]] = None

    def mask(self, hint: str, answer: AnswerText) -> str:
        """``hint`` with every occurrence of ``answer`` masked."""
        masked = hint.translate(APOSTROPHES)
        for spelling in sorted(answer.accepted(), key=len, reverse=True):
            masked = self._mask_one(masked, spelling)
        return masked if masked != hint.translate(APOSTROPHES) else hint

    def contains(self, hint: str, answer: AnswerText) -> bool:
        """``hint`` names ``answer`` somewhere (so showing it unmasked would give it away)."""
        return self.mask(hint, answer) != hint

    def _mask_one(self, hint: str, spelling: str) -> str:
        targets = [set(self.answer_forms.variants(w)) for w in spelling.split()]
        if not targets:
            return hint
        words = list(TOKEN.finditer(hint))
        out: list[str] = []
        cursor = index = 0
        while index <= len(words) - len(targets):
            start = self._run_start(hint, words[index : index + len(targets)], targets)
            if start is None:
                index += 1
                continue
            end = words[index + len(targets) - 1].end()
            found = hint[start:end]
            if self.hinter is not None:
                masked = self.hinter(found)
            else:
                masked = letters_hint(found, hide_single=self.hide_single)
            out += [hint[cursor:start], masked]
            cursor = end
            index += len(targets)
        return "".join([*out, hint[cursor:]])

    def _run_start(
        self, hint: str, run: Sequence[re.Match[str]], targets: Sequence[set[str]]
    ) -> Optional[int]:
        """Where the answer starts if ``run`` is it, else None."""
        start = None
        for position, (word, target) in enumerate(zip(run, targets, strict=True)):
            if position and not JOINER.fullmatch(
                hint[run[position - 1].end() : word.start()]
            ):
                return None
            offset = self._match_offset(word.group(0), target, elided=position == 0)
            if offset is None:
                return None
            if position == 0:
                start = word.start() + offset
        return start

    def _match_offset(
        self, word: str, target: set[str], *, elided: bool
    ) -> Optional[int]:
        """0 when ``word`` is a form of the target, the elision's length when only its tail is."""
        if target & set(self.hint_forms.variants(normalize(word))):
            return 0
        head, apostrophe, tail = word.partition("'")
        if (
            elided
            and apostrophe
            and tail
            and target & set(self.hint_forms.variants(normalize(tail)))
        ):
            return len(head) + 1
        return None


@dataclass(frozen=True)
class PhraseCue:
    """Hides an answer's key phrases inside the answer itself.

    For an answer that is a sentence the first letters of every word are no hint at all, and
    a separate hint field rarely exists. A list of key phrases does (the words a good answer
    must contain): showing the answer with exactly those phrases masked asks the learner to
    say the whole answer and to recall what is missing. Each phrase is found as
    :class:`CueMasker` finds an answer in a hint, in any inflection; a phrase the answer does
    not contain is skipped. The longest phrases are masked first, so a short phrase inside a
    longer one ("cause" in "root cause") cannot take its words and leave the longer one unfound.
    A one-character word is masked whole: "5" or the "5" of "5 %" would otherwise show as itself.
    """

    masker: CueMasker = field(default_factory=lambda: CueMasker(hide_single=True))

    @classmethod
    def hinted(cls, hinter: Callable[[str], str]) -> PhraseCue:
        """A phrase cue that hides each phrase with ``hinter`` (a cue style)."""
        return cls(CueMasker(hide_single=True, hinter=hinter))

    def mask(
        self, answer: AnswerText, phrases: Iterable[str]
    ) -> tuple[str, tuple[str, ...]]:
        """The answer with every phrase found in it masked, and those phrases in answer order.

        Returns:
            The masked answer and the phrases that were found (as listed), ordered by where
            they first occur in the answer. Nothing found: the answer as shown and ``()``.
        """
        shown = answer.shown
        masked = shown.translate(APOSTROPHES)
        found: list[tuple[int, str]] = []
        for phrase in sorted(phrases, key=lambda p: len(normalize(p)), reverse=True):
            before = masked
            masked = self.masker.mask(before, AnswerText(phrase)).translate(APOSTROPHES)
            if masked != before:
                # A cue style's hint may be longer than the words it hides (spaced letters).
                first = next(
                    (
                        i
                        for i, (a, b) in enumerate(zip(before, masked, strict=False))
                        if a != b
                    ),
                    min(len(before), len(masked)),
                )
                found.append((first, phrase))
        if not found:
            return shown, ()
        return masked, tuple(phrase for _pos, phrase in sorted(found))
