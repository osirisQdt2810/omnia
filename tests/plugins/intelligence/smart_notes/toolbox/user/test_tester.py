"""Tests for the Try-it harness: the tester, the review gate and the declared inputs."""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.authoring import (
    tool_author as tool_author_module,
)
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    ReviewGate,
    UserToolError,
    UserToolSource,
    UserToolTester,
    declared_inputs,
)
from tests.plugins.intelligence.smart_notes.toolbox.user.fixtures import (
    good_source,
    tool_context,
)


class TestUserToolTester:
    """The dialog's test box: run the candidate once, describe what came back."""

    def test_a_produced_result_is_reported_with_its_text(self, loader):
        cls = loader.compile_tool(UserToolSource(slug="ext", code=good_source("ext")))

        result = UserToolTester().run(
            cls, inputs={"Sample": "clip.mp3"}, params={}, ctx=tool_context()
        )

        assert result.ok is True
        assert result.output == "mp3"

    def test_a_decline_is_reported_with_its_reason(self, loader):
        cls = loader.compile_tool(UserToolSource(slug="ext", code=good_source("ext")))

        result = UserToolTester().run(
            cls, inputs={"Sample": "no extension"}, params={}, ctx=tool_context()
        )

        assert result.ok is False
        assert result.status == "not_applicable"
        assert "no extension" in result.detail

    def test_a_raise_is_a_result_too(self, loader):
        code = good_source("ext").replace(
            'if "." not in value:', 'raise ValueError("kaput")\n        if False:'
        )
        cls = loader.compile_tool(UserToolSource(slug="ext", code=code))

        result = UserToolTester().run(
            cls, inputs={"Sample": "clip.mp3"}, params={}, ctx=tool_context()
        )

        assert result.status == "error"
        assert result.detail == "kaput"

    def test_a_tool_serving_no_known_kind_cannot_be_tested(self, loader):
        code = good_source("ext").replace('frozenset({"text"})', "frozenset()")
        cls = loader.compile_tool(UserToolSource(slug="ext", code=code))

        with pytest.raises(UserToolError, match="no generation kind"):
            UserToolTester().run(
                cls, inputs={"Sample": "clip.mp3"}, params={}, ctx=tool_context()
            )

    def test_each_declared_input_becomes_a_note_field(self, loader):
        # A tool reading a field by NAME must find the value the form collected for that name,
        # not a single undifferentiated sample.
        code = good_source("ext").replace('or "Sample"', 'or "Clip"')
        cls = loader.compile_tool(UserToolSource(slug="ext", code=code))

        result = UserToolTester().run(
            cls,
            inputs={"Word": "ignored", "Clip": "[sound:take.wav]"},
            params={},
            ctx=tool_context(),
        )

        assert result.ok is True
        assert result.output == "wav"

    def test_the_rule_names_the_first_input(self, loader):
        # A tool with a blank `<something>_field` param reads the rule's first source field.
        # That has to be the FIRST declared input, or the fallback finds nothing. The prompt
        # now asks for a real default, so the blank case is built here rather than borrowed
        # from the worked example — the runtime still has to honour it (a tool synced from an
        # older Omnia, or one whose param the user cleared).
        blank_default = tool_author_module._EXAMPLE.replace(
            '"Audio", description=', '"", description='
        )
        cls = loader.compile_tool(
            UserToolSource(slug="extract-ext", code=blank_default)
        )

        result = UserToolTester().run(
            cls,
            inputs={"Clip": "[sound:take.wav]", "Word": "ignored"},
            params={},
            ctx=tool_context(),
        )

        assert result.output == "wav"

    def test_a_field_the_form_never_offered_is_named_in_the_result(self, loader):
        """A declaration keyed by a name the tool does not read fails INVISIBLY otherwise.

        The panel builds its rows from ``input_kinds``, so a mis-keyed one renders a plausible,
        correctly-filtered control; the user picks a real file for it; the tool reads the field
        its params actually name, finds nothing, and declines. Every visible signal says the
        pick worked, and the result is "it produced nothing" with no cause anywhere.
        """
        code = good_source("ext").replace(
            'Field("", description', 'Field("Clip", description'
        )
        cls = loader.compile_tool(UserToolSource(slug="ext", code=code))

        result = UserToolTester().run(
            cls, inputs={"Audio": "[sound:take.wav]"}, params={}, ctx=tool_context()
        )

        assert result.ok is False
        assert "Clip" in result.detail
        assert "input_kinds" in result.detail

    def test_a_tool_reading_only_offered_fields_is_left_alone(self, loader):
        code = good_source("ext").replace(
            'Field("", description', 'Field("Clip", description'
        )
        cls = loader.compile_tool(UserToolSource(slug="ext", code=code))

        result = UserToolTester().run(
            cls, inputs={"Clip": "take"}, params={}, ctx=tool_context()
        )

        assert result.detail == "no extension in Clip"  # …and nothing appended

    def test_an_empty_input_map_still_runs_under_sample(self, loader):
        # A stale page, or a tool that declares nothing: the run must still happen.
        cls = loader.compile_tool(UserToolSource(slug="ext", code=good_source("ext")))

        result = UserToolTester().run(cls, inputs={}, params={}, ctx=tool_context())

        assert result.status == "not_applicable"  # nothing typed, so nothing to extract


