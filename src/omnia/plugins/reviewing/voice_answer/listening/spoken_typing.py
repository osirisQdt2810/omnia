"""What a spoken answer is typed into a card's ``{{type:}}`` box as (pure).

The box is compared character by character (Anki's own comparison, and Answer Grading's), so a
number said in words would never match the card: "zero point two five" is not "0.25". When the
card's answer is a number, :class:`SpokenTyping` writes a spoken number the way the card writes
it: the card's own text when the two are the same value ("one quarter" for a card that says
"1/4"), otherwise the value in digits, with the card's decimal mark. Any other answer is typed as
it was said: a word that happens to be a number ("one" for "one") stays a word, and, with
``tidy`` on ("Ignore capitalisation and end punctuation from speech"), it takes the card's own
casing wherever its letters match the card's, and loses an end mark (. ! ?) the card's answer
does not end with: "Knitting needle." for "knitting needle" is typed "knitting needle".

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import math
import re

from omnia.core.reviewer.voice_input import SpokenNumber


class SpokenTyping:
    """Writes what was said the way the card's typed answer is written.

    Args:
        language: The answer's language (``"vi"`` reads and writes a comma as the decimal mark).
        tidy: Match the card's casing letter by letter and drop an end mark it does not have.
    """

    def __init__(self, language: str = "", *, tidy: bool = False) -> None:
        self._numbers = SpokenNumber(language)
        self._tidy = tidy

    def text_for(self, said: str, expected: str) -> str:
        """``said`` as it goes in the box, given the card's answer ``expected``."""
        wanted = self._numbers.parse(expected)
        value = self._numbers.parse(said) if wanted is not None else None
        if wanted is None or value is None:
            return _tidied(said, expected) if self._tidy else said
        if math.isclose(value, wanted, rel_tol=1e-9, abs_tol=1e-12):
            return expected.strip()
        return _digits(value, comma="," in expected and "." not in expected)


def _tidied(said: str, expected: str) -> str:
    """``said`` in ``expected``'s casing where their letters match, without an end mark
    ``expected`` does not end with, trimmed."""
    said, expected = said.strip(), expected.strip()
    if not expected.endswith(_END_MARKS):
        said = said.rstrip("".join(_END_MARKS)).rstrip()
    cased = (
        mine if mine.lower() != theirs.lower() else theirs
        for mine, theirs in zip(said, expected, strict=False)
    )
    return "".join(cased) + said[len(expected) :]


def _digits(value: float, *, comma: bool) -> str:
    """``value`` in plain digits (no exponent, no trailing zeros), with the card's mark."""
    text = f"{value:.10f}".rstrip("0").rstrip(".")
    if text in ("-0", ""):
        text = "0"
    return text.replace(".", ",") if comma else text


# --- what a speech model heard, as a learner would have typed it ---------------------------
# A speech model writes prose: it capitalises nothing it was not told to, but it punctuates, and
# it ends a sentence with a full stop the learner never "typed". Anki's typed-answer comparison
# counts that stop as a wrong character, so it is removed, and nothing else is changed, because
# every further rewrite is a guess about what the learner meant.

_SPACES = re.compile(r"\s+")
#: The marks a speech model ends a sentence with, which a tidy answer drops unless the card's
#: answer ends with one too.
_END_MARKS = (".", "!", "?", "…", "。")
#: Sentence-final dots only (a full stop, an ellipsis, a CJK full stop). ``?`` and ``!`` stay:
#: an answer that is a question ("How are you?") is typed with its mark.
_TRAILING_STOPS = ".…。"
#: What a speech model puts before a word it barely heard ("…. mat", "... slipper"): dots and
#: ellipses, with the spaces between them; never the point of a number (".5") (ADR-117).
_LEADING_DOTS = re.compile(r"^(?:[\s…]|\.(?!\d))+")

_WORD = re.compile(r"[\w'’-]+")


class StuckRun:
    """What a speech model writes for a sound with no words in it: it repeats itself, alone ("You
    can chop chop chop chop chop…") or after an answer ("Paris. Thank you. Thank you. …"). Nobody
    answers a card so: the same few words said :data:`TIMES` or more in a row are taken out, and
    what was said around them stays."""

    #: The most words that repeat as one, and how often in a row makes a run.
    MOST_WORDS = 4
    TIMES = 5

    @classmethod
    def cut(cls, text: str) -> str:
        """``text`` without its stuck runs."""
        words = list(_WORD.finditer(text))
        said = [word.group().casefold() for word in words]
        kept, at, index = [], 0, 0
        while index < len(said):
            length = cls._run(said[index:])
            if length:
                kept.append(text[at : words[index].start()])
                after = index + length
                at = words[after].start() if after < len(words) else len(text)
            index += length or 1
        return "".join([*kept, text[at:]]).strip()

    @classmethod
    def _run(cls, said: list[str]) -> int:
        """How many words the run ``said`` opens with has (0: it opens with none)."""
        for size in range(1, cls.MOST_WORDS + 1):
            times = 1
            while said[times * size : (times + 1) * size] == said[:size]:
                times += 1
            if times >= cls.TIMES:
                return times * size
        return 0


class TranscriptCleaner:
    """Trivial normalisation of a transcript before it is used as a typed answer."""

    def clean(self, text: str) -> str:
        """Collapse whitespace, and drop leading dots and ellipses, sentence-final full stops
        and what a stuck model repeats (:class:`StuckRun`): "…. mat" is "mat", both where it
        is matched and where "Heard" shows it.

        Args:
            text: The raw transcript.

        Returns:
            The cleaned text; ``""`` for silence.
        """
        collapsed = _LEADING_DOTS.sub("", _SPACES.sub(" ", text or "").strip())
        collapsed = StuckRun.cut(collapsed)
        return collapsed.rstrip(_TRAILING_STOPS).rstrip()
