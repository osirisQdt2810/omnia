"""What to hide in a sentence, and what to speak around it (:class:`ClozeMaskPlanner`).

The answer is located by the UNION of two sources: the {{cN::...}} markers or the runs the
cloze tool already masked, and the occurrences of the headword the cloze matcher finds.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from omnia.core.language.notes.text import CLOZE_RE, strip_markup
from omnia.plugins.smart_notes.engine.tools.builtin.cloze import (
    ClozeRewriter,
)

if TYPE_CHECKING:
    from collections.abc import Callable


@dataclass(frozen=True)
class MaskedSpeech:
    """A sentence split into the parts that get spoken and the answers that must not be.

    ``segments`` always has exactly one more entry than ``hidden``: the runs of text before,
    between and after the hidden words (either end may be empty when the sentence starts or
    ends on one). Keeping them apart in ONE value object is what makes the leak impossible to
    reintroduce by accident — nothing downstream ever holds a string containing both.
    """

    segments: tuple[str, ...]
    hidden: tuple[str, ...]
    #: What each hole's LENGTH comes from, one per hidden entry. It is the hidden text itself
    #: on every path where that text is the answer — and it is not, on the masked path, where
    #: the hidden text is ``"s______"`` and synthesizing THAT would measure eight underscores
    #: instead of the word they stand for. Defaults to ``hidden``, so the paths that need no
    #: distinction never mention it.
    measures: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Enforce the alternating shape and default the measurements to the hidden text.

        Raises:
            ValueError: If ``segments`` is not exactly one longer than ``hidden``, or
                ``measures`` is given and does not match ``hidden`` one for one.
        """
        if len(self.segments) != len(self.hidden) + 1:
            raise ValueError(
                f"a masked sentence needs one more segment than hidden words, got "
                f"{len(self.segments)} and {len(self.hidden)}"
            )
        if not self.measures:
            object.__setattr__(self, "measures", self.hidden)
        elif len(self.measures) != len(self.hidden):
            raise ValueError(
                f"every hidden word needs exactly one measurement, got "
                f"{len(self.measures)} for {len(self.hidden)}"
            )

    @property
    def detection_text(self) -> str:
        """The spoken parts only, for language detection — deliberately NOT the whole sentence.

        Language detection sends this text to an LLM, and the tool's entire purpose is that the
        answer never leaves the note; the surrounding words identify the language perfectly
        well, so the hidden ones are simply never joined in.
        """
        return " ".join(segment for segment in self.segments if segment).strip()


#: A word the ``cloze`` tool has already masked: ANY word token carrying an underscore, such as
#: ``s______``, ``g___`` or the ``_p`` of ``"g___ _p"``. One underscore is enough on purpose —
#: requiring two missed the short tails of a multi-word headword and every three-letter word,
#: and a token with an underscore in it is not prose in the sentences this tool reads. The run
#: is bounded to word characters so the punctuation beside it keeps being spoken.
#:
#: A masked run is a hole whose answer is not in the text at all, which is what keeps a
#: "cloze field feeds cloze-audio field" chain working now that the text tool emits no
#: ``{{cN::…}}`` markers.
MASKED_RUN_RE = re.compile(r"[\w'’\-]*_[\w'’\-]*")


@dataclass(frozen=True)
class MaskHole:
    """One stretch of a text that must not be spoken, and what its length comes from.

    ``measure`` is ``None`` when the hidden stretch IS the answer (the marker and word paths),
    and carries the headword when it is not (the masked path, where the text holds only
    ``"s______"``).
    """

    start: int
    end: int
    measure: Optional[str] = None