class TestReviewGate:
    def test_untested_source_is_not_saveable(self):
        assert ReviewGate().is_tested("X = 1") is False

    def test_a_tested_source_passes(self):
        gate = ReviewGate()
        gate.mark_tested("X = 1")

        assert gate.is_tested("X = 1") is True

    def test_editing_after_the_test_re_arms_the_gate(self):
        gate = ReviewGate()
        gate.mark_tested("X = 1")

        assert gate.is_tested("X = 2") is False


class TestDeclaredInputs:
    """The Try-it form is read from the draft's SOURCE, never by executing it.

    Compiling is the only other way to reach ``Tool.input_kinds``, and compiling means ``exec``.
    In this feature arbitrary execution happens exactly once — on Run, AFTER the risk banner has
    told the user what the code reaches for — so discovering the inputs by compiling would move
    execution ahead of the review that exists to precede it.
    """

    def _declaring(self, mapping: str) -> str:
        """The working tool source with ``input_kinds`` set to ``mapping``."""
        return good_source("ext").replace(
            "    params_model: ClassVar[type] = ExtParams",
            f"    params_model: ClassVar[type] = ExtParams\n    input_kinds = {mapping}",
        )

    def test_the_declared_fields_are_returned_in_order(self):
        source = self._declaring('{"Clip": "audio", "Word": "text", "Pic": "image"}')

        inputs = declared_inputs(source)

        assert [(item.field, item.kind) for item in inputs] == [
            ("Clip", "audio"),
            ("Word", "text"),
            ("Pic", "image"),
        ]

    def test_an_unknown_kind_falls_back_to_text(self):
        # A typo in generated code costs a typed box, nothing more — and that box can still be
        # handed a file, so an unrecognised kind is not a dead end either.
        inputs = declared_inputs(self._declaring('{"Clip": "sound"}'))

        assert [(item.field, item.kind) for item in inputs] == [("Clip", "text")]

    def test_a_tool_declaring_nothing_gets_one_text_input(self):
        # Byte-for-byte the form this panel offered before it could read a declaration, which is
        # what keeps every tool authored until now exactly as testable as it was.
        inputs = declared_inputs(good_source("ext"))

        assert [(item.field, item.kind) for item in inputs] == [("Sample", "text")]

    def test_an_empty_mapping_gets_one_text_input(self):
        inputs = declared_inputs(self._declaring("{}"))

        assert [(item.field, item.kind) for item in inputs] == [("Sample", "text")]

    def test_a_computed_mapping_falls_back_to_one_text_input(self):
        # The stated cost of not exec-ing: a mapping this reader cannot describe gets the
        # fallback form, and half a form would be worse than that.
        source = self._declaring('{name: "audio" for name in ("Clip",)}')

        assert [(item.field, item.kind) for item in declared_inputs(source)] == [
            ("Sample", "text")
        ]

    def test_a_module_level_name_does_not_shadow_the_class_declaration(self):
        """``input_kinds`` is a ClassVar, so only a class body may answer for it.

        ``ast.walk`` is breadth-first: a module-level assignment of the same name is reached
        FIRST, and reading it would silently cost a media tool every one of its file pickers
        while the tool's real declaration sat two lines further down.
        """
        source = "input_kinds = {}\n" + self._declaring('{"Clip": "audio"}')

        assert [(item.field, item.kind) for item in declared_inputs(source)] == [
            ("Clip", "audio")
        ]

    def test_a_broken_source_falls_back_instead_of_raising(self):
        # The form is rebuilt on a keystroke debounce, so half-typed code is the NORMAL state.
        assert [
            (item.field, item.kind)
            for item in declared_inputs("class T:\n  input_kinds")
        ] == [("Sample", "text")]

    def test_reading_the_inputs_never_executes_the_module(self, tmp_path, loader):
        """The load-bearing safety property of the whole Try-it form.

        The sentinel is proven live by compiling the SAME source afterwards: if the write never
        happened either way the first assertion would pass for the wrong reason.
        """
        sentinel = tmp_path / "ran"
        code = (
            "import pathlib\n"
            f"pathlib.Path({str(sentinel)!r}).write_text('yes')\n"
            + self._declaring('{"Clip": "audio"}')
        )

        inputs = declared_inputs(code)

        assert not sentinel.exists()
        assert [(item.field, item.kind) for item in inputs] == [("Clip", "audio")]
        # …and the same source DOES write it when it is actually executed.
        loader.compile_tool(UserToolSource(slug="ext", code=code))
        assert sentinel.read_text() == "yes"
