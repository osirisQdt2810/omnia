"""Tests for the pure review-edit staleness logic (:mod:`...engine.staleness`).

Two questions, each with a trap: what counts as the USER's edit (Omnia's own writes must not,
or a refresh would trigger the next one), and which fields that edit makes stale (the whole
downstream closure through the real rule graph, never the edited fields themselves).
"""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.engine import compile_note_type_rules
from omnia.plugins.intelligence.smart_notes.engine.dependencies.staleness import (
    FieldEdit,
    _is_user_edit,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    stamp,
    to_store,
)


def _row(field, **overrides):
    values = {"field": field, "enabled": True, "type": "text"}
    values.update(overrides)
    return SmartNotesFieldConfig(**values)


def _rules(*rows, base="Word"):
    config = SmartNotesNoteTypeConfig(
        note_type="Vocab", base_field=base, fields=list(rows)
    )
    return compile_note_type_rules(config)


def _stale(edited, *rows, base="Word"):
    return FieldEdit(1, frozenset(edited)).stale_fields(_rules(*rows, base=base))


class TestEditDetection:
    def test_unchanged_note_is_no_edit(self):
        fields = {"Word": "cat", "Meaning": "a pet"}
        assert not FieldEdit.between(1, fields, dict(fields))

    def test_a_text_change_is_an_edit(self):
        edit = FieldEdit.between(1, {"Word": "cat"}, {"Word": "cart"})
        assert edit.fields == frozenset({"Word"})
        assert edit

    def test_re_stamping_the_same_body_is_not_an_edit(self):
        assert not _is_user_edit("a pet", stamp("a pet"))

    def test_a_changed_mark_on_the_same_body_is_not_an_edit(self):
        assert not _is_user_edit("<!--omnia:000000-->a pet", stamp("a pet"))

    def test_omnia_filling_an_empty_field_is_not_an_edit(self):
        # Review pre-generation writes a stamped, untouched value: that is ours, not the user's.
        assert not _is_user_edit("", to_store("a pet", "text"))

    def test_omnia_media_replacing_a_value_is_not_an_edit(self):
        assert not _is_user_edit("", "[sound:omnia-1-Audio.mp3]")
        assert not _is_user_edit("old text", "[sound:omnia-1-Audio-2.mp3]")

    def test_editing_a_stamped_field_with_the_mark_kept_is_an_edit(self):
        stamped = stamp("a pet")
        edited = stamped.replace("a pet", "a small pet")
        assert _is_user_edit(stamped, edited)

    def test_clearing_a_field_is_an_edit(self):
        assert _is_user_edit(stamp("a pet"), "")

    def test_trailing_whitespace_only_is_not_an_edit(self):
        assert not _is_user_edit("a pet", "a pet  \n")

    def test_moving_bold_and_underline_with_the_same_text_is_an_edit(self):
        # The main case: WHICH part of "Meaning (vi, formatted)" is emphasised changed, the
        # visible text did not — the dependents read the markup, so they must follow it.
        before = "<b><u>con mèo</u></b> nhỏ"
        after = "con <b><u>mèo nhỏ</u></b>"
        assert _is_user_edit(before, after)

    def test_removing_formatting_is_an_edit(self):
        assert _is_user_edit("<b>con mèo</b>", "con mèo")

    def test_a_nbsp_and_trailing_break_round_trip_is_not_an_edit(self):
        assert not _is_user_edit("a small cat", "a&nbsp;small\u00a0cat<br>")
        assert not _is_user_edit("a small cat", "a  small cat<br/><div><br></div>")

    def test_a_break_inside_the_text_is_an_edit(self):
        assert _is_user_edit("a small cat", "a small<br>cat")

    def test_a_field_on_one_side_only_is_ignored(self):
        edit = FieldEdit.between(
            1, {"Word": "cat", "Old": "x"}, {"Word": "cat", "New": "y"}
        )
        assert not edit


