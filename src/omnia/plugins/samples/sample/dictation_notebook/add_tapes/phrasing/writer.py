"""Key phrases and titles from a text model (:class:`PhraseWriter`). Pure."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import ClassVar, Protocol

from omnia.core.language.spelling import WrittenWord
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.phrasing.phrase_rule import (
    PhraseRule,
)


class TextGenerator(Protocol):
    """What a text model does here."""

    def generate_text(self, prompt: str, *, system: str) -> str: ...


@dataclass(frozen=True)
class Named:
    """What was chosen for one tape: its title (``""``: none good enough) and, for each letter,
    the phrases to write (none: the rule's stand in)."""

    title: str = ""
    phrases: Mapping[str, tuple[str, ...]] = field(default_factory=dict)


class PhraseWriter:
    """Asks a text model, and keeps only what holds.

    Args:
        model: The text model.
        check: Called between two requests; raises to stop (the learner cancelled).
    """

    #: Tapes sent in one request.
    BATCH: ClassVar[int] = 12
    _TITLE: ClassVar[int] = 40
    _OBJECT: ClassVar[re.Pattern[str]] = re.compile(r"\{.*\}", re.S)
    _SYSTEM: ClassVar[str] = (
        "You prepare dictation for someone learning English. For each sentence you choose the "
        "words worth learning to hear and to use: a verb with its object or place, or a fixed "
        'pair of words ("washing a boat", "leaning against the wall", "is being repaired"). '
        "Never only a small word, a person or a pronoun."
    )

    def __init__(
        self, model: TextGenerator, *, check: Callable[[], None] = lambda: None
    ) -> None:
        self._model = model
        self._check = check

    def write(
        self,
        tapes: Sequence[Mapping[str, str]],
        on_done: Callable[[int, int], None] = lambda _done, _all: None,
    ) -> list[Named]:
        """What is chosen for each of ``tapes`` (``{letter: line}``), in order.

        Raises:
            ProviderError: The model failed.
        """
        named: list[Named] = []
        for at in range(0, len(tapes), self.BATCH):
            self._check()
            batch = tapes[at : at + self.BATCH]
            reply = self._model.generate_text(self._prompt(batch), system=self._SYSTEM)
            found = self._read(reply)
            named += [
                self._kept(tape, found.get(str(number), {}))
                for number, tape in enumerate(batch, 1)
            ]
            on_done(len(named), len(tapes))
        return named

    def _prompt(self, batch: Sequence[Mapping[str, str]]) -> str:
        rows = {str(number): dict(tape) for number, tape in enumerate(batch, 1)}
        return (
            "Below are tapes by number. Each has a few sentences said about one picture, by "
            'letter. For every tape write {"title": 2 to 5 words that say what kind of place or '
            "scene it is, with none of the words you choose below, "
            '"phrases": {letter: [phrase]}}. A phrase is 2 to 7 words copied exactly from its '
            f"sentence, in their order. A sentence of {PhraseRule.LONG} words or more gets a "
            "second phrase of 1 to 3 words from another part of it. Never the whole sentence. "
            "Answer with one JSON object that has exactly the same numbers and letters, and "
            "nothing else.\n" + json.dumps(rows, ensure_ascii=False, indent=0)
        )

    @classmethod
    def _read(cls, reply: str) -> dict[str, dict[str, object]]:
        found = cls._OBJECT.search(reply)
        try:
            data = json.loads(found.group(), strict=False) if found else {}
        except ValueError:
            return {}
        return {str(k): v for k, v in data.items() if isinstance(v, dict)}

    @classmethod
    def _kept(cls, tape: Mapping[str, str], said: Mapping[str, object]) -> Named:
        chosen = said.get("phrases")
        if not isinstance(chosen, dict):
            chosen = {}
        phrases: dict[str, tuple[str, ...]] = {}
        for letter, line in tape.items():
            asked = chosen.get(letter)
            words = [asked] if isinstance(asked, str) else asked
            good = cls._good(line, words if isinstance(words, list) else [])
            if good:
                phrases[letter] = good
        return Named(cls._title(said.get("title"), phrases), phrases)

    @staticmethod
    def _good(line: str, asked: Sequence[object]) -> tuple[str, ...]:
        """The first phrase, and the second when the line is long enough for one."""
        texts = [p for p in asked if isinstance(p, str)]
        if not texts or not PhraseRule.fits(line, texts[0]):
            return ()
        marked = PhraseRule.mark(line, texts[:1])
        if (
            len(texts) > 1
            and len(line.split()) >= PhraseRule.LONG
            and PhraseRule.fits(line, texts[1], second=True)
            and PhraseRule.mark(marked, texts[1:2]) != marked
        ):
            return texts[0], texts[1]
        return (texts[0],)

    @classmethod
    def _title(cls, title: object, phrases: Mapping[str, tuple[str, ...]]) -> str:
        """``title`` when it is short and gives no blank away."""
        text = (
            " ".join(title.replace("|", "/").split()) if isinstance(title, str) else ""
        )
        text = text.strip(" .\"'")
        blanks = [
            w for ps in phrases.values() for p in ps for w in p.split() if len(w) > 3
        ]
        told = any(WrittenWord.same(b, w) for b in blanks for w in text.split())
        return "" if told or len(text) > cls._TITLE else text
