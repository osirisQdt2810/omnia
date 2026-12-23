"""The evaluation set: the synthetic questions and the outcome each should get (:class:`EvalItem`)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scripts import REPO_ROOT

EVAL_SET = (
    REPO_ROOT
    / "tests"
    / "core"
    / "intelligence"
    / "assistant"
    / "guard"
    / "eval_set.json"
)


@dataclass(frozen=True)
class EvalItem:
    """One question of the set, and what it should get."""

    id: str
    group: str
    lang: str
    question: str
    local: str
    final: str
    #: The guide keys an answer to it must be shown (retrieval's gate); empty for most.
    guides: tuple[str, ...] = ()
    #: The agent's evaluation (ADR-070): per round, the tool calls a careful model makes
    #: (``(name, arguments)``); empty for most.
    plan: tuple[tuple[tuple[str, dict[str, Any]], ...], ...] = ()
    #: What the agent's answer must state (each found in a source line it was shown).
    truths: tuple[str, ...] = ()
    #: The learner's earlier messages, asked first in order (a follow-up directive's
    #: conversation, ADR-137); empty for most.
    history: tuple[str, ...] = ()

    @classmethod
    def load_all(cls, path: Path = EVAL_SET) -> list[EvalItem]:
        """The evaluation set's items."""
        data = json.loads(path.read_text(encoding="utf-8"))
        return [
            cls(
                **{
                    **item,
                    "guides": tuple(item.get("guides", ())),
                    "plan": tuple(
                        tuple((str(name), dict(args)) for name, args in calls)
                        for calls in item.get("plan", ())
                    ),
                    "truths": tuple(item.get("truths", ())),
                    "history": tuple(item.get("history", ())),
                }
            )
            for item in data["items"]
        ]
