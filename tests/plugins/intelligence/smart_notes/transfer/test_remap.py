"""Renaming a note type's fields must reach EVERY place a field name is written down.

Each test here stands for one of those places. They are separate tests rather than one big
assertion because the failure they guard against is partial success: a remap that fixes the
rule names and misses the prompts produces a configuration that loads, renders, and generates
the wrong thing — which is far harder to notice than one that fails outright.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.transfer.remap import (
    remap_note_type_config,
    suggest_renames,
)


def _config(**overrides) -> SmartNotesNoteTypeConfig:
    base = dict(
        note_type="Source",
        base_field="Word",
        node_positions={"Definition": [10.0, 20.0], "Word": [0.0, 0.0]},
        fields=[
            SmartNotesFieldConfig(
                field="Definition",
                enabled=True,
                prompt="Define {{Word}} using {{Example}}.",
                depends_on=[FieldDep(field="Example", kind="hard", auto=True)],
                tools=[
                    FieldToolConfig(
                        tool="cloze",
                        params={
                            "sentence_field": "Example",
                            "word_field": "Word",
                            "mask": "none",
                        },
                    )
                ],
            ),
            SmartNotesFieldConfig(
                field="Example", enabled=True, prompt="A sentence for {{Word}}"
            ),
        ],
    )
    base.update(overrides)
    return SmartNotesNoteTypeConfig(**base)


RENAMES = {"Word": "Term", "Definition": "Meaning", "Example": "Sentence"}


class TestEveryPlaceAFieldNameIsWritten:
    def test_the_rule_target(self):
        out, _ = remap_note_type_config(_config(), RENAMES)

        assert [rule.field for rule in out.fields] == ["Meaning", "Sentence"]

    def test_the_base_field(self):
        """Miss this and every rule loses its source, so nothing generates at all."""
        out, _ = remap_note_type_config(_config(), RENAMES)

        assert out.base_field == "Term"

    def test_the_prompt_placeholders(self):
        """Miss these and the model is handed a placeholder that interpolates to nothing."""
        out, _ = remap_note_type_config(_config(), RENAMES)

        assert out.fields[0].prompt == "Define {{Term}} using {{Sentence}}."
        assert out.fields[1].prompt == "A sentence for {{Term}}"

    def test_the_dependency_edges(self):
        """A stale HARD edge blocks generation forever and shows no reason why."""
        out, _ = remap_note_type_config(_config(), RENAMES)
        dep = out.fields[0].depends_on[0]

        assert (dep.field, dep.kind, dep.auto) == ("Sentence", "hard", True)

    def test_the_graph_node_positions(self):
        out, _ = remap_note_type_config(_config(), RENAMES)

        assert out.node_positions == {"Meaning": [10.0, 20.0], "Term": [0.0, 0.0]}

    def test_the_tool_params_that_name_fields(self):
        """The trap: the param KEY differs per tool, so there is no fixed list to rewrite."""
        out, _ = remap_note_type_config(_config(), RENAMES)

        assert out.fields[0].tools[0].params == {
            "sentence_field": "Sentence",
            "word_field": "Term",
            "mask": "none",
        }

    def test_a_tool_param_that_is_not_a_field_is_left_alone(self):
        """``mask="none"`` is a mode, not a field. Rewriting it would break the tool."""
        out, _ = remap_note_type_config(
            _config(), {**RENAMES, "none": "SOMETHING ELSE"}
        )

        assert out.fields[0].tools[0].params["mask"] == "none"

    def test_the_rows_condition(self):
        """Miss this and the row is meant for no note at all, and never runs."""
        config = _config()
        config.fields[1] = config.fields[1].copy(update={"applies_when": "Word"})

        out, report = remap_note_type_config(config, RENAMES)

        assert out.fields[1].applies_when == "Term"
        assert out.fields[0].applies_when == ""
        assert report.dropped_dependencies == []

    def test_the_note_type_name_when_asked(self):
        out, _ = remap_note_type_config(_config(), RENAMES, note_type_name="Target")

        assert out.note_type == "Target"

    def test_the_note_type_name_is_kept_when_not_asked(self):
        out, _ = remap_note_type_config(_config(), RENAMES)

        assert out.note_type == "Source"


class TestAnAnkiClozeIsNotAFieldReference:
    def test_cloze_deletions_survive_a_remap(self):
        """``{{c1::…}}`` is Anki's own syntax; rewriting it would corrupt the card."""
        config = _config(
            fields=[
                SmartNotesFieldConfig(
                    field="Definition", prompt="{{c1::Word}} and {{Word}}"
                )
            ]
        )

        out, _ = remap_note_type_config(config, RENAMES)

        assert out.fields[0].prompt == "{{c1::Word}} and {{Term}}"


