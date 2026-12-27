"""A model's reply as a teacher's note: :class:`NoteReply`.

Nothing in it is taken on trust. A tick counts only with the learner's own words behind it: a
reply that ticks a check and quotes nothing they said is not believed, and its ticks are left to
the learner. A "better version" that keeps none of their words is a model answer, not theirs, and
is left out.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.intelligence.providers.llm import JsonReply, ReplyError
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.shared_features.teacher_note.asking.request import (
    NoteRequest,
)

_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
#: What stands for words left out of a quote.
_LEFT_OUT = re.compile(r"\.\.\.|…")
_UNPROVEN = Text(
    "The model ticked something your answer does not say, so the ticks are yours to set.",
    "Model đã đánh dấu điều câu trả lời của bạn không nói, nên bạn hãy tự đánh dấu.",
)


@dataclass(frozen=True)
class NoteReply:
    """What the model said of one answer.

    Attributes:
        ticks: Each check met or not; None when they cannot be believed.
        good: What was good.
        fix: The one thing to fix, or the first of them.
        better: The learner's answer said better, the changed words between ``**``.
        error: Why :attr:`ticks` is None (a ``Text``), or ``""``.
        more: The other things to fix, where the note may name several.
    """

    ticks: Optional[tuple[bool, ...]]
    good: str
    fix: str
    better: str
    error: str = ""
    more: tuple[str, ...] = ()

    @classmethod
    def parse(cls, reply: str, request: NoteRequest) -> NoteReply:
        """Read ``reply`` to ``request``.

        Raises:
            ReplyError: no JSON object, or not one entry for each check.
        """
        data = JsonReply.object(reply, "checks")
        rows = data.get("checks")
        if not isinstance(rows, list) or len(rows) != len(request.checks):
            raise ReplyError(
                Text(
                    "the reply does not answer each check",
                    "câu trả lời không xét đủ từng mục",
                )
            )
        ticks = [cls._tick(row, request.text) for row in rows]
        believed = None not in ticks
        better = JsonReply.line(data.get("better"))
        fix, *more = cls._fixes(data.get("fix"), request.style.fixes) or [""]
        return cls(
            tuple(tick is True for tick in ticks) if believed else None,
            JsonReply.line(data.get("good")),
            fix,
            better if cls._reuses(better, request) else "",
            "" if believed else _UNPROVEN,
            tuple(more),
        )

    @staticmethod
    def _fixes(said: Any, most: int) -> list[str]:
        """What to fix, one line each, no more than ``most``: a model may name one where a list
        was asked for, and a list where one was."""
        lines = map(JsonReply.line, said if isinstance(said, list) else [said])
        return [line for line in lines if line][:most]

    @staticmethod
    def _tick(row: Any, own: str) -> Optional[bool]:
        """One check: met, not met, or None: ticked with no words of the learner's for it."""
        if not isinstance(row, Mapping) or row.get("met") is not True:
            return False
        quote = str(row.get("quote") or "")
        parts = [part for part in _LEFT_OUT.split(quote) if _WORD.search(part)]
        found = parts and all(
            JsonReply.quotes(part.strip(" .,"), own) for part in parts
        )
        return True if found else None

    @staticmethod
    def _reuses(better: str, request: NoteRequest) -> bool:
        words = [word.lower() for word in _WORD.findall(better)]
        said = {word.lower() for word in _WORD.findall(request.text)}
        return bool(words) and (
            sum(word in said for word in words) >= request.style.own_words * len(words)
        )

    def payload(self) -> dict[str, Any]:
        """As whoever asked reads it: ``{ticks, good, fix, better, error}``, and ``more``
        when there is more to fix."""
        return {
            "ticks": list(self.ticks) if self.ticks is not None else None,
            "good": self.good,
            "fix": self.fix,
            "better": self.better,
            "error": self.error,
            **({"more": list(self.more)} if self.more else {}),
        }
