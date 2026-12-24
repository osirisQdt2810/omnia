"""Does a cited paragraph say what its sources say? A lexical check, after the answer.

A model can cite a real section and still invent the sentence it cites it for. The check is
the cheapest that catches most of that: the paragraph's content words must mostly be words of
the passages it cites. At least :attr:`SupportCheck.MIN_SHARE` of them (30%), or it is dropped.

It compares against every language of a cited section (the caller passes them all), because a
Vietnamese answer citing an English passage shares little with it but its protected terms,
while the section's Vietnamese translation shares the rest. Some pages have no translation
(the server contract, for one): a Vietnamese paragraph citing only English text is then
measured on what the two languages share, the words written the same in both — feature, model
and button names, numbers, shortcuts — and not on every word, which would drop a faithful
answer for being in Vietnamese. Code is such a page: a cited text counts as Vietnamese only
when :attr:`SupportCheck.VI_SHARE` of its words carry accents, not when ONE does — Omnia's
code quotes the odd "tiết kiệm" or "économie", and that one word made every Vietnamese word
of an answer explaining it measured against English code, and dropped.

A paragraph of fewer than :attr:`SupportCheck.MIN_WORDS` content words (of the kind measured)
has too little to measure ("Yes, it does [S1].") and passes on its citation alone.

**Numbers are checked one by one** (:meth:`SupportCheck.unsupported_numbers`): a share of
matching words let "30 cards due today: 10 new, 2 learning, 18 review" through against facts
that said 80 (15, 4, 61), every other word being right. A number the answer states as a count
(next to a counted noun, "30 cards", "New: 10", or right before a marker, "80 [C]") must be a
number of the cited texts, digits or simple number words alike ("three" is 3). Left out, to
keep false alarms low: years (1900-2099), list ordinals ("2. Open the deck"), the numbers of
the question itself, and "one" (an article as often as a count: "one card at a time").

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import ClassVar

from omnia.core.intelligence.assistant.answering.prompting.reply_parser import (
    ReplyParser,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import (
    Tokenizer,
    fold,
)

#: A link's address says nothing about the claim; its words do.
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_URL = re.compile(r"https?://\S+")

#: Stands in for a marker while numbers are read, so "80 [C]" is a number before a marker.
_MARK = "\x01"
#: A marker, a number (not part of a word like "qwen3"), or a word.
_TOKEN = re.compile(r"\x01|(?<!\w)\d+(?:[.,]\d+)*(?!\w)|[^\W\d_]+")
#: A list item's number at the start of a line: an ordinal, not a count.
_ORDINAL = re.compile(r"^[ \t>*_-]*(\d+)[.)](?=\s)", re.MULTILINE)
_YEAR = re.compile(r"(?:19|20)\d\d")
#: Simple number words ("one" left out, module docstring).
# fmt: off
_NUMBER_WORDS = {
    "zero": "0", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
    "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12",
    "thirteen": "13", "fourteen": "14", "fifteen": "15", "sixteen": "16",
    "seventeen": "17", "eighteen": "18", "nineteen": "19", "twenty": "20", "thirty": "30",
    "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80",
    "ninety": "90",
}
#: What a count counts: a number beside one of these is a claim about a quantity (EN, VI).
_COUNTED = frozenset({
    "card", "cards", "note", "notes", "deck", "decks", "subdeck", "subdecks", "new",
    "learning", "relearning", "review", "reviews", "due", "overdue", "lapse", "lapses",
    "suspended", "buried", "leech", "leeches", "day", "days", "hour", "hours", "minute",
    "minutes", "second", "seconds", "word", "words", "field", "fields", "time", "times",
    "step", "steps",
    "thẻ", "ghi", "bộ", "ngày", "giờ", "phút", "giây", "từ", "lần", "mới",
})
# fmt: on

#: A statement of the learner's own record: how often or when they reviewed something, when it is
#: due, what state its card is in (EN, VI folded). Read on folded words; a quiz's "you answered
#: correctly" and a sentence about a bill that is due are none.
_REVIEWED = (
    r"(?:review\w*|studied|study|learn(?:ed|t)|seen|saw|answered|failed|forgot(?:ten)?|missed"
    r"|lapsed|passed|gotten?|practised|practiced|met)"
)
_WHEN = (
    r"(?:\w+ times?|once|twice|\w+ (?:second|minute|hour|day|week|month|year)s?(?: ago)?|before"
    r"|yesterday|today|last (?:week|month|time|year))"
)
_OF_THE_LEARNER = re.compile(
    "|".join(
        (
            rf"\byou(?: ve| have|)? (?:\w+ ){{0,2}}{_REVIEWED} (?:\w+ ){{0,4}}{_WHEN}\b",
            r"\b(?:card|note)(?: s)? (?:\w+ ){0,3}(?:due|overdue|suspended|buried|mature"
            r"|scheduled|relearning|lapsed)\b(?! to\b)",
            r"\b(?:it|this word|this one) (?:is|was|will be|becomes?|comes?) (?:\w+ )?due\b"
            r"(?! to\b)",
            rf"\b(?:card|it|this word) (?:has|was|had)(?: been)? {_REVIEWED} (?:\w+ ){{0,3}}"
            r"(?:times?|once|twice|ago)\b",
            r"\b(?:next|last|previous) review\b|\byour (?:\w+ )?(?:retention|interval|streak"
            r"|review history|progress|schedule|stability|recall)\b",
            r"\b\d+ (?:reviews|lapses|failures)\b",
            r"\bcard is (?:in|at|on) (?:\w+ ){0,4}(?:stage|step|phase)\b",
            r"\b(?:ban|em) da (?:\w+ ){0,4}(?:on|hoc|sai|quen|tra loi|gap)\b(?: \w+){0,6} "
            r"\w+ (?:lan|ngay|tuan|thang)\b",
            r"\bden han\b|\blan on (?:toi|tiep|sau|cuoi|truoc|gan nhat)\b"
            r"|\bda (?:on|sai|quen) (?:\w+ ){0,3}\d+ lan\b",
            r"\bthe (?:nay )?dang (?:o|bi|duoc) (?:\w+ ){0,3}(?:giai doan|tam hoan|hoan"
            r"|hoc lai)\b",
        )
    )
)


class SupportCheck:
    """Whether a paragraph's words come from the passages it cites (module docstring).

    Args:
        tokenizer: Cuts the paragraph and the passages the same way.
    """

    MIN_SHARE: ClassVar[float] = 0.30
    MIN_WORDS: ClassVar[int] = 4
    #: The share of a cited text's words with accents that makes it Vietnamese: every
    #: Vietnamese guide section has more (the lowest, mostly commands, 0.10), and a piece of
    #: code quoting the odd accented word far less.
    VI_SHARE: ClassVar[float] = 0.1

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer

    def share(self, paragraph: str, cited: Sequence[str]) -> float:
        """The share of the paragraph's measured words found in ``cited`` (0..1)."""
        words = self._measured(paragraph, cited)
        if not words:
            return 1.0
        source = set()
        for text in cited:
            source.update(self._tokenizer.words(text))
        return len(words & source) / len(words)

    def supported(self, paragraph: str, cited: Sequence[str]) -> bool:
        """True when ``paragraph`` shares enough of its words with ``cited``."""
        if len(self._measured(paragraph, cited)) < self.MIN_WORDS:
            return True
        return self.share(paragraph, cited) >= self.MIN_SHARE

    def unsupported_numbers(
        self, paragraph: str, cited: Sequence[str], question: str = ""
    ) -> tuple[str, ...]:
        """The counts ``paragraph`` states that no cited text holds (module docstring).

        Args:
            paragraph: One paragraph of the answer, markers as written.
            cited: The texts its markers cite.
            question: The question; its own numbers are never flagged.
        """
        known = _numbers(question)
        for text in cited:
            known |= _numbers(text)
        missing: list[str] = []
        for number in _counts(paragraph):
            if number not in known and number not in missing:
                missing.append(number)
        return tuple(missing)

    @staticmethod
    def of_the_learner(paragraph: str) -> bool:
        """Whether ``paragraph`` states something of the learner's own record (counts, dates,
        a card's state), which only a source can say (ADR-146)."""
        plain = re.sub(r"[^a-z0-9]+", " ", fold(paragraph.lower())).strip()
        return bool(_OF_THE_LEARNER.search(plain))

    def words(self, paragraph: str) -> set[str]:
        """The paragraph's distinct content words, markers and link addresses left out."""
        text = ReplyParser.rewrite_markers(paragraph, set())
        text = _URL.sub(" ", _LINK.sub(r"\1", text.replace("[ANKI]", " ")))
        return set(self._tokenizer.words(text))

    def _measured(self, paragraph: str, cited: Sequence[str]) -> set[str]:
        """The words measured: all of them, or only those written alike in both languages.

        Only alike ones when the paragraph is Vietnamese (accented) and no cited text is.
        """
        words = self.words(paragraph)
        if not _accented(paragraph) or any(self._vietnamese(text) for text in cited):
            return words
        return {word for word in words if word == fold(word)}

    def _vietnamese(self, text: str) -> bool:
        """Whether :attr:`VI_SHARE` of ``text``'s words carry accents."""
        words = self._tokenizer.words(text)
        accented = sum(word != fold(word) for word in words)
        return bool(words) and accented >= self.VI_SHARE * len(words)


