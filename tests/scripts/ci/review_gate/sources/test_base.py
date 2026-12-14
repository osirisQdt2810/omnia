"""Tests for the template every reviewer follows (:class:`ReviewSource`)."""

from __future__ import annotations

from review_gate.findings.finding import RawFinding
from review_gate.sources.base import Decided, ReviewSource
from review_gate.verdict.outcome import APPROVE, BLOCKING, Outcome


class Scripted(ReviewSource):
    """A source whose steps are recorded."""

    NAME = "scripted"
    SEVERITIES = {"p1": "Major", "p2": "Minor"}

    def __init__(self, early: Outcome | None = None) -> None:
        self.steps: list[str] = []
        self._early = early

    def fetch(self):
        self.steps.append("fetch")
        if self._early is not None:
            raise Decided(self._early)
        return ["P1", "P2"]

    def parse(self, raw):
        self.steps.append("parse")
        return [RawFinding("a.py", 1, level, "t", "b") for level in raw]

    def conclude(self, raw, findings):
        self.steps.append("conclude")
        blocking = [f for f in findings if f.severity == "Major"]
        return Outcome(BLOCKING if blocking else APPROVE, "done")


class TestTheTemplate:
    def test_the_steps_run_in_order_and_labels_are_normalised(self):
        source = Scripted()
        assert source().verdict == BLOCKING
        assert source.steps == ["fetch", "parse", "conclude"]

    def test_an_early_decision_ends_the_review(self):
        source = Scripted(early=Outcome.fall_through("no key"))
        outcome = source()
        assert outcome.verdict is None and outcome.reason == "no key"
        assert source.steps == ["fetch"]

    def test_an_unknown_label_is_kept(self):
        finding = RawFinding("a.py", 1, "weird", "t", "b")
        assert Scripted().normalise(finding).severity == "weird"
