"""Fakes for the Assistant panel's tests: a card, a session and a surface."""

from __future__ import annotations

from typing import Any

from omnia.core.intelligence.assistant import AssistantReply, ReplyKind
from omnia.core.intelligence.assistant.collection import CardOnScreen


def card(card_id: int = 701, **fields: str) -> CardOnScreen:
    """A vocabulary card."""
    return CardOnScreen(
        note_id=601,
        card_id=card_id,
        note_type_id="17",
        note_type="Vocabulary",
        template="word2mean",
        fields=fields or {"Word": "resilient", "Synonyms": "tough, hardy"},
    )


def answer(text: str = "Tough is informal.") -> AssistantReply:
    """An answer from the model's own knowledge."""
    return AssistantReply(ReplyKind.ANSWER, markdown=text, own_knowledge=True)


class FakeSession:
    """The Assistant's session, as far as the panel reaches it."""

    def __init__(self) -> None:
        self.asked: list[tuple[str, Any]] = []
        self.recalled: list[tuple[str, AssistantReply, str]] = []
        self.kept: list[AssistantReply] = []
        self.busy = False
        self.stops = self.conversations = self.warmed = 0
        self.closed = False
        self.listener: Any = None

    @property
    def replies(self) -> tuple[AssistantReply, ...]:
        return tuple(self.kept)

    @property
    def has_context(self) -> bool:
        return any(
            reply.kind is not ReplyKind.CANCELLED and not reply.kind.refused
            for reply in self.kept
        )

    def attach(self, listener: Any) -> None:
        self.listener = listener

    def warm(self) -> None:
        self.warmed += 1

    def state(self) -> dict[str, Any]:
        return {"thread": [{"question": "q", "reply": {}} for _ in self.kept]}

    def new_conversation(self) -> dict[str, Any]:
        self.conversations += 1
        self.kept = []
        return {}

    def swap(self, record: Any) -> Any:
        before, self.kept = self.kept, list(record or [])
        return before

    def ask(
        self, question: str, *, card: Any = None, talk: Any = None, sent: str = ""
    ) -> dict[str, Any]:
        self.asked.append((question, card or (talk, sent)))
        self.busy = True
        return {"request": len(self.asked)}

    def recall(self, question: str, reply: AssistantReply, *, sent: str = "") -> None:
        self.recalled.append((question, reply, sent))
        self.kept.append(reply)

    def stop(self) -> None:
        self.stops += 1
        self.busy = False

    def close(self) -> None:
        self.closed = True

    def finish(self, reply: AssistantReply) -> None:
        """The answer on its way comes to its end."""
        self.busy = False
        self.kept.append(reply)
        self.listener("final", {"request": len(self.asked), "reply": {}})


class FakeSurface:
    """The panel's page: what was drawn and pushed."""

    def __init__(self) -> None:
        self.opened: list[dict[str, Any]] = []
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.removed = 0

    def open(self, payload: dict[str, Any]) -> None:
        self.opened.append(payload)

    def call(self, method: str, payload: Any = None) -> None:
        self.calls.append((method, payload or {}))

    def remove(self) -> None:
        self.removed += 1


class FakeMic:
    """The panel's microphone."""

    def __init__(self) -> None:
        self.cancels = 0

    def press(self) -> dict[str, Any]:
        return {"phase": "listening"}

    def cancel(self) -> None:
        self.cancels += 1
