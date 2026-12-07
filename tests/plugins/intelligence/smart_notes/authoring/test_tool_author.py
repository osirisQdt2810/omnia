"""Tests for :class:`ToolAuthor`: the prompt that writes a user tool, and its worked example."""

from __future__ import annotations

import re

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.plugins.intelligence.smart_notes.authoring import (
    tool_author as tool_author_module,
)
from omnia.plugins.intelligence.smart_notes.authoring.tool_author import (
    CANNOT_MARKER,
    ToolAuthor,
    build_user_tool_message,
    parse_user_tool_reply,
    user_tool_system_prompt,
)
from omnia.plugins.intelligence.smart_notes.config import (
    CompiledToolSpec,
    SmartNotesFieldRule,
)
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    INPUT_KIND_EXTENSIONS,
    SAMPLE_FIELD,
    GenerationPipeline,
    ImportGuard,
    UserToolSource,
    UserToolTester,
    declared_inputs,
)
from tests.plugins.intelligence.smart_notes.toolbox.user.fixtures import (
    FakeLLM,
    good_source,
    tool_context,
)


class TestToolAuthor:
    """The ONE LLM call: it happens at authoring time, never at generation time."""

    def test_the_system_prompt_states_the_import_allowlist(self):
        system = user_tool_system_prompt()

        assert "omnia.plugins.intelligence.smart_notes.engine.tools" in system
        for module in sorted(ImportGuard.ALLOWED_MODULES):
            assert module in system

    def test_the_message_pins_the_registered_name(self):
        message = build_user_tool_message(
            "ext", "take the extension", ["Word", "Audio"]
        )

        assert '"user:ext"' in message
        assert "take the extension" in message
        assert "Word, Audio" in message

    def test_a_fenced_reply_is_unwrapped(self):
        code = parse_user_tool_reply(
            '```python\n@register_tool("user:ext")\nclass T: pass\n```', "ext"
        )

        assert code.startswith("@register_tool")
        assert "```" not in code

    def test_a_reply_registering_the_wrong_name_is_rejected(self):
        with pytest.raises(ProviderError, match="user:ext"):
            parse_user_tool_reply('@register_tool("ai")\n', "ext")

    def test_the_prompt_teaches_the_media_path_it_used_to_forbid(self):
        """The refusal list has to shrink as the capability grows, or it lies.

        The previous change taught the model to answer CANNOT for anything needing a file or a
        transcode — correct while a tool could not import pathlib. Now it can, and a model
        still refusing would be just as wrong as one inventing a renamer.
        """
        prompt = user_tool_system_prompt()

        assert "ctx.media_dir()" in prompt
        assert (
            "ctx.audio" in prompt
        )  # the runtime, rather than a hand-rolled ffmpeg call
        # …and the refusal is still reachable for what remains genuinely impossible.
        assert CANNOT_MARKER in prompt
        assert "NETWORK" in prompt

    def test_the_media_rules_do_not_bias_toward_one_conversion(self):
        """The capability is described, not a recipe.

        This is the same anchoring that made the tool author answer every request with a
        variant of its one worked example, reappearing a level up: a prompt that spells out
        "mp4 -> mp3 is encode(decode(bytes))" and hardcodes ext='mp3' pulls an image resize, a
        frame grab or a plain text transform toward audio. The request decides the shape; the
        prompt only lists what is available.
        """
        prompt = user_tool_system_prompt()

        assert "mp4" not in prompt
        assert "ext='mp3'" not in prompt
        assert "building blocks, not a" in prompt
        assert (
            "It does audio ONLY" in prompt
        )  # scoped, so nothing else is assumed audio

    def test_the_worked_example_is_framed_as_arbitrary(self):
        # One example is an anchor unless it is explicitly labelled as one instance among many.
        prompt = user_tool_system_prompt()

        assert "ONE arbitrary instance" in prompt
        assert "pattern-matches the example" in prompt

    def test_the_prompt_names_the_kind_a_media_tool_must_declare(self):
        """A tool returning bytes under kind 'text' fails SILENTLY and destructively.

        The prompt taught the model to produce media bytes while still mandating
        `kinds = frozenset({"text"})` and `GenerationResult('text', ...)`. The test run then
        looks successful — the tester prints "(text: 55296 bytes of .mp3)" — and on a real note
        `materialize` branches on kind, so 'text' returns `result.text or ""` and the field is
        set to EMPTY. The near miss is no better: the right kind with `kinds={"text"}` makes
        the pipeline skip the tool as wrong_kind on every sound field it was written for.
        """
        prompt = user_tool_system_prompt()

        for token in ("'text'", "'tts'", "'image'"):
            assert token in prompt, token
        assert "wrong_kind" in prompt  # the near miss is called out too
        assert "EMPTY field" in prompt
        # …and nothing mandates text any more.
        assert 'kinds = frozenset({"text"}), deterministic' not in prompt

    def test_the_prompt_no_longer_claims_files_are_forbidden(self):
        prompt = user_tool_system_prompt()

        assert "read or write files" not in prompt

    def test_the_worked_example_declares_the_inputs_its_form_is_built_from(self):
        """The example is the strongest signal in the prompt, so it must teach the right shape.

        Asserted on what ``declared_inputs`` READS out of it rather than on the prose around it:
        a rewording of rule 3b must not fail this, and an example that quietly stops declaring
        anything must.
        """
        inputs = declared_inputs(tool_author_module._EXAMPLE)

        assert [(item.field, item.kind) for item in inputs] == [(SAMPLE_FIELD, "text")]

    def test_the_example_keeps_its_blank_default_and_declares_under_sample(self):
        """The two halves have to agree, and the earlier fix broke them apart.

        Giving ``input_kinds`` a name to key by is not a reason to invent a default field name:
        ``source_field=""`` is what makes the tool follow whatever field the rule points at, and
        baking a literal name in silently overrides that on every note the tool ever runs on.
        The implicit input is declared under ``SAMPLE_FIELD`` instead — the name the form gives
        it — so the picker still knows the kind while the runtime keeps the fallback.

        Pinned because the two are in different parts of the file and nothing else couples them.
        """
        example = tool_author_module._EXAMPLE

        assert 'source_field: str = Field(\n        ""' in example
        assert declared_inputs(example)[0].field == SAMPLE_FIELD

    def test_the_media_shape_the_prompt_teaches_yields_a_file_picker(self):
        """Rule 3b's worked snippet, put through the reader that builds the form.

        The instruction is only worth what the code does with it: a model that follows the
        snippet must get a row whose control is a browser filtered to audio. Greping the prompt
        for its own wording proves nothing about that — this compiles the shape the rule
        describes and asks the reader what form it produces.
        """
        prompt = user_tool_system_prompt()
        snippet = prompt[prompt.index("3b.") : prompt.index("\n4. ")]
        declaration = re.search(r"input_kinds: ClassVar\[.+?\] = (\{[^}]*\})", snippet)
        assert declaration is not None, snippet
        source = good_source("clip").replace(
            "    params_model: ClassVar[type] = ExtParams",
            "    params_model: ClassVar[type] = ExtParams\n"
            f"    input_kinds = {declaration.group(1)}",
        )

        inputs = declared_inputs(source)

        assert [(item.field, item.kind) for item in inputs] == [("Audio", "audio")]
        assert INPUT_KIND_EXTENSIONS[inputs[0].kind]  # …so the picker HAS a filter

    def test_a_declaration_the_prompt_forbids_costs_only_the_filter(self):
        """The stated price of reading the source instead of running it.

        A computed ``input_kinds`` — which rule 3b tells the model not to write — cannot be
        read without ``exec``, and ``exec`` before the risk banner is the one thing this flow
        must never do. So it falls back to a single text box, which is still a control the user
        can type into AND attach a file to; what is lost is the field's name and the filter.
        """
        source = good_source("clip").replace(
            "    params_model: ClassVar[type] = ExtParams",
            "    params_model: ClassVar[type] = ExtParams\n"
            '    input_kinds = {n: "audio" for n in ("Audio",)}',
        )

        assert [(item.field, item.kind) for item in declared_inputs(source)] == [
            (SAMPLE_FIELD, "text")
        ]

    def test_a_refusal_is_surfaced_rather_than_treated_as_broken_code(self):
        """The model must be able to say no — and be believed.

        Rule 1 of the system prompt forbids prose, so a model asked for something the tool
        contract cannot express had no move except to invent a module. That is how a request to
        EXTRACT AUDIO from an mp4 came back as a tool that renames ".mp4" to ".mp3" in a
        string: plausible, clean, saves fine, and silently writes a reference to a file that
        was never created. Rule 0 gives it a way out, and this makes the way out land in front
        of the user instead of reading as a failed generation.
        """
        with pytest.raises(ProviderError, match="cannot be built as a tool") as excinfo:
            parse_user_tool_reply(
                "CANNOT: it needs to decode the video and re-encode its audio track.",
                "ext",
            )

        # The model's own reason reaches the user — a bare "cannot" teaches them nothing.
        assert "re-encode its audio track" in str(excinfo.value)
        # …and so does the boundary that caused it.
        assert "cannot read or write files" in str(excinfo.value)

    def test_a_refusal_with_no_reason_still_explains_the_boundary(self):
        with pytest.raises(ProviderError, match="cannot be built as a tool"):
            parse_user_tool_reply("CANNOT:", "ext")

    def test_code_that_merely_mentions_cannot_is_still_code(self):
        # The marker only counts at the very start of the reply; a tool whose comment or
        # message contains the word must not be mistaken for a refusal.
        code = parse_user_tool_reply(
            '@register_tool("user:ext")\n# CANNOT: happen mid-file\n', "ext"
        )

        assert code.startswith("@register_tool")

    def test_an_empty_reply_is_rejected(self):
        with pytest.raises(ProviderError, match="no code"):
            parse_user_tool_reply("   ", "ext")

    def test_generate_asks_once_and_returns_the_source(self):
        llm = FakeLLM('@register_tool("user:ext")\nclass T: pass\n')

        code = ToolAuthor(llm).generate("ext", "take the extension")

        assert len(llm.calls) == 1
        assert "user:ext" in code

    def test_generate_refuses_an_empty_description(self):
        llm = FakeLLM("")

        with pytest.raises(ProviderError, match="describe what the tool"):
            ToolAuthor(llm).generate("ext", "  ")

        assert llm.calls == []


