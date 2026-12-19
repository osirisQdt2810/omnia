"""Each stretch of the answer aligned with the transcript yet heard otherwise, put in place
(:class:`AlignedStretchSource`, pure).

A long answer without key phrases has only itself to be scored as, and the whole answer almost
always loses: it also puts in the words the learner never said. The answer "X Y Z T", said
"X Y T" and heard "X' Y T", is far less likely as "X Y Z T" than as "X Y T". So the answer is
aligned with the transcript by the matcher's own word aligner
(:meth:`~omnia.plugins.reviewing.voice_answer.matching.strategies.phrase.PhraseAlignment.pairs`:
order kept, spelling and sound, words written joined or apart), pairing words at least
:data:`~..source.MIN_LIKENESS` alike. Each run of pairs heard otherwise ("X" heard as "X'"), at
most :data:`MAX_STRETCH` answer words, becomes a candidate with the answer's words in place of
what was heard ("X Y T"); one that makes a whole answer is left to it. An answer word the alignment left out ("Z") is never put in, a word
the learner said beyond the answer is kept. The likeliest stretches (the best paired) come first.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.source import (
    MIN_LIKENESS,
    CandidateSource,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.take import (
    END_MARKS,
    HeardTake,
    fold,
)
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.weighed import (
    Candidate,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.phrase import (
    AlignedPair,
    PhraseAlignment,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import TokenScorer

#: The most answer words one stretch puts in.
MAX_STRETCH = 4


@dataclass(frozen=True)
class _Stretch:
    """Answer words ``[target, target_end)`` heard as transcript words ``[heard, heard_end)``,
    ``likeness`` alike (each answer word's pair score, averaged)."""

    target: int
    target_end: int
    heard: int
    heard_end: int
    likeness: float


class AlignedStretchSource(CandidateSource):
    """A candidate per stretch of an answer aligned with the transcript yet heard otherwise.

    Args:
        answers: The accepted answers.
        scorer: How alike two words are (the matcher's spelling and sound scorer).
    """

    def __init__(self, answers: Sequence[str], scorer: TokenScorer) -> None:
        self._answers = [answer.split() for answer in answers if answer.strip()]
        self._aligner = PhraseAlignment(scorer)

    def offer(self, take: HeardTake) -> list[Candidate]:
        """The stretches of every answer, the likeliest first; one that makes a whole answer
        is left to it."""
        wholes = {fold(" ".join(words)) for words in self._answers}
        rated: dict[str, tuple[float, Candidate]] = {}
        for words in self._answers:
            kept = [word for word in words if fold(word)]
            for stretch in self._stretches(kept, take):
                span = (stretch.heard, stretch.heard_end)
                phrase = self._phrase(kept, stretch, take)
                candidate = take.splice(phrase, span, aligned=True)
                if fold(candidate.text) in wholes:
                    continue
                best = rated.get(candidate.text)
                if best is None or stretch.likeness > best[0]:
                    rated[candidate.text] = (stretch.likeness, candidate)
        return [c for _, c in sorted(rated.values(), key=lambda pair: -pair[0])]

    def _stretches(self, words: Sequence[str], take: HeardTake) -> list[_Stretch]:
        """The runs of aligned pairs heard otherwise, back to back on both sides, each at most
        :data:`MAX_STRETCH` answer words."""
        target = tuple(fold(word) for word in words)
        runs: list[list[AlignedPair]] = []
        for pair in self._aligner.pairs(target, take.folded, MIN_LIKENESS):
            said = "".join(target[pair.target : pair.target_end])
            if said == "".join(take.folded[pair.heard : pair.heard_end]):
                runs.append([])
                continue
            run = runs[-1] if runs else []
            if (
                run
                and run[-1].target_end == pair.target
                and run[-1].heard_end == pair.heard
                and pair.target_end - run[0].target <= MAX_STRETCH
            ):
                run.append(pair)
            else:
                runs.append([pair])
        return [self._stretch(run) for run in runs if run]

    @staticmethod
    def _stretch(run: Sequence[AlignedPair]) -> _Stretch:
        first, last = run[0], run[-1]
        likeness = sum(pair.score * pair.words for pair in run) / (
            last.target_end - first.target
        )
        return _Stretch(
            first.target, last.target_end, first.heard, last.heard_end, likeness
        )

    @staticmethod
    def _phrase(words: Sequence[str], stretch: _Stretch, take: HeardTake) -> str:
        """The answer's words of ``stretch`` without their end marks (the transcript's are
        kept); capitalised as the transcript is when they open it, the answer's own capital
        dropped when they open the answer but not the transcript ("I" kept)."""
        phrase = " ".join(
            word.rstrip(END_MARKS)
            for word in words[stretch.target : stretch.target_end]
        )
        if stretch.heard == 0 and take.style.capital:
            return phrase[0].upper() + phrase[1:]
        if stretch.target == 0 and stretch.heard > 0 and phrase.split()[0] != "I":
            return phrase[0].lower() + phrase[1:]
        return phrase
