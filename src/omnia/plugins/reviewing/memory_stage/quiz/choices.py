"""A field of written wrong options, in the three shapes people write them (:class:`ChoiceList`)."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any, Optional

from omnia.core.language.notes.text import normalize
from omnia.plugins.reviewing.memory_stage.quiz.text import (
    PIPE_SPLIT,
    SPACES,
    AnswerText,
)


class ChoiceList:
    """Reads the wrong options a choices field holds.

    Three shapes are read, the first that applies:

    * JSON: a list, an object with an ``options`` list, or AnkiVocabulary's quiz field
      ``{"usage": {"options": [...]}}``;
    * ``give in || give out || take up``;
    * one option per line.
    """

    @classmethod
    def parse(cls, text: str) -> Optional[list[str]]:
        """The options, deduplicated in order; ``[]`` for an empty field; None: unreadable.

        Unreadable means the field was written but yields nothing usable: JSON that does not
        parse, or parses without an options list. The setup check counts those.
        """
        stripped = text.strip()
        if not stripped:
            return []
        if stripped[0] in "[{":
            return cls._from_json(stripped)
        if "||" in stripped:
            parts = PIPE_SPLIT.split(stripped)
        else:
            parts = stripped.splitlines()
        options = cls._clean(parts)
        return options or None

    @classmethod
    def _from_json(cls, text: str) -> Optional[list[str]]:
        try:
            data: Any = json.loads(text)
        except ValueError:
            return None
        if isinstance(data, dict):
            usage = data.get("usage")
            data = data.get(
                "options", usage.get("options") if isinstance(usage, dict) else None
            )
        if not isinstance(data, list):
            return None
        options = cls._clean(item for item in data if isinstance(item, str))
        return options or None

    @staticmethod
    def _clean(parts: Iterable[str]) -> list[str]:
        seen: set[str] = set()
        options = []
        for part in parts:
            option = SPACES.sub(" ", part).strip()
            key = normalize(option)
            if key and key not in seen:
                seen.add(key)
                options.append(option)
        return options

    @staticmethod
    def without_answer(options: Iterable[str], answer: AnswerText) -> list[str]:
        """``options`` minus every one that IS the answer (any accepted spelling, any case)."""
        accepted = answer.accepted()
        return [option for option in options if normalize(option) not in accepted]
