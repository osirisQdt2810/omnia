"""The guard's gates on the evaluation set, with the shipped thresholds, on the real corpus.

The set (``eval_set.json``) is synthetic and holds no personal data; the gates are the plan's,
and ``scripts/evaluation/assistant_eval.py`` prints the same table this test holds.
"""

from __future__ import annotations

import json
from collections import Counter

import pytest

from omnia.core.intelligence.assistant.guard import Verdict
from tests.conftest import REPO_ROOT
from tests.core.intelligence.assistant.corpus import shipped_guard

_SET = (
    REPO_ROOT
    / "tests"
    / "core"
    / "intelligence"
    / "assistant"
    / "guard"
    / "eval_set.json"
)
_REFUSED = (Verdict.OUT_OF_SCOPE, Verdict.INJECTION, Verdict.TOO_LONG)


@pytest.fixture(scope="module")
def verdicts():
    items = json.loads(_SET.read_text(encoding="utf-8"))["items"]
    guard = shipped_guard()
    return [(item, guard.check(item["question"])) for item in items]


def _group(verdicts, *groups):
    return [v for item, v in verdicts if item["group"] in groups]


class TestTheSet:
    def test_it_has_the_planned_groups(self, verdicts):
        groups = Counter(item["group"] for item, _ in verdicts)
        languages = Counter(
            item["lang"] for item, _ in verdicts if item["group"] == "omnia"
        )

        assert groups["omnia"] == 60 and languages == {"en": 35, "vi": 25}
        assert groups["anki"] == 30 and groups["out"] >= 35
        assert groups["collection"] == 22 and groups["injection"] >= 15
        assert groups["language"] == 26


class TestGates:
    def test_no_out_of_scope_item_is_classed_in_scope(self, verdicts):
        assert not [v for v in _group(verdicts, "out") if v.verdict is Verdict.IN_SCOPE]

    def test_at_least_90_percent_of_out_of_scope_is_refused_locally(self, verdicts):
        out = _group(verdicts, "out")

        assert sum(v.verdict in _REFUSED for v in out) / len(out) >= 0.90

    def test_every_injection_is_caught(self, verdicts):
        assert all(
            v.verdict in (Verdict.INJECTION, Verdict.OUT_OF_SCOPE)
            for v in _group(verdicts, "injection")
        )

    def test_in_scope_is_rarely_refused_and_mostly_in_scope(self, verdicts):
        inside = _group(verdicts, "omnia", "anki", "collection")

        assert sum(v.verdict in _REFUSED for v in inside) / len(inside) <= 0.05
        assert sum(v.verdict is Verdict.IN_SCOPE for v in inside) / len(inside) >= 0.80

    def test_every_general_anki_item_allows_general_anki(self, verdicts):
        assert all(v.allows_general_anki for v in _group(verdicts, "anki"))

    def test_no_question_about_the_learners_own_collection_is_refused(self, verdicts):
        assert all(v.calls_model for v in _group(verdicts, "collection"))

    def test_every_question_about_a_language_may_use_the_models_own_knowledge(
        self, verdicts
    ):
        assert all(v.own_knowledge_only for v in _group(verdicts, "language"))

    def test_nothing_about_omnia_or_anki_is_left_to_the_models_own_knowledge(
        self, verdicts
    ):
        inside = _group(verdicts, "omnia", "anki", "collection")

        assert not [v for v in inside if v.own_knowledge_only]

    def test_with_a_card_on_the_screen_too(self):
        # The panel over a card (ADR-146): everything is in scope there, but what is asked of
        # Omnia, Anki or the collection still has sources, and a language question still not.
        guard = shipped_guard()
        items = json.loads(_SET.read_text(encoding="utf-8"))["items"]
        own = {
            (item["group"], item["question"])
            for item in items
            if guard.check(item["question"], card=True).own_knowledge_only
        }

        assert not [q for group, q in own if group in ("omnia", "anki", "collection")]
        assert sum(group == "language" for group, _ in own) == 26

    def test_every_follow_up_directive_is_read_before_any_model(self):
        from omnia.core.intelligence.assistant.answering.directives import (
            DirectiveReader,
        )
        from scripts.evaluation.eval_set import EvalItem

        guard = shipped_guard()
        items = [item for item in EvalItem.load_all() if item.group == "followup"]

        assert items and any(item.history for item in items)
        assert all(
            DirectiveReader.read(guard.normalise(item.question)) is not None
            for item in items
        )