class TestTheWorkedExampleIsReal:
    """The example in the system prompt is what the model copies — so it must actually work.

    A model that follows the instruction to the letter must not then be rejected by the guard
    or fail to register: these two tests are what keep the prompt and the loader in step.
    """

    def test_it_passes_the_import_guard(self):
        ImportGuard().check(tool_author_module._EXAMPLE)

    def test_the_test_box_can_run_it_with_no_params_configured(self, loader):
        """The form the example's OWN declaration produces is a form that can run it.

        The panel builds one control per ``input_kinds`` entry and configures no params, so the
        declared field name and the param's default have to be the same name. When they are
        not, the user fills in the only box on the panel and the tool reads nothing — and the
        example is the shape every generated tool imitates.
        """
        inputs = declared_inputs(tool_author_module._EXAMPLE)
        cls = loader.compile_tool(
            UserToolSource(slug="extract-ext", code=tool_author_module._EXAMPLE)
        )

        result = UserToolTester().run(
            cls,
            inputs={item.field: "[sound:clip.mp3]" for item in inputs},
            params={},
            ctx=tool_context(),
        )

        assert result.ok is True
        assert result.output == "mp3"

    def test_it_loads_and_runs_as_a_real_tool(self, store, loader):
        store.write(
            UserToolSource(slug="extract-ext", code=tool_author_module._EXAMPLE)
        )

        loads = loader.load_all()

        assert [(load.slug, load.ok) for load in loads] == [("extract-ext", True)]
        result = GenerationPipeline(tool_context()).run(
            SmartNotesFieldRule(
                kind="text",
                target_field="Ext",
                base_field="Audio",
                tools=(CompiledToolSpec(name="user:extract-ext"),),
            ),
            {"Audio": "[sound:omnia-1-Audio.mp3]"},
        )
        assert result.produced.text == "mp3"


