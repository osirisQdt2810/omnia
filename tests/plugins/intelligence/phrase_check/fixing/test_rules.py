"""The rules model: read tolerantly, validated before a save, edited by merging."""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.fixing import (
    WHEN_OVERWRITE,
    WHEN_SKIP,
    WRITE_CORRECTED,
    WRITE_MARKED,
    FixRule,
    RuleBook,
)

_RAW = {
    "note_type": "Basic",
    "source_field": "Sentence",
    "dest_field": "Sentence (fixed)",
    "write": WRITE_MARKED,
    "when_filled": WHEN_OVERWRITE,
}


class TestReadingARule:
    def test_a_stored_table_round_trips(self):
        rule = FixRule.from_raw(_RAW)

        assert rule is not None
        assert rule.to_raw() == _RAW
        assert rule.marks_changes and rule.overwrites

    def test_an_unknown_value_reads_as_the_default(self):
        rule = FixRule.from_raw({**_RAW, "write": "sparkly", "when_filled": "maybe"})

        assert rule.write == WRITE_CORRECTED
        assert rule.when_filled == WHEN_SKIP

    def test_a_table_without_its_names_is_no_rule(self):
        assert FixRule.from_raw({**_RAW, "dest_field": ""}) is None
        assert FixRule.from_raw("not a table") is None


class TestValidation:
    def test_source_and_dest_must_differ(self):
        rule = FixRule("Basic", "Sentence", "sentence")

        assert "different" in rule.problem(["Sentence"])

    def test_both_fields_must_exist_on_the_note_type(self):
        rule = FixRule("Basic", "Sentence", "Fixed")

        assert "no field Fixed" in rule.problem(["Sentence", "Back"])
        assert rule.problem(["Sentence", "Fixed"]) is None

    def test_a_note_type_and_two_fields_are_needed(self):
        assert "note type" in FixRule("", "a", "b").problem()
        assert "field" in FixRule("Basic", "", "b").problem()

    def test_the_vietnamese_says_it_too(self):
        problem = FixRule("Basic", "A", "A").problem()

        assert problem.vi


class TestTheRuleBook:
    def test_an_unreadable_entry_is_kept_but_not_listed(self):
        book = RuleBook(["junk", _RAW])

        assert [index for index, _ in book.entries()] == [1]
        assert book.removed(1) == ["junk"]

    def test_saving_over_a_rule_keeps_keys_this_build_does_not_know(self):
        book = RuleBook([{**_RAW, "from_the_future": 1}])

        saved = book.saved(FixRule("Basic", "Sentence", "Other"), 0)

        assert saved[0]["dest_field"] == "Other"
        assert saved[0]["from_the_future"] == 1

    def test_a_new_rule_is_added_at_the_end(self):
        saved = RuleBook([_RAW]).saved(FixRule("Cloze", "Text", "Extra"))

        assert len(saved) == 2 and saved[1]["note_type"] == "Cloze"

    def test_two_rules_may_not_write_one_field(self):
        book = RuleBook([_RAW])
        clash = FixRule("Basic", "Back", "sentence (FIXED)")

        assert "already writes" in book.conflict(clash)
        assert book.conflict(clash, index=0) is None  # editing the rule itself
        assert book.conflict(FixRule("Other", "Back", "Sentence (fixed)")) is None

    def test_rules_are_found_by_note_type(self):
        book = RuleBook([_RAW, {**_RAW, "note_type": "Cloze"}])

        assert [rule.note_type for rule in book.for_note_type("Cloze")] == ["Cloze"]

    def test_anything_but_a_list_is_no_rules(self):
        assert RuleBook({"a": 1}).rules() == []
        assert RuleBook(None).saved(FixRule("B", "x", "y")) == [
            FixRule("B", "x", "y").to_raw()
        ]