def _accented(text: str) -> bool:
    """Whether ``text`` carries accents (Vietnamese, in Omnia's two languages)."""
    return fold(text) != text


def _value(token: str) -> str:
    """A number token as compared: digits without thousands commas, or a word's digits."""
    return _NUMBER_WORDS.get(token) or token.replace(",", "")


def _numbers(text: str) -> set[str]:
    """Every number ``text`` holds, digits or number words, wherever it stands."""
    tokens = (match.group(0) for match in _TOKEN.finditer(text.lower()))
    return {_value(t) for t in tokens if t[0].isdigit() or t in _NUMBER_WORDS}


def _counts(paragraph: str) -> list[str]:
    """The numbers ``paragraph`` states as counts: beside a counted noun or before a marker.

    Years and list ordinals are left out (module docstring).
    """
    markers = ReplyParser.markers(paragraph)
    marked = ReplyParser.rewrite_markers(paragraph, set(markers))
    for marker in markers:
        marked = marked.replace(f"[{marker}]", f" {_MARK} ")
    marked = marked.lower()
    ordinals = {match.start(1) for match in _ORDINAL.finditer(marked)}
    found: list[str] = []
    tokens = list(_TOKEN.finditer(marked))
    for index, match in enumerate(tokens):
        token = match.group(0)
        if not (token[0].isdigit() or token in _NUMBER_WORDS):
            continue
        if match.start() in ordinals or _YEAR.fullmatch(token):
            continue
        after = tokens[index + 1].group(0) if index + 1 < len(tokens) else ""
        before = tokens[index - 1] if index > 0 else None
        labelled = (
            before is not None
            and before.group(0) in _COUNTED
            and ":" in marked[before.end() : match.start()]
        )
        if after in _COUNTED or after == _MARK or labelled:
            found.append(_value(token))
    return found
