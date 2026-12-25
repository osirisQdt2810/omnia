"""A subtitle's lines against what a speech model heard in the clip (:class:`HeardComparison`).

The words of both are lined up in order. How many of the subtitle's were heard says whether it is
this film's, in this language; and each word heard gives the subtitle's word its time, which a
subtitle file never has.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from statistics import median

from omnia.core.intelligence.speech.pronunciation import SpokenWords
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.movie_listening.add_film.checking.report import (
    Finding,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing.line_builder import (
    SpokenWord,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines import FilmLine

#: Under this share of the words heard the scene fails, and under the next it is flagged.
_FAILS, _FLAGS = 0.4, 0.65
#: A line none of whose words were heard is flagged once it has this many.
_LINE_WORDS = 3
#: Words this far from their line on average mean the times are off, in seconds.
_LATE = 0.8
#: A line's words get times when this share of them was heard.
_TIMED = 0.6

NOT_HEARD = Text(
    "only {share}% of the subtitle's words are heard: another cut, another language or the "
    "wrong subtitle?",
    "chỉ nghe thấy {share}% số từ của phụ đề: bản phim khác, ngôn ngữ khác hay sai phụ đề?",
)
PARTLY_HEARD = Text(
    "{share}% of the subtitle's words are heard",
    "nghe thấy {share}% số từ của phụ đề",
)
OFF = Text(
    "the subtitle is about {seconds} s {side}",
    "phụ đề {side} khoảng {seconds} giây",
)
EARLY = Text("early", "sớm")
LATE = Text("late", "trễ")
LINE_NOT_HEARD = Text(
    "not heard as written in the subtitle", "không nghe thấy đúng như phụ đề"
)


@dataclass(frozen=True)
class Compared:
    """What comparing one scene gave: what was found, the lines with their words timed, and
    which lines were heard, at least in part."""

    findings: tuple[Finding, ...]
    lines: tuple[FilmLine, ...]
    heard: frozenset[int] = frozenset()


class HeardComparison:
    """Compares a scene's subtitle lines with a transcript."""

    def __init__(self) -> None:
        self._words = SpokenWords()

    def compare(
        self, lines: Sequence[FilmLine], heard: Sequence[SpokenWord], *, timed: bool
    ) -> Compared:
        """``lines`` and ``heard`` in the same seconds; ``timed``: ``heard`` has real times."""
        want = [
            (token.key, index, word)
            for index, line in enumerate(lines)
            for word, text in enumerate(line.words)
            for token in self._words.of_text(text)
        ]
        got = [
            (token.key, spoken)
            for spoken in heard
            for token in self._words.of_text(spoken.text)
        ]
        blocks = SequenceMatcher(
            None, [key for key, _, _ in want], [key for key, _ in got], autojunk=False
        ).get_matching_blocks()
        times: dict[tuple[int, int], float] = {}
        matched = [0] * len(lines)
        for block in blocks:
            for step in range(block.size):
                _, line, word = want[block.a + step]
                matched[line] += 1
                times.setdefault((line, word), got[block.b + step][1].start)
        wanted = [sum(1 for _, at, _ in want if at == i) for i in range(len(lines))]
        findings = self._scene(sum(matched), sum(wanted))
        if not any(finding.fails for finding in findings):
            findings += [
                Finding(LINE_NOT_HEARD, index)
                for index, count in enumerate(matched)
                if not count and wanted[index] >= _LINE_WORDS
            ]
            if timed:
                findings += self._timing(lines, times)
        spoken = frozenset(index for index, count in enumerate(matched) if count)
        if not timed:
            return Compared(tuple(findings), tuple(lines), spoken)
        return Compared(
            tuple(findings),
            tuple(
                self._with_times(
                    line, {word: at for (i, word), at in times.items() if i == index}
                )
                for index, line in enumerate(lines)
            ),
            spoken,
        )

    @staticmethod
    def _scene(matched: int, wanted: int) -> list[Finding]:
        share = matched / wanted if wanted else 1.0
        percent = round(share * 100)
        if share < _FAILS:
            return [Finding(NOT_HEARD.format(share=percent), fails=True)]
        if share < _FLAGS:
            return [Finding(PARTLY_HEARD.format(share=percent))]
        return []

    @staticmethod
    def _timing(
        lines: Sequence[FilmLine], times: dict[tuple[int, int], float]
    ) -> list[Finding]:
        """The subtitle early or late against the words' own times."""
        gaps = []
        for (index, word), at in times.items():
            line = lines[index]
            guess = line.start + (line.end - line.start) * word / len(line.words)
            gaps.append(guess - at)
        off = median(gaps) if gaps else 0.0
        if abs(off) < _LATE:
            return []
        return [
            Finding(
                OFF.format(seconds=round(abs(off), 1), side=LATE if off > 0 else EARLY),
                fails=True,
            )
        ]

    @staticmethod
    def _with_times(line: FilmLine, heard: dict[int, float]) -> FilmLine:
        """``line`` with its words' times: those heard, the others shared out between them."""
        count = len(line.words)
        # A match far outside the line is the same word said elsewhere.
        known = {
            word: at
            for word, at in heard.items()
            if line.start - 1.5 <= at <= line.end + 1.5
        }
        if not count or len(known) < _TIMED * count:
            return line
        starts: list[float] = []
        marks = sorted(known.items())
        begin = min(line.start, marks[0][1])
        end = max(line.end, marks[-1][1] + 0.1)
        fence = [(-1 if 0 not in known else 0, begin), *marks, (count, end)]
        for word in range(count):
            if word in known:
                at = known[word]
            else:
                left = max((m for m in fence if m[0] < word), key=lambda m: m[0])
                right = min((m for m in fence if m[0] > word), key=lambda m: m[0])
                share = (word - left[0]) / (right[0] - left[0])
                at = left[1] + (right[1] - left[1]) * share
            starts.append(max(at, starts[-1]) if starts else at)
        # The line begins with its first word, so the card's times follow the voice.
        return replace(
            line, start=min(line.start, starts[0]), end=end, starts=tuple(starts)
        )