class ClozeMaskPlanner:
    """Works out which parts of a field value must not be spoken.

    Owns one decision. A value carrying ``{{cN::…}}`` markers is masked at exactly those — it
    is Anki's own markup, written by hand or left by an older note, and it says outright what
    to hide. Anything else is masked at the UNION of two sources: the runs the ``cloze`` tool
    has already masked, and the occurrences of the headword.

    The union is the whole point, and it used to be a priority order. Either source alone
    leaves the answer audible on a sentence the other one covers:

    * only the masked runs: ``ClozeRewriter`` discards an occurrence a tag reads across, so
      ``"He s______, and she sur<b>vived</b> too."`` comes out of the text tool half-masked and
      the surviving half gets spoken;
    * only the headword: a value the text tool has already masked does not contain the word
      any more, so nothing matches and the tool fails — which, on a ``[cloze_audio, ai]``
      chain, hands the field to a tool that reads the sentence out whole.

    Constructed per run from the word, so the (expensive) word-form derivation happens once.
    """

    def __init__(self, word: str) -> None:
        """Build a planner for ``word``.

        Args:
            word: The headword to hide (may be blank, in which case only ``{{cN::…}}`` markers
                can be masked — a masked run needs the word to measure its hole against).
        """
        self._word = word

    def plan(self, value: str) -> Optional[MaskedSpeech]:
        """Split ``value`` into spoken segments and hidden words, or None when nothing matched.

        Args:
            value: The RAW field value — markup and cloze markers included. Never pass a
                stripped copy: :func:`omnia.core.language.notes.text.strip_markup` unwraps a cloze to its
                answer, which destroys the very positions this needs.

        Returns:
            The split sentence, or ``None`` when there is nothing in it to hide (the caller
            turns that into a hard failure — see the module docstring).
        """
        marked = [
            MaskHole(match.start(), match.end()) for match in CLOZE_RE.finditer(value)
        ]
        if marked:
            # MARKER PATH — offsets into the RAW value, because strip_markup unwraps a cloze to
            # its answer and would destroy the very positions this needs.
            return self._split(value, marked, spoken=self._spoken)
        if not self._word:
            return None
        # Both remaining sources are matched on the text that will actually be SPOKEN, where
        # markup has already vanished. That is what lets an occurrence a tag splits still be
        # hidden: the shared matcher deliberately DISCARDS a hit reading across a tag (right
        # for the text `cloze` tool, which must edit the original markup and would otherwise
        # wrap half a word), and here that would leave "She sur<b>vived</b>" unmasked and then
        # speak it, because strip_markup re-joins the pieces. This tool never edits markup, so
        # it can simply look at the stripped text, where the word is whole. See ADR-011.
        speech_probe = self._spoken(value)
        holes = without_overlaps(
            self._masked_holes(speech_probe) + self._word_holes(speech_probe)
        )
        return self._split(
            speech_probe, holes, spoken=lambda fragment: fragment.strip()
        )

    def _masked_holes(self, text: str) -> list[MaskHole]:
        """Holes the ``cloze`` tool already cut, measured against the headword.

        Neighbouring masked tokens separated only by whitespace become ONE hole — but never
        more of them than the headword has words. A two-word headword is masked as ``"g___
        _p"``, which is two tokens for ONE answer, and leaving them apart would cut two gaps of
        a whole phrase each. Merging without the limit has the mirror problem: ``"It was v___
        v___ good."`` is two separate answers, and one merged hole measured against ``"very"``
        runs half as long as the words it replaced, so the sentence resumes early.
        """
        words = max(1, len(self._word.split()))
        holes: list[MaskHole] = []
        merged = 0
        for found in MASKED_RUN_RE.finditer(text):
            adjacent = bool(holes) and not text[holes[-1].end : found.start()].strip()
            if adjacent and merged < words:
                holes[-1] = MaskHole(holes[-1].start, found.end(), self._word)
                merged += 1
            else:
                holes.append(MaskHole(found.start(), found.end(), self._word))
                merged = 1
        return holes

    def _word_holes(self, text: str) -> list[MaskHole]:
        """Holes at the headword's own occurrences, measured against what was matched."""
        return [
            MaskHole(start, end)
            for start, end, _ in ClozeRewriter(self._word).occurrences(text)
        ]

    @staticmethod
    def _split(
        text: str,
        holes: list[MaskHole],
        *,
        spoken: Callable[[str], str],
    ) -> Optional[MaskedSpeech]:
        """Cut ``text`` at ``holes`` into spoken segments, hidden answers and measurements."""
        segments: list[str] = []
        hidden: list[str] = []
        measures: list[str] = []
        cursor = 0
        for hole in holes:
            answer = spoken(text[hole.start : hole.end])
            if not answer:
                continue  # a degenerate "{{c1::}}" hides nothing; leave the text as it is
            segments.append(spoken(text[cursor : hole.start]))
            hidden.append(answer)
            measures.append(hole.measure or answer)
            cursor = hole.end
        if not hidden:
            return None
        segments.append(spoken(text[cursor:]))
        return MaskedSpeech(tuple(segments), tuple(hidden), tuple(measures))

    @staticmethod
    def _spoken(fragment: str) -> str:
        """Return one slice of the raw value as the words a voice would read from it."""
        return strip_markup(fragment, keep_line_breaks=False).strip()


def without_overlaps(holes: list[MaskHole]) -> list[MaskHole]:
    """Order ``holes`` by position and drop any that starts inside the one before it.

    The two sources genuinely overlap — a masked run and a headword occurrence can cover the
    same stretch when a sentence carries both — and :meth:`ClozeMaskPlanner._split` walks a
    single cursor forward, so an overlap would cut a negative-length segment and scramble the
    sentence. Earlier wins, which is the masked run: it is the source that knows the answer is
    already gone.
    """
    ordered = sorted(holes, key=lambda hole: (hole.start, hole.end))
    kept: list[MaskHole] = []
    for hole in ordered:
        if kept and hole.start < kept[-1].end:
            continue
        kept.append(hole)
    return kept
