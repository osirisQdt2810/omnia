"""Lines translated by a text model (:class:`LineTranslator`). Pure.

A film's lines are short and lean on each other, so they are sent together, numbered, with a few
of the lines before them to read. The answer is taken by number (ADR-017): a line the model skipped
is asked for once more and then stays without Vietnamese, and never gets its neighbour's.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Protocol

from omnia.plugins.samples.sample.movie_listening.add_film.lines import FilmLine

#: Lines sent in one request, and lines before them sent to be read only.
_BATCH, _BEFORE = 40, 6
_OBJECT = re.compile(r"\{.*\}", re.S)

_SYSTEM = (
    "You translate film dialogue from English into Vietnamese subtitles. Write what a "
    "Vietnamese speaker would say in that scene: natural, short, with the pronouns the "
    "characters' relationship calls for. Keep names. Translate each line by itself, even when "
    "a sentence runs over several lines."
)


_TALK_SYSTEM = (
    "You translate a podcast from English into Vietnamese. Write what a Vietnamese speaker would "
    "say when talking to a friend about it: natural and short. Keep names. Translate each line by "
    "itself, even when a sentence runs over several lines."
)


class TextGenerator(Protocol):
    """What a text model does here."""

    def generate_text(self, prompt: str, *, system: str) -> str: ...


class LineTranslator:
    """Puts Vietnamese under lines.

    Args:
        model: The text model.
        film: The film's name, for the model to know who is speaking.
        talk: Whether it is a podcast: people talking, with nothing to see.
        check: Called between two requests; raises to stop (the learner cancelled).
    """

    def __init__(
        self,
        model: TextGenerator,
        film: str = "",
        *,
        talk: bool = False,
        check: Callable[[], None] = lambda: None,
    ) -> None:
        self._model = model
        self._film = film
        self._talk = talk
        self._check = check

    def translate(
        self,
        lines: Sequence[FilmLine],
        on_done: Callable[[int, int], None] = lambda _done, _all: None,
    ) -> list[FilmLine]:
        """``lines`` with a Vietnamese line under each one that has none.

        Raises:
            ProviderError: The model failed.
        """
        wanted = [index for index, line in enumerate(lines) if not line.vi]
        found: dict[int, str] = {}
        for at in range(0, len(wanted), _BATCH):
            batch = wanted[at : at + _BATCH]
            found |= self._ask(lines, batch)
            missing = [index for index in batch if index not in found]
            if missing:
                found |= self._ask(lines, missing)
            on_done(min(at + _BATCH, len(wanted)), len(wanted))
        return [
            replace(line, vi=found[index]) if index in found else line
            for index, line in enumerate(lines)
        ]

    def _ask(self, lines: Sequence[FilmLine], batch: Sequence[int]) -> dict[int, str]:
        self._check()
        reply = self._model.generate_text(
            self._prompt(lines, batch), system=_TALK_SYSTEM if self._talk else _SYSTEM
        )
        return self.read(reply, batch)

    def _prompt(self, lines: Sequence[FilmLine], batch: Sequence[int]) -> str:
        before = lines[max(0, batch[0] - _BEFORE) : batch[0]]
        rows = {str(index + 1): lines[index].text for index in batch}
        label = "Podcast episode" if self._talk else "Film"
        parts = [f"{label}: {self._film}"] if self._film else []
        if before:
            parts.append(
                "Said just before (do not translate):\n"
                + "\n".join(line.text for line in before)
            )
        parts.append(
            "Translate the value of every key. Answer with one JSON object that has exactly "
            "the same keys and the Vietnamese as values, and nothing else.\n"
            + json.dumps(rows, ensure_ascii=False, indent=0)
        )
        return "\n\n".join(parts)

    @staticmethod
    def read(reply: str, batch: Sequence[int]) -> dict[int, str]:
        """The translations in ``reply``, by the line's position; what does not read is left
        out."""
        found = _OBJECT.search(reply)
        try:
            data = json.loads(found.group(), strict=False) if found else {}
        except ValueError:
            return {}
        asked = {str(index + 1): index for index in batch}
        return {
            asked[key]: " ".join(value.split())
            for key, value in data.items()
            if key in asked and isinstance(value, str) and value.strip()
        }
