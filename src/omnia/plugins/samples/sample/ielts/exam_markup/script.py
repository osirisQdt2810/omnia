"""The transcript of an IELTS Listening note: :class:`Script`, its lines, speakers and answers.

The Script field holds the spoken lines in order, split by ``||``. Each opens with its speaker,
a capital letter, and the speaker's sex, ``f`` or ``m``, which picks the voice it is read in::

    A(f): Good morning, Riverside Hotel. || B(m): Hi, I'd like a room for [Q1]Friday.

``[Qn]`` stands right before the words that carry answer ``n``. It is never spoken nor shown:
it places question ``n`` on its line, so the Exam card's play button for a question plays that
line. A question is marked once at most, and a speaker keeps one sex through the script.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .errors import MarkupError

_SPOKEN = re.compile(r"([A-Z])\(([fm])\):(.*)", re.DOTALL)
_MARK = re.compile(r"\[Q(\d+)\]")
_STRAY_MARK = re.compile(r"\[q", re.IGNORECASE)
_NBSP = re.compile(r"&nbsp;| ")
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class ScriptLine:
    """One spoken line: who says it, what is said, and the answers it carries.

    ``text`` has its ``[Qn]`` markers taken out and single spaces. ``questions`` are the marked
    question numbers, in the order they are heard.
    """

    speaker: str
    sex: str
    text: str
    questions: tuple[int, ...]

    @classmethod
    def read(cls, place: int, part: str) -> ScriptLine:
        """The line in the ``||`` part at ``place``.

        Raises:
            MarkupError: the part has no ``A(f):`` opening, no words, or a marker that is
                malformed or ends the line.
        """
        spoken = _SPOKEN.fullmatch(_NBSP.sub(" ", part).strip())
        if spoken is None:
            raise MarkupError(
                place, "a script line opens with its speaker and sex: A(f): or B(m):"
            )
        words = spoken[3]
        for mark in _MARK.finditer(words):
            if not words[mark.end() :].strip():
                raise MarkupError(
                    place, f"[Q{mark[1]}] stands right before its answer's words"
                )
        text = _SPACES.sub(" ", _MARK.sub("", words)).strip()
        if _STRAY_MARK.search(text):
            raise MarkupError(place, "a question marker reads [Qn], as [Q3]")
        if not text:
            raise MarkupError(place, "the line has no words")
        questions = tuple(int(number) for number in _MARK.findall(words))
        return cls(spoken[1], spoken[2], text, questions)


@dataclass(frozen=True)
class Script:
    """A transcript: its lines in the order they are heard."""

    lines: tuple[ScriptLine, ...]

    @classmethod
    def parse(cls, text: str) -> Script:
        """Read a Script field; a blank one has no lines.

        Raises:
            MarkupError: at the first line (``||`` part) that does not parse, that marks a
                question already marked, or that gives a speaker another sex.
        """
        if not text.strip():
            return cls(())
        lines: list[ScriptLine] = []
        marked: dict[int, int] = {}
        sexes: dict[str, tuple[str, int]] = {}
        for place, part in enumerate(text.split("||"), start=1):
            line = ScriptLine.read(place, part)
            sex, first = sexes.setdefault(line.speaker, (line.sex, place))
            if sex != line.sex:
                raise MarkupError(
                    place,
                    f"speaker {line.speaker} was {line.speaker}({sex}) on line {first}",
                )
            for number in line.questions:
                if number in marked:
                    raise MarkupError(
                        place,
                        f"question {number} is marked twice, first on line {marked[number]}",
                    )
                marked[number] = place
            lines.append(line)
        return cls(tuple(lines))

    def line_of(self, number: int) -> int:
        """The index in ``lines``, from 0, of the line marked ``[Q<number>]``.

        Raises:
            KeyError: no line marks question ``number``.
        """
        for index, line in enumerate(self.lines):
            if number in line.questions:
                return index
        raise KeyError(number)

    def numbers(self) -> tuple[int, ...]:
        """The marked questions, in the order they are heard."""
        return tuple(number for line in self.lines for number in line.questions)
