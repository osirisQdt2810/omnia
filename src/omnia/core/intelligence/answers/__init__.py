"""Answers a model already gave, remembered so the same question is not paid for twice.

A feature says what makes two questions one (its key: ``text`` and ``digest()``); this keeps the
answers, forgets the old ones, and stores them.

- ``cache``: :class:`AnswerCache`, the answers by question; :class:`Remembered`, one of them.
- ``store``: :class:`AnswerFile`, one JSON file under ``user_files/``.

Pure: no ``aqt``/``anki``, no HTTP.
"""

from __future__ import annotations

from omnia.core.intelligence.answers.cache import AnswerCache, Question, Remembered
from omnia.core.intelligence.answers.store import AnswerFile

__all__ = ["AnswerCache", "AnswerFile", "Question", "Remembered"]
