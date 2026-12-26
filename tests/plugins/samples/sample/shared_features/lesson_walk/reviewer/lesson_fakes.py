"""A lesson card's page, as its template behaves: it asks, answers and shows idea after idea, and
does what Omnia tells it through ``window.omniaLesson.take``."""

from __future__ import annotations

import json
import re
from typing import Any, Optional

_TAKE = re.compile(r"window\.omniaLesson\.take\((\{.*?\})\); \}")

IDEAS = [
    {"label": "Name", "answer": "Harlow", "accepts": []},
    {"label": "Day", "answer": "Saturday", "accepts": ["Sat"]},
    {"label": "Time", "answer": "7.30", "accepts": ["half past seven"]},
]


class FakePage:
    """The page of the card ``reviewer`` shows.

    Args:
        reviewer: The fake reviewer: the context its messages come from.
        web: The web injector whose router takes them.
        ideas: What the note asks.
    """

    def __init__(self, reviewer: Any, web: Any, ideas: list[dict] = IDEAS) -> None:
        self.reviewer = reviewer
        self.web = web
        self.ideas = ideas
        self.box = ""
        self.pick: Optional[int] = None
        self.index = 0
        self.marks: dict[int, dict] = {}
        self.told: list[dict] = []
        self.replies: list[tuple[str, Any]] = []
        self.line = ""
        reviewer.web.eval = self.receive

    # --- the bridge -----------------------------------------------------------------------
    def send(self, op: str, context: Any = None, **data: Any) -> Any:
        message = {
            "plugin": "lesson_walk",
            "op": op,
            "data": {"card_id": self.reviewer.card.id, **data},
        }
        _handled, reply = self.web._router.dispatch(
            "omnia:" + json.dumps(message), context or self.reviewer
        )
        self.replies.append((op, reply))
        return reply

    def receive(self, js: str) -> None:
        for found in _TAKE.findall(js):
            message = json.loads(found)
            self.told.append(message)
            act = getattr(self, "_on_" + message["type"], None)
            if act is not None:
                act(message)

    def types(self, *skip: str) -> list[str]:
        return [m["type"] for m in self.told if m["type"] not in ("tick", *skip)]

    # --- what the learner sees and does -----------------------------------------------------
    def begin(self) -> Any:
        reply = self.send("begin", ideas=self.ideas)
        if reply and reply.get("ok"):
            self.marks = {mark["index"]: mark for mark in reply["marks"]}
        return reply

    def play_and_ask(self) -> Any:
        """The idea's audio played to its end."""
        return self.send("ask", index=self.index)

    def check(self, *, expired: bool = False) -> Any:
        idea = self.ideas[self.index]
        right = self.box in [idea.get("answer"), *idea.get("accepts", [])]
        reply = self.send(
            "answer",
            index=self.index,
            text=self.box,
            option=self.pick,
            right=right,
            elapsed_ms=4000,
            expired=expired,
        )
        self._show(reply["mark"])
        return reply

    def _show(self, mark: dict) -> None:
        self.marks[mark["index"]] = mark
        self.box, self.pick = "", None
        self.send("shown", index=mark["index"])

    def next(self) -> None:
        waiting = [i for i in range(len(self.ideas)) if i not in self.marks]
        if waiting:
            self.index = waiting[0]
            self.play_and_ask()
            return
        self.line = self.send("finish")["line"]
        self.reviewer._showAnswer()

    # --- what Omnia tells it ------------------------------------------------------------------
    def _on_expire(self, message: dict) -> None:
        assert message["index"] == self.index
        self.check(expired=True)

    def _on_mark(self, message: dict) -> None:
        self._show({key: value for key, value in message.items() if key != "type"})

    def _on_next(self, message: dict) -> None:
        if message["index"] == self.index:
            self.next()
