"""The question paper of an IELTS Exam note: :class:`QuestionSheet`, read from the exam markup.

The Listening ``Sheet`` and the Reading ``Questions`` fields hold the paper as printed, one group
of questions after another. A group opens with its header::

    ## <a>-<b> | <kind> | <instruction as printed>

(``## <a> | ...`` for a group of one question), and ``{n}`` anywhere below it is the box answer
``n`` is written in. How a group's lines read depends on its kind:

* the gap kinds, :data:`GAP_KINDS` (form, note, table, flow, sentence, summary, short): free
  lines with any number of boxes, and title lines with none. A ``table`` line is a row whose
  cells are split by ``|``; a ``flow`` line is a chain of steps split by `` > ``. A ``summary``
  completed from a word box lists it on the line right after its header: ``| box: word, word``.
* ``mcq``: ``<n> <stem> | A <option> | B <option> ...``, two options or more, lettered from A.
  ``mcq2`` ("Choose TWO letters") reads the same with three options or more, and one stem asks
  two questions, ``n`` and ``n+1``.
* ``match``, ``features``, ``endings``: one ``list: A <entry> | B <entry> ...`` line and items
  ``<n> <text> {n}``. ``matching-info`` reads the same with its list optional: its letters are
  usually the passage's paragraphs.
* ``headings``: one list ``i <heading> | ii <heading> ...`` and items ``<n> Paragraph <L> {n}``.
* ``tfng``, ``ynng``, ``label``: items ``<n> <text> {n}``; a ``label`` item names a place on the
  note's Figure, or is only ``<n> {n}``.

Every question of a group is asked exactly once, and the groups follow on, so a sheet holds one
run of numbers (1-10, 14-26...). Anki's editor breaks a field's lines with ``<br>`` and
``<div>``: both break lines here too, while other inline HTML (``<b>``) stays in the text for
the renderer. Errors count lines holding text only, so the same sheet gives the same line
numbers however its lines are broken.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass

from .errors import MarkupError

#: Kinds whose lines are free text holding boxes.
GAP_KINDS = frozenset({"form", "note", "table", "flow", "sentence", "summary", "short"})
#: Kinds answered by a letter from the options on the stem's line: how many questions a stem asks.
CHOICE_KINDS: Mapping[str, int] = {"mcq": 1, "mcq2": 2}
#: Kinds whose items are matched against one lettered list the group prints once.
LIST_KINDS = frozenset({"match", "matching-info", "features", "endings"})
#: Kinds whose questions are items, ``<n> <text> {n}``.
ITEM_KINDS = LIST_KINDS | {"headings", "tfng", "ynng", "label"}
#: Every kind a group header may name.
KINDS = GAP_KINDS | frozenset(CHOICE_KINDS) | ITEM_KINDS

_HEADER_SHAPE = "a group header reads ## <a>-<b> | <kind> | <instruction>"
#: The box answer n is written in.
_BOX = re.compile(r"\{(\d+)\}")
#: What Anki's editor breaks a field's lines with.
_BREAK = re.compile(r"<br\s*/?>|</?(?:div|p)(?:\s[^>]*)?>", re.IGNORECASE)
_NBSP = re.compile(r"&nbsp;| ")
_NEWLINE = re.compile(r"\r\n|\r|\n")
_SPAN = re.compile(r"(\d+)(?:\s*-\s*(\d+))?")
_NUMBERED = re.compile(r"(\d+)\s+(.*)")
_LETTERED = re.compile(r"([A-Z])\s+(\S.*)")
_NUMERAL = re.compile(r"([ivx]+)\s+(\S.*)")
_WORD_BOX = re.compile(r"\|\s*box:(.*)")
_HEADINGS_LIST = re.compile(r"i\s")
_HEADING_ITEM = re.compile(r"Paragraph [A-Z] \{\d+\}")
_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
#: A headings list's numerals, in order.
_NUMERALS = (
    "i",
    "ii",
    "iii",
    "iv",
    "v",
    "vi",
    "vii",
    "viii",
    "ix",
    "x",
    "xi",
    "xii",
    "xiii",
    "xiv",
    "xv",
)


@dataclass(frozen=True)
class Choice:
    """One lettered option or list entry (``A``...), or one listed heading (``i``...)."""

    key: str
    text: str


@dataclass(frozen=True)
class SheetLine:
    """One printed line of a group, and the questions it asks.

    ``parts`` is the line's text: a table row's cells or a flow's steps, else the one text. A
    part keeps its boxes as ``{n}``, for the renderer to swap each for an input; an item's or a
    stem's leading number is not in it. ``numbers`` are the questions the line asks, in the order
    it asks them: none for a title line, two for an ``mcq2`` stem. ``options`` are a choice
    stem's lettered options.
    """

    parts: tuple[str, ...]
    numbers: tuple[int, ...]
    options: tuple[Choice, ...] = ()


@dataclass(frozen=True)
class QuestionGroup:
    """One group of questions under its header, ``first`` to ``last``.

    ``options`` is the list the group's items are matched against: lettered for
    :data:`LIST_KINDS`, numbered ``i``, ``ii``... for ``headings``, empty for the others.
    ``box`` is a summary's word box.
    """

    first: int
    last: int
    kind: str
    instruction: str
    lines: tuple[SheetLine, ...]
    options: tuple[Choice, ...] = ()
    box: tuple[str, ...] = ()

    def numbers(self) -> tuple[int, ...]:
        """The group's question numbers, ``first`` to ``last``."""
        return tuple(range(self.first, self.last + 1))


