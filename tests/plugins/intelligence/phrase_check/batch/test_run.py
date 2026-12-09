"""Checking the selected notes against their rules: what is planned, skipped and failed."""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.phrase_check.batch import FixRun, NoteSnapshot
from omnia.plugins.intelligence.phrase_check.checking.checker import PhraseCheckError
from omnia.plugins.intelligence.phrase_check.fixing import RuleBook
from omnia.plugins.intelligence.phrase_check.wording.correction import parse

_RULES = RuleBook(
    [{"note_type": "Basic", "source_field": "Sentence", "dest_field": "Fixed"}]
)


def _fixer(asked: list):
    def correct(sentence):
        asked.append(sentence)
        if sentence == "boom":
            raise PhraseCheckError(Text("no key", "không có key"))
        return parse(
            {"rewritten": sentence.replace("has", "have"), "fixes": []},
            original=sentence,
        )

    return correct


def _note(nid, sentence, fixed="", note_type="Basic"):
    return NoteSnapshot(nid, note_type, {"Sentence": sentence, "Fixed": fixed})


class TestTheRun:
    def test_each_note_is_checked_once_and_its_fix_planned(self):
        asked: list = []
        plan = FixRun(_RULES, _fixer(asked)).check([_note(1, "I has it.")])

        assert asked == ["I has it."]
        assert plan.tally.changed == 1
        assert plan.fixes[0].after == "I have it."
        assert plan.fixes[0].before == "" and plan.fixes[0].source == "I has it."

    def test_no_mistakes_copies_the_source(self):
        plan = FixRun(_RULES, _fixer([])).check([_note(1, "<i>I agree.</i>")])

        assert plan.fixes[0].after == "<i>I agree.</i>"

    def test_a_filled_dest_is_skipped_without_a_model_call(self):
        asked: list = []
        plan = FixRun(_RULES, _fixer(asked)).check([_note(1, "I has it.", "mine")])

        assert asked == [] and plan.tally.skipped == 1 and not plan.fixes

    def test_overwrite_checks_it_anyway(self):
        rules = RuleBook(
            [
                {
                    "note_type": "Basic",
                    "source_field": "Sentence",
                    "dest_field": "Fixed",
                    "when_filled": "overwrite",
                }
            ]
        )
        plan = FixRun(rules, _fixer([])).check([_note(1, "I has it.", "mine")])

        assert plan.fixes[0].before == "mine" and plan.tally.changed == 1

    def test_a_failure_is_counted_and_the_run_goes_on(self):
        plan = FixRun(_RULES, _fixer([])).check([_note(1, "boom"), _note(2, "I has")])

        assert (plan.tally.failed, plan.tally.changed) == (1, 1)
        assert plan.tally.first_failure == "no key"

    def test_a_note_type_without_a_rule_is_not_touched(self):
        run = FixRun(_RULES, _fixer([]))

        assert run.pairs([_note(1, "x", note_type="Cloze")]) == []

    def test_cancel_stops_before_the_next_note(self):
        asked: list = []
        answers = iter([False, True])
        plan = FixRun(_RULES, _fixer(asked)).check(
            [_note(1, "a has"), _note(2, "b has")], cancelled=lambda: next(answers)
        )

        assert asked == ["a has"]
        assert plan.tally.stopped and len(plan.fixes) == 1

    def test_progress_is_reported_after_each_note(self):
        seen: list = []
        FixRun(_RULES, _fixer([])).check(
            [_note(1, "a"), _note(2, "b")],
            report=lambda done, total: seen.append((done, total)),
        )

        assert seen == [(1, 2), (2, 2)]
