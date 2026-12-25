"""A model's lines that look invented (:class:`ModelDoubts`). Pure.

A transcript cannot be checked against itself. What can be told is what a speech model does when
there is nothing to write down: it writes a phrase it has seen under many videos, or the same words
over and over, or too many words for the time, and it is unsure of them. Each is flagged for the
learner; none is taken out, since "Thank you." is also said.
"""

from __future__ import annotations

from collections.abc import Sequence

from omnia.core.intelligence.speech.pronunciation import SpokenWords
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.movie_listening.add_film.checking.report import (
    Finding,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines import FilmLine

#: What models write over silence and music, as compared words.
_STOCK = frozenset(
    {
        "you",
        "thank you",
        "thanks",
        "thank you very much",
        "thank you for watching",
        "thanks for watching",
        "please subscribe",
        "bye",
        "bye bye",
        "music",
    }
)
#: A stock phrase is doubted when nobody else speaks this near it, in seconds.
_ALONE = 4.0
#: The same line this many times running.
_REPEATS = 3
#: Nobody says more words than this in a second.
_FASTEST = 7.0
#: Under this the model was guessing.
_UNSURE = 0.45

STOCK = Text(
    "speech models often write this when nobody speaks",
    "model giọng nói hay viết câu này khi không ai nói",
)
REPEATED = Text(
    "the same line {count} times running",
    "một câu lặp lại {count} lần liền",
)
TOO_FAST = Text("too many words for its time", "quá nhiều từ so với thời gian")
UNSURE = Text("the model was not sure of it", "model không chắc câu này")


class ModelDoubts:
    """Finds the lines of one scene that a model may have made up."""

    def __init__(self) -> None:
        self._words = SpokenWords()

    def check(self, lines: Sequence[FilmLine]) -> list[Finding]:
        """What is doubtful in ``lines``, line by line."""
        said = [self._key(line) for line in lines]
        findings = []
        for index, line in enumerate(lines):
            if said[index] in _STOCK and self._alone(lines, index):
                findings.append(Finding(STOCK, index))
            run = self._run(said, index)
            if run >= _REPEATS:
                findings.append(Finding(REPEATED.format(count=run), index))
            if len(line.words) > 3 and len(line.words) > _FASTEST * (
                line.end - line.start
            ):
                findings.append(Finding(TOO_FAST, index))
            if line.sure is not None and line.sure < _UNSURE:
                findings.append(Finding(UNSURE, index))
        return findings

    def _key(self, line: FilmLine) -> str:
        return " ".join(token.key for token in self._words.of_text(line.text))

    @staticmethod
    def _alone(lines: Sequence[FilmLine], index: int) -> bool:
        line = lines[index]
        before = line.start - lines[index - 1].end if index else _ALONE
        after = lines[index + 1].start - line.end if index + 1 < len(lines) else _ALONE
        return before >= _ALONE and after >= _ALONE

    @staticmethod
    def _run(said: Sequence[str], index: int) -> int:
        """How many times running the line at ``index`` is said, around it."""
        first = last = index
        while first and said[first - 1] == said[index]:
            first -= 1
        while last + 1 < len(said) and said[last + 1] == said[index]:
            last += 1
        return last - first + 1