@dataclass(frozen=True)
class QuestionSheet:
    """A question paper: its groups in order, numbered in one run."""

    groups: tuple[QuestionGroup, ...]

    @classmethod
    def parse(cls, text: str) -> QuestionSheet:
        """Read a Sheet or Questions field.

        Raises:
            MarkupError: at the first line that breaks the grammar. A field with no group
                header (blank, or an image of the page) is an error at line 1.
        """
        groups: list[QuestionGroup] = []
        reader: _GroupReader | None = None
        for line, content in _lines(text):
            if content.startswith("##"):
                if reader is not None:
                    groups.append(reader.finish())
                start = groups[-1].last + 1 if groups else None
                reader = _GroupReader.open(line, content, start)
            elif reader is None:
                raise MarkupError(
                    line, f"a sheet starts with its first group: {_HEADER_SHAPE}"
                )
            else:
                reader.add(line, content)
        if reader is None:
            raise MarkupError(1, f"the sheet has no group: {_HEADER_SHAPE}")
        groups.append(reader.finish())
        return cls(tuple(groups))

    def numbers(self) -> tuple[int, ...]:
        """Every question the sheet asks, in order."""
        return tuple(number for group in self.groups for number in group.numbers())


class _GroupReader:
    """Takes one group's lines, checks each against the group's kind, and builds the group."""

    def __init__(
        self, line: int, first: int, last: int, kind: str, instruction: str
    ) -> None:
        self._line = line
        self._first = first
        self._last = last
        self._kind = kind
        self._instruction = instruction
        self._name = _group_name(first, last)
        self._lines: list[SheetLine] = []
        self._options: tuple[Choice, ...] = ()
        self._box: tuple[str, ...] = ()
        self._asked: set[int] = set()

    @classmethod
    def open(cls, line: int, header: str, start: int | None) -> _GroupReader:
        """Read a header line; ``start`` is the question the group must start at, if any."""
        fields = [field.strip() for field in header[2:].split("|", 2)]
        span = _SPAN.fullmatch(fields[0])
        if len(fields) < 3 or span is None:
            raise MarkupError(line, _HEADER_SHAPE)
        first, last = int(span[1]), int(span[2] or span[1])
        kind, instruction = fields[1], fields[2]
        name = _group_name(first, last)
        if first < 1:
            raise MarkupError(line, "questions are numbered from 1")
        if last < first:
            raise MarkupError(line, f"{name} runs backwards")
        if start is not None and first != start:
            raise MarkupError(line, f"{name} should start at question {start}")
        if kind not in KINDS:
            raise MarkupError(line, f"{name} has an unknown kind '{kind}'")
        if not instruction:
            raise MarkupError(line, f"{name} has no instruction")
        return cls(line, first, last, kind, instruction)

    def add(self, line: int, text: str) -> None:
        """Take one line of the group: ``text`` is stripped and not blank."""
        word_box = _WORD_BOX.match(text)
        if word_box is not None:
            self._take_box(line, word_box[1])
        elif text.startswith("list:") or (
            self._kind == "headings" and _HEADINGS_LIST.match(text)
        ):
            self._take_list(line, text)
        elif self._kind in GAP_KINDS:
            self._take_gaps(line, text)
        elif self._kind in CHOICE_KINDS:
            self._take_stem(line, text)
        else:
            self._take_item(line, text)

    def finish(self) -> QuestionGroup:
        """The group, once its lines are all taken.

        Raises:
            MarkupError: at the header, when a list the kind needs or a question is missing.
        """
        if self._kind in LIST_KINDS - {"matching-info"} and not self._options:
            raise MarkupError(
                self._line, f"{self._name} needs its list: A <entry> | B <entry> ..."
            )
        if self._kind == "headings" and not self._options:
            raise MarkupError(
                self._line,
                f"{self._name} needs its list: i <heading> | ii <heading> ...",
            )
        for number in range(self._first, self._last + 1):
            if number not in self._asked:
                raise MarkupError(
                    self._line, f"{self._name} never asks question {number}"
                )
        return QuestionGroup(
            self._first,
            self._last,
            self._kind,
            self._instruction,
            tuple(self._lines),
            self._options,
            self._box,
        )

    def _take_box(self, line: int, words: str) -> None:
        if self._kind != "summary":
            raise MarkupError(line, "a word box belongs to a summary group")
        if self._lines or self._box:
            raise MarkupError(line, "a word box comes once, right after its header")
        box = tuple(word.strip() for word in words.split(","))
        if not all(box):
            raise MarkupError(line, "a word box reads | box: word, word, ...")
        self._box = box

    def _take_list(self, line: int, text: str) -> None:
        if self._kind == "headings":
            options = _keyed(line, text.split("|"), _NUMERALS, _NUMERAL, "heading")
        elif self._kind in LIST_KINDS:
            entries = text[len("list:") :].split("|")
            options = _keyed(line, entries, _LETTERS, _LETTERED, "list entry")
        else:
            raise MarkupError(
                line,
                "a list: line belongs to a match, matching-info, features or endings group",
            )
        if self._options:
            raise MarkupError(line, f"{self._name} holds one list")
        if len(options) < 2:
            raise MarkupError(line, "a list holds two entries or more")
        self._options = options

    def _take_gaps(self, line: int, text: str) -> None:
        if self._kind == "table":
            parts = text.split("|")
        elif self._kind == "flow":
            parts = text.split(" > ")
        else:
            parts = [text]
        numbers = self._ask(line, (int(number) for number in _BOX.findall(text)))
        self._lines.append(SheetLine(tuple(part.strip() for part in parts), numbers))

    def _take_stem(self, line: int, text: str) -> None:
        numbered = _NUMBERED.fullmatch(text)
        if numbered is None:
            raise MarkupError(
                line,
                f"an {self._kind} line reads <n> <stem> | A <option> | B <option> ...",
            )
        number = int(numbered[1])
        stem, *entries = (part.strip() for part in numbered[2].split("|"))
        if not stem:
            raise MarkupError(line, f"question {number} has no stem")
        if _BOX.search(stem):
            raise MarkupError(
                line, f"question {number} is answered by letter: no box on its line"
            )
        options = _keyed(
            line, entries, _LETTERS, _LETTERED, f"question {number}: option"
        )
        least = 3 if self._kind == "mcq2" else 2
        if len(options) < least:
            raise MarkupError(line, f"question {number} needs {least} options or more")
        asked = self._ask(line, range(number, number + CHOICE_KINDS[self._kind]))
        self._lines.append(SheetLine((stem,), asked, options))

    def _take_item(self, line: int, text: str) -> None:
        numbered = _NUMBERED.fullmatch(text)
        if numbered is None:
            raise MarkupError(line, f"an item of '{self._kind}' reads <n> <text> {{n}}")
        number = int(numbered[1])
        rest = numbered[2].strip()
        if [int(box) for box in _BOX.findall(rest)] != [number]:
            raise MarkupError(
                line, f"question {number}'s item holds one box, {{{number}}}"
            )
        if self._kind == "headings" and not _HEADING_ITEM.fullmatch(rest):
            raise MarkupError(
                line, f"a headings item reads {number} Paragraph <L> {{{number}}}"
            )
        self._lines.append(SheetLine((rest,), self._ask(line, (number,))))

    def _ask(self, line: int, numbers: Iterable[int]) -> tuple[int, ...]:
        """Record the questions one line asks: each once, inside the group."""
        asked = tuple(numbers)
        for number in asked:
            if not self._first <= number <= self._last:
                raise MarkupError(line, f"question {number} lies outside {self._name}")
            if number in self._asked:
                raise MarkupError(line, f"question {number} is asked twice")
            self._asked.add(number)
        return asked


