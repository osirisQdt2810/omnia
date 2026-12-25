"""A run of timed words cut into lines to read (:class:`LineBuilder`). Pure.

A line ends with its sentence, at a pause, or when it is as long as one can be read and repeated;
a long sentence is cut near its middle, after a comma when it has one there.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Optional

from omnia.plugins.samples.sample.movie_listening.add_film.lines import FilmLine

_ABBREVIATIONS = frozenset({"mr.", "mrs.", "ms.", "dr.", "st.", "vs.", "etc."})
#: What a long sentence is best cut after.
_PAUSES = (",", ";", ":", "—")
#: A word lasts no longer than this: a model stretches one over the quiet beside it.
_LONGEST_WORD = 1.2


@dataclass(frozen=True)
class SpokenWord:
    """One word with its times, in seconds, and how sure the model was of it."""

    text: str
    start: float
    end: float
    sure: Optional[float] = None


class LineBuilder:
    """Cuts words into lines.

    Args:
        most_words: A sentence of more words than this is cut into lines of about equal length.
        longest: So is one that lasts longer than this, in seconds.
        pause: A quiet this long between two words ends a line.
    """

    def __init__(
        self, *, most_words: int = 13, longest: float = 6.0, pause: float = 0.7
    ) -> None:
        self._most_words = most_words
        self._longest = longest
        self._pause = pause

    def lines(self, words: Sequence[SpokenWord]) -> list[FilmLine]:
        """The lines of ``words`` (in time order)."""
        lines = [
            self._line(part)
            for sentence in self._sentences(words)
            for part in self._parts(sentence)
        ]
        return self._joined(lines)

    def _sentences(self, words: Sequence[SpokenWord]) -> Iterator[list[SpokenWord]]:
        """The runs of words between two sentence ends or pauses."""
        held: list[SpokenWord] = []
        for word in (self._trimmed(word) for word in words if word.text.strip()):
            if held and word.start - held[-1].end >= self._pause:
                yield held
                held = []
            held.append(word)
            if self._ends_sentence(word.text):
                yield held
                held = []
        if held:
            yield held

    def _parts(self, words: list[SpokenWord]) -> Iterator[list[SpokenWord]]:
        """One sentence as lines: whole when it is short, else cut near its middle, after a
        comma where there is one, so no line is left with one word."""
        lasts = words[-1].end - words[0].start
        if len(words) < 6 or (
            len(words) <= self._most_words and lasts <= self._longest
        ):
            yield words
            return
        middle = len(words) / 2
        cut = min(
            range(2, len(words) - 1),
            key=lambda at: abs(at - middle)
            - (len(words) / 4 if words[at - 1].text.endswith(_PAUSES) else 0),
        )
        yield from self._parts(words[:cut])
        yield from self._parts(words[cut:])

    @staticmethod
    def _trimmed(word: SpokenWord) -> SpokenWord:
        if word.end - word.start <= _LONGEST_WORD:
            return word
        # What a model stretches is the quiet before a word, not the word.
        return replace(word, start=word.end - _LONGEST_WORD / 2)

    @staticmethod
    def _ends_sentence(text: str) -> bool:
        bare = text.rstrip("\"'”’)")
        return bare.endswith((".", "?", "!", "…")) and bare.lower() not in (
            _ABBREVIATIONS
        )

    @staticmethod
    def _line(words: Sequence[SpokenWord]) -> FilmLine:
        # A piece of the text may hold two words ("New York"): each takes the piece's start.
        starts = [w.start for w in words for _ in w.text.split()]
        sure = [w.sure for w in words if w.sure is not None]
        return FilmLine(
            start=words[0].start,
            end=max(words[-1].end, words[0].start + 0.2),
            text=" ".join(" ".join(w.text.split()) for w in words),
            starts=tuple(starts),
            sure=sum(sure) / len(sure) if len(sure) == len(words) else None,
        )

    @staticmethod
    def _joined(lines: list[FilmLine]) -> list[FilmLine]:
        """No line runs into the next one."""
        return [
            (
                replace(line, end=max(line.start + 0.1, min(line.end, after.start)))
                if after is not None
                else line
            )
            for line, after in zip(lines, [*lines[1:], None], strict=False)
        ]