class TestFieldsWithNoCounterpart:
    def test_an_unmapped_rule_is_dropped_and_reported(self):
        """A rule targeting a field the note type does not have can never generate, and shows
        as a row in the Fields table the user cannot act on."""
        out, report = remap_note_type_config(
            _config(), {"Word": "Term", "Definition": "Meaning"}
        )

        assert [rule.field for rule in out.fields] == ["Meaning"]
        assert report.dropped_fields == ["Example"]
        assert report.has_warnings

    def test_an_edge_spelled_in_another_case_is_renamed_not_dropped(self):
        """A ``depends_on`` entry comes from a prompt ref — ``FieldDep(field=ref.strip())`` —
        so ``{{sentence}}`` in the prompt of a rule on ``Sentence`` stores the edge lowercase.
        The graph compares folded, so those are one field to everything else; matching only
        the exact string would drop the edge on a rename that should have carried it.
        """
        config = _config(
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    depends_on=[FieldDep(field="sentence", kind="hard", auto=True)],
                )
            ],
            base_field="Word",
        )

        out, report = remap_note_type_config(
            config, {"Word": "Term", "Definition": "Meaning", "Sentence": "Example"}
        )

        assert [dep.field for dep in out.fields[0].depends_on] == ["Example"]
        assert report.dropped_dependencies == []

    def test_an_edge_onto_a_dropped_field_goes_with_it(self):
        out, report = remap_note_type_config(
            _config(), {"Word": "Term", "Definition": "Meaning"}
        )

        assert out.fields[0].depends_on == []
        assert report.dropped_dependencies == ["Definition -> Example"]

    def test_a_condition_on_a_field_with_no_counterpart_goes_with_it(self):
        config = _config()
        config.fields[1] = config.fields[1].copy(update={"applies_when": "Kind"})

        out, report = remap_note_type_config(config, RENAMES)

        assert out.fields[1].applies_when == ""
        assert report.dropped_dependencies == ["Example -> Kind"]

    def test_a_dropped_base_field_is_reported(self):
        out, report = remap_note_type_config(_config(), {"Definition": "Meaning"})

        assert out.base_field == ""
        assert "Word" in report.dropped_fields


class TestAToolThatDeclaresNothing:
    def test_its_field_looking_param_is_reported_not_guessed(self, monkeypatch):
        """A user tool that never overrode ``referenced_fields`` cannot be remapped safely.
        Rewriting on a guess breaks a chain that stored a literal; staying silent hands the
        user a tool reading a field that no longer exists. So: report it."""
        from omnia.plugins.intelligence.smart_notes.engine.tools import registry
        from omnia.plugins.intelligence.smart_notes.engine.tools.base import Tool

        class Undeclaring(Tool):
            """A user tool that inherits ``referenced_fields`` instead of overriding it."""

            def run(self, request, ctx):  # pragma: no cover - never invoked here
                raise NotImplementedError

        monkeypatch.setattr(registry, "get_tool", lambda name: Undeclaring)
        config = _config(
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    tools=[
                        FieldToolConfig(tool="user:mystery", params={"src": "Example"})
                    ],
                )
            ]
        )

        out, report = remap_note_type_config(config, RENAMES)

        assert out.fields[0].tools[0].params == {"src": "Example"}  # untouched
        assert any("user:mystery.src" in note for note in report.unchecked_tool_params)

    def test_an_unknown_tool_keeps_its_params(self, monkeypatch):
        """A chain may name a tool this machine does not have; it must still round-trip."""
        from omnia.plugins.intelligence.smart_notes.engine.tools import registry

        monkeypatch.setattr(registry, "get_tool", lambda name: None)
        config = _config(
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    tools=[FieldToolConfig(tool="not:here", params={"a": "Example"})],
                )
            ]
        )

        out, _ = remap_note_type_config(config, RENAMES)

        assert out.fields[0].tools[0].params == {"a": "Example"}


