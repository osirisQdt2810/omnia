"""Scenes given a title and a line on what is happening (:class:`SceneNamer`). Pure.

A card that opens on "Scene 3 of 24" drops the learner in the middle of a film. A text model reads
the scene's lines (and knows most films) and says where we are, for the top of the card.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import replace

from omnia.plugins.samples.sample.movie_listening.add_film.scenes import Scene
from omnia.plugins.samples.sample.movie_listening.add_film.translating.translator import (
    TextGenerator,
)

#: Scenes sent in one request, and how much of each one's lines.
_BATCH, _MOST_TEXT = 12, 1500
#: The longest title and situation kept: they stand in one or two lines on a phone.
_TITLE, _ABOUT = 60, 180
_OBJECT = re.compile(r"\{.*\}", re.S)

_SYSTEM = (
    "You introduce scenes of a film to someone learning English who has not seen it, just before "
    "they watch the scene. Use simple English. Name the characters when the lines or the film "
    "tell you who they are. Never quote or give away what is said, and never invent what you do "
    "not know."
)
_TALK_SYSTEM = (
    "You introduce parts of a podcast episode to someone learning English, just before they "
    "listen to the part. Use simple English. Name the speakers when the lines tell you who they "
    "are. Never quote or give away what is said, and never invent what you do not know."
)
#: What is asked for of a film and of a podcast: its name's label, what it is made of, the sentence.
_FILM_ASKS = ("Film", "scenes of the film", "who is there, where, and what is going on")
_TALK_ASKS = (
    "Podcast episode",
    "parts of the episode",
    "who is talking, and about what",
)


class SceneNamer:
    """Says where the learner is, scene by scene.

    Args:
        model: The text model.
        film: The film's name.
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

    def name(
        self,
        scenes: Sequence[Scene],
        on_done: Callable[[int, int], None] = lambda _done, _all: None,
    ) -> list[Scene]:
        """``scenes`` with a title and a situation; one the model skipped stays without.

        Raises:
            ProviderError: The model failed.
        """
        named: list[Scene] = []
        for at in range(0, len(scenes), _BATCH):
            self._check()
            batch = scenes[at : at + _BATCH]
            reply = self._model.generate_text(
                self._prompt(batch, at), system=_TALK_SYSTEM if self._talk else _SYSTEM
            )
            found = self.read(reply)
            for number, scene in enumerate(batch, at + 1):
                title, about = found.get(str(number), ("", ""))
                named.append(replace(scene, title=title, about=about))
            on_done(len(named), len(scenes))
        return named

    def _prompt(self, batch: Sequence[Scene], at: int) -> str:
        rows = {
            str(number): " / ".join(line.text for line in scene.lines)[:_MOST_TEXT]
            for number, scene in enumerate(batch, at + 1)
        }
        label, pieces, about = _TALK_ASKS if self._talk else _FILM_ASKS
        film = f"{label}: {self._film}\n\n" if self._film else ""
        return (
            f"{film}Below are {pieces}, in order, by number, each with its lines. For "
            'every number write {"title": 2 to 5 words, "about": one sentence of at most 20 '
            f"words: {about}}}. Answer with one JSON object that "
            "has exactly the same keys, and nothing else.\n"
            + json.dumps(rows, ensure_ascii=False, indent=0)
        )

    @staticmethod
    def read(reply: str) -> dict[str, tuple[str, str]]:
        """``{number: (title, about)}`` in ``reply``; what does not read is left out."""
        found = _OBJECT.search(reply)
        try:
            data = json.loads(found.group(), strict=False) if found else {}
        except ValueError:
            return {}
        return {
            str(key): (
                _line(value.get("title"), _TITLE),
                _line(value.get("about"), _ABOUT),
            )
            for key, value in data.items()
            if isinstance(value, dict)
        }


def _line(value: object, longest: int) -> str:
    """``value`` on one line, with no ``|`` (which parts the note's field); ``""`` when it is no
    text, or too long to stand on the card."""
    text = " ".join(value.replace("|", "/").split()) if isinstance(value, str) else ""
    return text if len(text) <= longest else ""
