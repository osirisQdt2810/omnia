"""The rows of a scene's note, as the card reads them and the learner corrects them.

Pure: no ``aqt``/``anki``. A field holds one row a line of the editor, its parts between bars.

- ``film_line``: :class:`FilmLine`, one line with its times and its words' times.
- ``lines``: :class:`NoteLines`, the Lines, Words and Check fields; :func:`clock`.
- ``rows``: :class:`FieldRows`, a field's text cut into rows and parts, and back.
- ``ipa``: :class:`IpaRows`, how each line is said.
- ``quiz``: :class:`SceneQuestion` and :class:`QuizRows`, the questions about the scene.
- ``talk``: :class:`SceneTalk`, what a chat about the scene opens with.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.scene.fields.film_line import FilmLine
from omnia.plugins.samples.sample.movie_listening.scene.fields.ipa import IpaRows
from omnia.plugins.samples.sample.movie_listening.scene.fields.lines import (
    NoteLines,
    clock,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields.quiz import (
    QuizRows,
    SceneQuestion,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields.rows import FieldRows
from omnia.plugins.samples.sample.movie_listening.scene.fields.talk import SceneTalk

__all__ = [
    "FieldRows",
    "FilmLine",
    "IpaRows",
    "NoteLines",
    "QuizRows",
    "SceneQuestion",
    "SceneTalk",
    "clock",
]
