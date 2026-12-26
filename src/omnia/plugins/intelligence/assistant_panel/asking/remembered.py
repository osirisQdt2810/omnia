"""Answers about cards, kept on this computer (:class:`RememberedAnswers`).

A card comes back days later, and the same quick ask about it has the same answer: it is shown at
once, with **Ask again** beside it. An answer is found by everything it was made from: the words
sent (the fields and the selection in them), the note's fields, its note type, where the learner is
in a card asked in steps and the language, so
an edited note, a rewritten prompt or a switched language asks anew. The newest
:attr:`RememberedAnswers.MOST` are kept, the least recently shown dropped first.

They hold the learner's own words, so the file stays on this computer (``user_files``), never
synced. One that cannot be read is an empty one.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant import AssistantReply
from omnia.core.intelligence.assistant.collection import CardQuestion
from omnia.core.intelligence.assistant.conversation_record import ReplyJson

logger = get_logger("assistant_panel")


class RememberedAnswers:
    """Keeps answers by what they were made from (see the module docstring).

    Args:
        path: The file they are kept in.
    """

    MOST: ClassVar[int] = 300
    #: The layout's version, and the prompt's: raised, every older answer is asked again.
    VERSION: ClassVar[int] = 2

    def __init__(self, path: Path) -> None:
        self._path = path
        self._kept: Optional[dict[str, Any]] = None

    @classmethod
    def key(cls, question: CardQuestion, language: str) -> str:
        """What the answer to ``question`` in ``language`` is kept under."""
        card = question.card
        made_from = [
            cls.VERSION,
            question.prompt(),
            card.note_type_id,
            card.template,
            sorted(card.fields.items()),
            card.progress,
            language,
        ]
        text = json.dumps(made_from, ensure_ascii=False)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[AssistantReply]:
        """The answer kept under ``key``, now the most recently shown; None: none is."""
        kept = self._load()
        reply = ReplyJson.load(kept.get(key))
        if reply is not None:
            kept[key] = kept.pop(key)
        return reply

    def put(self, key: str, reply: AssistantReply) -> None:
        """Keep ``reply`` under ``key``, in place of an earlier one."""
        kept = self._load()
        kept.pop(key, None)
        kept[key] = ReplyJson.dump(reply)
        while len(kept) > self.MOST:
            del kept[next(iter(kept))]
        self._save(kept)

    def forget(self, key: str) -> None:
        """Drop the answer kept under ``key``: it is asked again."""
        kept = self._load()
        if kept.pop(key, None) is not None:
            self._save(kept)

    def _load(self) -> dict[str, Any]:
        if self._kept is None:
            try:
                raw = json.loads(self._path.read_text(encoding="utf-8"))
                answers = raw.get("answers") if isinstance(raw, dict) else None
            except FileNotFoundError:
                answers = None
            # A file cut short or edited by hand: the answers are asked again.
            except (OSError, ValueError) as exc:
                logger.warning("assistant_panel: kept answers unreadable: %s", exc)
                answers = None
            self._kept = dict(answers) if isinstance(answers, dict) else {}
        return self._kept

    def _save(self, kept: dict[str, Any]) -> None:
        data = json.dumps(
            {"version": self.VERSION, "answers": kept}, ensure_ascii=False
        )
        beside = self._path.with_suffix(".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            beside.write_text(data, encoding="utf-8")
            os.replace(beside, self._path)
        except OSError as exc:
            logger.warning("assistant_panel: could not keep an answer: %s", exc)