class TestTheMappingHelpers:
    def test_a_mapping_of_every_name_onto_itself_changes_nothing(self):
        """The control case: whatever the six rewrite sites do, an identity mapping is a no-op.

        A remap that "cleans up" on the way through would fail here before it ever reached a
        user's collection.
        """
        config = _config()
        identity = {
            name: name
            for name in dict.fromkeys(
                [rule.field for rule in config.fields] + [config.base_field]
            )
            if name
        }

        out, report = remap_note_type_config(config, identity)

        assert out.dict() == config.dict()
        assert not report.has_warnings

    def test_suggest_pairs_exact_names_first(self):
        mapping = suggest_renames(["Word", "Example"], ["Example", "Word", "Extra"])

        assert mapping == {"Word": "Word", "Example": "Example"}

    def test_suggest_falls_back_to_case_insensitive(self):
        mapping = suggest_renames(["Word"], ["word"])

        assert mapping == {"Word": "word"}

    def test_suggest_leaves_an_ambiguous_pairing_alone(self):
        """Two candidates differing only by case: guessing would rewrite prompts and tool
        params onto the wrong field, which is expensive to notice."""
        mapping = suggest_renames(["Word"], ["word", "WORD"])

        assert mapping == {}

    def test_suggest_never_reuses_a_target(self):
        mapping = suggest_renames(["Word", "word"], ["Word"])

        assert mapping == {"Word": "Word"}


