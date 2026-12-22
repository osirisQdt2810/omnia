"""The Pronunciation check panel's ops: each acts on the check only from the reviewer on screen."""

from __future__ import annotations

from typing import Any

from omnia.plugins.reviewing.voice_answer.reviewer.check_ops import CheckOps

_REVIEWER = object()


class _Check:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    def __getattr__(self, name: str):
        return lambda *args: self.calls.append((name, args))


def _ops(check: Any) -> dict:
    return CheckOps(lambda: check, lambda context: context is _REVIEWER).handlers()


class TestCheckOps:
    def test_an_op_from_the_reviewer_acts_on_the_check(self):
        check = _Check()

        reply = _ops(check)["pron_say"]({"text": "pounce"}, _REVIEWER)

        assert reply == {"ok": True}
        assert check.calls == [("say", ("pounce",))]

    def test_an_op_from_elsewhere_is_refused(self):
        check = _Check()

        reply = _ops(check)["pron_open"]({}, object())

        assert reply == {"ok": False} and check.calls == []

    def test_with_the_feature_off_every_op_refuses(self):
        assert _ops(None)["pron_close"]({}, _REVIEWER) == {"ok": False}

    def test_a_payload_that_is_not_a_table_reads_as_empty(self):
        check = _Check()

        _ops(check)["pron_recheck"]("junk", _REVIEWER)

        assert check.calls == [("recheck", ("", "", ""))]