def _keyed(
    line: int,
    entries: Sequence[str],
    keys: Sequence[str],
    shape: re.Pattern[str],
    what: str,
) -> tuple[Choice, ...]:
    """Read ``<key> <text>`` entries whose keys run in order: A, B, C... or i, ii, iii..."""
    choices: list[Choice] = []
    for index, entry in enumerate(entries):
        if index >= len(keys):
            raise MarkupError(line, f"a list holds {len(keys)} entries at most")
        keyed = shape.fullmatch(entry.strip())
        if keyed is None or keyed[1] != keys[index]:
            raise MarkupError(
                line, f"{what} {index + 1} should read '{keys[index]} <text>'"
            )
        choices.append(Choice(keyed[1], keyed[2].strip()))
    return tuple(choices)


def _group_name(first: int, last: int) -> str:
    """How errors name a group: ``group 1-5``, or ``group 7`` for one question."""
    return f"group {first}" if first == last else f"group {first}-{last}"


def _lines(text: str) -> Iterator[tuple[int, str]]:
    """``(n, line)`` for every line holding text, stripped; ``n`` counts those lines from 1."""
    flat = _NBSP.sub(" ", _BREAK.sub("\n", text))
    stripped = (line.strip() for line in _NEWLINE.split(flat))
    return enumerate((line for line in stripped if line), start=1)
