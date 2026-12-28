"""The items typed on the back: each op acts only from the reviewer on screen (TODO 78)."""

from __future__ import annotations

from typing import Any

from omnia.plugins.reviewing.voice_answer.panel.answer_by import AnswerBy
from omnia.plugins.reviewing.voice_answer.reviewer.typed_ops import TypedOps

_REVIEWER = object()


class _Back:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    def typed(self, text: str) -> dict:
        self.calls.append(("typed", text))
        return {"ok": True, "right": True, "compare": ""}

    def typing_focus(self, focused: bool) -> None:
        self.calls.append(("focus", focused))


def _ops(back: Any, switch: AnswerBy) -> dict:
    return TypedOps(
        lambda: back, switch, lambda context: context is _REVIEWER
    ).handlers()


class TestTypedOps:
    def test_enter_is_judged_by_the_back(self):
        back = _Back()

        reply = _ops(back, AnswerBy())["typed"]({"text": "fearless"}, _REVIEWER)

        assert reply["right"] and back.calls == [("typed", "fearless")]

    def test_focus_is_told_to_the_back(self):
        back = _Back()

        _ops(back, AnswerBy())["typed_focus"]({"focused": True}, _REVIEWER)
        _ops(back, AnswerBy())["typed_focus"]({"focused": "yes"}, _REVIEWER)

        assert back.calls == [("focus", True), ("focus", False)]

    def test_the_bars_switch_flips_the_way(self):
        switch = AnswerBy()

        assert _ops(_Back(), switch)["answer_by"]({}, _REVIEWER) == {"ok": True}
        assert switch.keyboard()

    def test_from_elsewhere_every_op_is_refused(self):
        back, switch = _Back(), AnswerBy()
        ops = _ops(back, switch)

        for op in ("typed", "typed_focus", "answer_by"):
            assert ops[op]({"text": "x", "focused": True}, object()) == {"ok": False}
        assert back.calls == [] and not switch.keyboard()

    def test_with_the_feature_off_every_op_refuses(self):
        ops = TypedOps(lambda: None, AnswerBy(), lambda _c: True).handlers()

        assert all(ops[op]({}, _REVIEWER) == {"ok": False} for op in ops)