class TestStaleClosure:
    def test_the_meaning_graph_refreshes_everything_downstream(self):
        rows = (
            _row("Meaning formatted", prompt="explain {{Word}}"),
            # A user tool this device lacks: an unknown chain reads the prompt, so its refs
            # stay edges (the safe direction — see chain_reads_prompt).
            _row(
                "Meaning",
                prompt="{{Meaning formatted}}",
                tools=[FieldToolConfig(tool="user:extract-primary")],
            ),
            _row("Meaning audio", type="tts", prompt="{{Meaning}}"),
            _row("Meaning audio filename", prompt="name of {{Meaning audio}}"),
        )
        assert _stale({"Meaning formatted"}, *rows) == [
            "Meaning",
            "Meaning audio",
            "Meaning audio filename",
        ]

    def test_the_meaning_graph_via_a_tool_param(self):
        rows = (
            _row("Meaning formatted", prompt="explain {{Word}}"),
            _row(
                "Meaning",
                tools=[
                    FieldToolConfig(
                        tool="cloze", params={"sentence_field": "Meaning formatted"}
                    )
                ],
            ),
            _row("Meaning audio", type="tts", prompt="{{Meaning}}"),
        )
        assert _stale({"Meaning formatted"}, *rows) == ["Meaning", "Meaning audio"]

    def test_the_example_graph_refreshes_all_four(self):
        rows = (
            _row("Example 1 (vi)", prompt="translate {{Example 1}}"),
            _row("Example 1 (audio)", type="tts", prompt="{{Example 1}}"),
            _row(
                "Example 1 (cloze)",
                tools=[
                    FieldToolConfig(
                        tool="cloze", params={"sentence_field": "Example 1"}
                    )
                ],
            ),
            _row(
                "Example 1 (cloze audio)",
                type="tts",
                tools=[
                    FieldToolConfig(
                        tool="cloze_audio", params={"source_field": "Example 1 (cloze)"}
                    )
                ],
            ),
        )
        assert _stale({"Example 1"}, *rows) == [
            "Example 1 (vi)",
            "Example 1 (audio)",
            "Example 1 (cloze)",
            "Example 1 (cloze audio)",
        ]

    def test_a_chain_is_followed_transitively(self):
        rows = (
            _row("B", prompt="{{A}}"),
            _row("C", prompt="{{B}}"),
        )
        assert _stale({"A"}, *rows) == ["B", "C"]

    def test_edited_fields_are_traversed_but_never_returned(self):
        rows = (
            _row("B", prompt="{{A}}"),
            _row("C", prompt="{{B}}"),
            _row("D", prompt="{{C}}"),
        )
        assert _stale({"A", "C"}, *rows) == ["B", "D"]

    def test_a_soft_edge_counts(self):
        rows = (
            _row("B", prompt="{{A}}", depends_on=[FieldDep(field="A", kind="soft")]),
        )
        assert _stale({"A"}, *rows) == ["B"]

    def test_an_explicit_only_edge_counts(self):
        rows = (
            _row("B", prompt="{{Word}}", depends_on=[FieldDep(field="A", kind="hard")]),
        )
        assert _stale({"A"}, *rows) == ["B"]

    def test_a_disabled_row_is_neither_returned_nor_traversed(self):
        rows = (
            _row("B", prompt="{{A}}", enabled=False),
            _row("C", prompt="{{B}}"),
        )
        assert _stale({"A"}, *rows) == []

    def test_an_unsupported_type_row_is_excluded(self):
        rows = (_row("B", prompt="{{A}}", type="hologram"),)
        assert _stale({"A"}, *rows) == []

    def test_a_legacy_cloze_row_is_stale_when_the_base_is_edited(self):
        # An old prompt left on the row, `sentence_field` set, `word_field` blank: the chain
        # never reads the prompt, and the blank word param defaults to the base field without
        # ever being an edge. Editing the base changes the word it clozes.
        rows = (
            _row(
                "Example (cloze)",
                prompt="old {{Example}}",
                tools=[
                    FieldToolConfig(
                        tool="cloze",
                        params={"sentence_field": "Example", "word_field": ""},
                    )
                ],
            ),
        )
        assert _stale({"Word"}, *rows) == ["Example (cloze)"]

    def test_an_ai_row_with_a_prompt_ignores_the_base_it_does_not_reference(self):
        rows = (_row("Example (vi)", prompt="translate {{Example}}"),)
        assert _stale({"Word"}, *rows) == []

    def test_a_promptless_tts_row_is_stale_when_the_base_is_edited(self):
        rows = (_row("Word audio", type="tts"),)
        assert _stale({"Word"}, *rows) == ["Word audio"]

    def test_references_match_case_insensitively(self):
        rows = (_row("Example 1 (vi)", prompt="translate {{example 1}}"),)
        assert _stale({"Example 1"}, *rows) == ["Example 1 (vi)"]

    def test_a_soft_cycle_terminates(self):
        rows = (
            _row("A", prompt="{{Word}}", depends_on=[FieldDep(field="B", kind="soft")]),
            _row("B", prompt="{{Word}}", depends_on=[FieldDep(field="A", kind="soft")]),
        )
        assert _stale({"A"}, *rows) == ["B"]

    def test_results_come_back_in_config_order(self):
        rows = (
            _row("Z", prompt="{{Y}}"),
            _row("Y", prompt="{{X}}"),
        )
        assert _stale({"X"}, *rows) == ["Z", "Y"]

    def test_a_field_nobody_reads_makes_nothing_stale(self):
        rows = (_row("B", prompt="{{A}}"),)
        assert _stale({"Notes"}, *rows) == []


class TestMerge:
    def test_merging_unions_the_fields(self):
        merged = FieldEdit(1, frozenset({"A"})).merged(FieldEdit(1, frozenset({"B"})))
        assert merged == FieldEdit(1, frozenset({"A", "B"}))

    def test_merging_another_note_raises(self):
        with pytest.raises(ValueError):
            FieldEdit(1, frozenset({"A"})).merged(FieldEdit(2, frozenset({"B"})))
