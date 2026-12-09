"""The "Phrase fix" tool Phrase Check offers Smart Notes."""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.fixing import (
    TOOL_NAME,
    TOOL_SERVICE,
    WRITE_MARKED,
    PhraseFixTool,
    RuleBook,
)
from omnia.plugins.intelligence.phrase_check.wording.correction import parse


def _tool(rules=(), asked=None):
    def correct(sentence):
        if asked is not None:
            asked.append(sentence)
        return parse(
            {"rewritten": sentence.replace("has", "have"), "fixes": []},
            original=sentence,
        )

    return PhraseFixTool(correct, lambda: RuleBook(list(rules)))


class TestRunningIt:
    def test_it_writes_the_corrected_source_into_its_field(self):
        assert _tool().run({"Sentence": "I has it."}, {"source_field": "sentence"}) == (
            "I have it."
        )

    def test_marked_writes_the_changes_marked(self):
        written = _tool().run(
            {"Sentence": "I has it."},
            {"source_field": "Sentence", "write": WRITE_MARKED},
        )

        assert "<span" in written and "have" in written

    def test_no_source_or_an_empty_one_makes_nothing_and_costs_nothing(self):
        asked: list = []
        tool = _tool(asked=asked)

        assert tool.run({"Sentence": ""}, {"source_field": "Sentence"}) == ""
        assert tool.run({"Sentence": "x"}, {}) == ""
        assert asked == []

    def test_it_reads_the_field_it_names(self):
        assert PhraseFixTool.referenced_fields({"source_field": " A "}) == ["A"]
        assert PhraseFixTool.referenced_fields({}) == []


class TestItsDeclaration:
    def test_it_is_published_under_smart_notes_prefix(self):
        assert TOOL_SERVICE == "smart_notes.tool." + TOOL_NAME

    def test_the_source_field_is_required_and_a_field_picker(self):
        assert "source_field" in PhraseFixTool.required_params
        schema = PhraseFixTool.params_model.schema()["properties"]
        assert schema["write"]["enum"] == ["corrected", "marked"]


class TestPrefill:
    def test_each_rule_prefills_its_note_type_by_dest_field(self):
        rules = [
            {"note_type": "Basic", "source_field": "Front", "dest_field": "Fixed"},
            {"note_type": "Basic", "source_field": "Back", "dest_field": "Back2"},
        ]

        prefill = _tool(rules).prefill()

        assert [entry["field"] for entry in prefill["Basic"]] == ["Fixed", "Back2"]
        assert prefill["Basic"][0]["params"] == {
            "source_field": "Front",
            "write": "corrected",
        }