class TestTheDescriptionOutranksTheNoteType:
    """A description that names its fields must not be overridden by the note type's names.

    Reported from real use: a description asking for two sound fields "Audio 1" and "Audio 2"
    produced a tool whose params defaulted to the note type's OWN field names instead. Editing
    the description to name them explicitly changed nothing, because the user message was
    telling the model to prefer the note type — the instruction the user was fighting was the
    one we had written.
    """

    def test_the_message_says_the_description_wins(self):
        message = build_user_tool_message(
            "concat-audio",
            "two sound fields called Audio 1 and Audio 2, joined with a configurable gap",
            ["Audio", "Phát âm định nghĩa", "Front"],
        )

        # The regression guard: this exact instruction is what overrode the user, and it was in
        # the repo, so its absence is a real assertion rather than a vacuous one.
        assert "Use the most fitting of them as the DEFAULT" not in message
        assert "THE DESCRIPTION WINS" in message

    def test_the_note_type_fields_are_still_offered_as_a_fallback(self):
        # They are genuinely useful when the description names nothing — a param defaulting to
        # nothing is an input the test form cannot draw a control for.
        message = build_user_tool_message("x", "strip the html", ["Front", "Back"])

        assert "Front, Back" in message
        assert "ONLY when the description names no field" in message

    def test_no_note_type_fields_means_no_context_block(self):
        message = build_user_tool_message("x", "strip the html", [])

        assert "THE DESCRIPTION WINS" not in message
        assert "For context" not in message
