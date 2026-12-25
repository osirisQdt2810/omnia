"""A repeated line, word by word (:class:`LineJudge`): core's word aligner on a film's line. Pure."""

from __future__ import annotations

from dataclasses import dataclass, replace

from omnia.core.intelligence.speech.pronunciation import (
    MATCH,
    SpokenWords,
    WordAligner,
)


@dataclass(frozen=True)
class SaidWord:
    """One word of the line as shown: whether it was heard, and what was heard in its place."""

    text: str
    ok: bool
    heard: str = ""


@dataclass(frozen=True)
class LineVerdict:
    """The line's words in order."""

    words: tuple[SaidWord, ...]

    @property
    def percent(self) -> int:
        """How much of the line was heard, 0 to 100."""
        if not self.words:
            return 0
        return round(100 * sum(word.ok for word in self.words) / len(self.words))


class LineJudge:
    """Compares a line with a transcript."""

    def __init__(self, language: str = "en") -> None:
        self._words = SpokenWords(language)
        self._aligner = WordAligner(self._words)

    def judge(self, line: str, said: str) -> LineVerdict:
        """Which words of ``line`` are in ``said``; a word with no sound of its own (a dash)
        is never wrong."""
        shown = line.split()
        want = [
            replace(token, source=index)
            for index, word in enumerate(shown)
            for token in self._words.of_text(word)
        ]
        missed: dict[int, list[str]] = {}
        for pair in self._aligner.align(want, self._words.of_text(said)).pairs:
            if pair.expected is not None and pair.op != MATCH:
                missed.setdefault(pair.expected.source, []).append(
                    pair.heard.text if pair.heard else ""
                )
        return LineVerdict(
            tuple(
                SaidWord(
                    word,
                    index not in missed,
                    " ".join(filter(None, missed.get(index, []))),
                )
                for index, word in enumerate(shown)
            )
        )