class TestAToolParamWrittenLooselyIsStillTheSameField:
    """A tool's ``referenced_fields`` strips its params and the dependency graph matches field
    names case-insensitively — so a param stored as `` Sentence`` or ``sentence`` is the same
    field to everything else. Matching it raw would leave it neither rewritten nor reported.
    """

    def _with_param(self, stored: str):
        return _config(
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    tools=[
                        FieldToolConfig(
                            tool="cloze",
                            params={"sentence_field": stored, "word_field": "Word"},
                        )
                    ],
                )
            ]
        )

    def test_a_padded_param_is_rewritten(self):
        out, report = remap_note_type_config(self._with_param("  Example  "), RENAMES)

        assert out.fields[0].tools[0].params["sentence_field"] == "Sentence"
        assert report.unchecked_tool_params == []

    def test_a_differently_cased_param_is_rewritten(self):
        out, report = remap_note_type_config(self._with_param("EXAMPLE"), RENAMES)

        assert out.fields[0].tools[0].params["sentence_field"] == "Sentence"
        assert report.unchecked_tool_params == []

    def test_a_rename_that_only_changes_case_still_moves_it(self):
        out, _ = remap_note_type_config(
            self._with_param("Example"),
            {"Example": "EXAMPLE", "Word": "Word", "Definition": "Definition"},
        )

        assert out.fields[0].tools[0].params["sentence_field"] == "EXAMPLE"

    def test_a_param_naming_a_field_that_is_not_moving_is_left_alone(self):
        out, report = remap_note_type_config(
            self._with_param("Example"),
            {"Example": "Example", "Word": "Word", "Definition": "Definition"},
        )

        assert out.fields[0].tools[0].params["sentence_field"] == "Example"
        assert report.unchecked_tool_params == []

    def test_a_tool_param_naming_a_dropped_field_is_reported(self):
        """The rule survives (its own field mapped), so no dropped-rule or dropped-edge line
        would mention it — and the tool is now reading a field this note type does not have.
        """
        config = _config(
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    tools=[
                        FieldToolConfig(
                            tool="cloze",
                            params={"sentence_field": "Example", "word_field": "Word"},
                        )
                    ],
                )
            ]
        )

        out, report = remap_note_type_config(
            config, {"Word": "Term", "Definition": "Meaning"}
        )

        assert out.fields[0].tools[0].params["sentence_field"] == "Example"
        assert report.dropped_tool_params == [
            "Definition: cloze.sentence_field = 'Example'"
        ]
        assert report.has_warnings

    def test_a_param_holding_a_literal_is_not_reported(self):
        """``declared`` comes from the tool itself, so a mode like ``mask="none"`` cannot
        trip this even though "none" has no counterpart in the mapping."""
        config = _config(
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    tools=[
                        FieldToolConfig(
                            tool="cloze",
                            params={
                                "sentence_field": "Example",
                                "word_field": "Word",
                                "mask": "none",
                            },
                        )
                    ],
                )
            ]
        )

        _out, report = remap_note_type_config(config, RENAMES)

        assert report.dropped_tool_params == []

    def test_a_param_naming_a_field_that_keeps_its_name_is_not_reported(self):
        """Nothing was dropped: the field it names is mapped onto itself."""
        config = _config(
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    tools=[
                        FieldToolConfig(
                            tool="cloze", params={"sentence_field": "Example"}
                        )
                    ],
                )
            ]
        )

        _out, report = remap_note_type_config(
            config, {"Definition": "Meaning", "Example": "Example"}
        )

        assert report.dropped_tool_params == []


class TestRemappingDoesNotSwitchGenerationOff:
    """An unset ``tools`` means "generate with the AI default"; remapping must not set it.

    ``copy(update=…)`` marks every key it is handed as SET, and the persisted form keys the
    never-configured / emptied distinction on exactly that. Including ``tools`` unconditionally
    therefore turned every never-configured field of an imported or renamed note type into
    "no tool at all" — generation silently off across the whole note type, with the Tools
    column reading "none" as if the user had asked for it.
    """

    def _config(self, **field_kw):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesFieldConfig,
            SmartNotesNoteTypeConfig,
        )

        return SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[SmartNotesFieldConfig(field="Def", enabled=True, **field_kw)],
        )

    def test_an_untouched_row_stays_untouched(self):
        config = self._config()

        out, _report = remap_note_type_config(config, {"Word": "Word", "Def": "Def"})

        assert (
            "tools" not in out.fields[0].dict()
        ), "the remap wrote a chain the user never configured, disabling the field"

    def test_a_renamed_field_keeps_generating(self):
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        config = self._config()

        out, _report = remap_note_type_config(
            config, {"Word": "Word", "Def": "Meaning"}
        )
        reloaded = type(out.fields[0])(**out.fields[0].dict())

        assert [spec.name for spec in compile_field_rule(reloaded, "Word").tools] == [
            "ai"
        ]

    def test_an_emptied_chain_is_still_carried_across(self):
        # The other direction: a deliberate "no tool" must survive a rename too.
        config = self._config(tools=[])

        out, _report = remap_note_type_config(
            config, {"Word": "Word", "Def": "Meaning"}
        )

        assert out.fields[0].dict()["tools"] == []

    def test_a_real_chain_is_still_remapped(self):
        from omnia.plugins.intelligence.smart_notes.config import FieldToolConfig

        config = self._config(
            tools=[FieldToolConfig(tool="cloze", params={"sentence_field": "Def"})]
        )

        out, _report = remap_note_type_config(
            config, {"Word": "Word", "Def": "Meaning"}
        )

        assert out.fields[0].tools[0].params["sentence_field"] == "Meaning"
