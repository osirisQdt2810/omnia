"""Tests for smart_notes prompt authoring: the pure builders/parsers + PromptAuthor.

The LLM-touching behaviour follows the repo's contract pattern: one base class describing the
behaviour, two subclasses providing ``make_llm()`` — a FakeLLMProvider (always runs, free) and
the REAL configured provider (marked ``llm``, auto-skipped without credentials).
"""

from __future__ import annotations

import pytest

from omnia.core.providers import ProviderError
from omnia.plugins.smart_notes.authoring import (
    AutoSmartDep,
    AutoSmartField,
    EdgeChange,
    EdgeKinding,
    PromptAuthor,
    apply_auto_smart,
)
from omnia.plugins.smart_notes.authoring.author import (
    build_classify_deps_batch_message,
    build_classify_deps_message,
    build_edge_change_message,
    build_improve_in_popover_message,
    build_improve_prompt_message,
    build_improve_prompts_message,
    parse_classified_deps,
    parse_classified_deps_batch,
    parse_improved_prompts,
)
from omnia.plugins.smart_notes.config import FieldDep
from omnia.plugins.smart_notes.engine.rules import reconcile_field_deps
from tests.conftest import FakeLLMProvider, call_or_xfail, real_llm_provider_or_skip


class _ScriptedLLM(FakeLLMProvider):
    """A fake LLM that returns successive canned replies and records each call.

    The first ``generate_text`` returns ``replies[0]``, the second ``replies[1]``, and so on
    (the last reply repeats if asked again). Each call's ``(prompt, system, temperature)`` is
    recorded so tests can assert the guard rail's retry behaviour.
    """

    def __init__(self, replies: list[str]) -> None:
        super().__init__()
        self._replies = replies
        self.calls: list[tuple[str, object, object]] = []

    def generate_text(self, prompt, *, system=None, temperature=0.7, max_tokens=None):
        self.calls.append((prompt, system, temperature))
        index = min(len(self.calls) - 1, len(self._replies) - 1)
        return self._replies[index]


class _RaisingLLM(FakeLLMProvider):
    """A fake LLM that fails the test if it is ever called (proves a no-LLM-call path)."""

    def generate_text(self, *a, **k):
        raise AssertionError("the LLM must not be called on this path")


# ---------------------------------------------------------------------------
# Pure message-build + reply-parse (no provider).
# ---------------------------------------------------------------------------


class TestImproveMessages:
    def test_single_message_carries_refs_target_and_rough_text(self):
        msg = build_improve_prompt_message(
            "Vocab", "Word", "Example", "vài câu ví dụ", ["Word", "Definition"]
        )
        assert "{{Word}}" in msg and "{{Definition}}" in msg
        assert "Example" in msg
        assert "vài câu ví dụ" in msg

    def test_single_message_handles_no_other_fields(self):
        msg = build_improve_prompt_message("V", "Word", "Word", "rough", [])
        assert "no other fields" in msg.lower()

    def test_batch_message_lists_each_field(self):
        msg = build_improve_prompts_message(
            "Vocab",
            "Word",
            [("Example", "ví dụ", "text"), ("IPA", "phiên âm", "text")],
        )
        assert "Example" in msg and "IPA" in msg
        assert "JSON" in msg

    def test_batch_message_threads_field_kind(self):
        # The batch path must give the same per-type output guidance as the single-field path:
        # an image field gets the direct-visual-description clause, a tts field the spoken one.
        msg = build_improve_prompts_message(
            "Vocab",
            "Word",
            [("Pic", "a picture", "image"), ("Audio", "say it", "tts")],
        )
        assert "type: image" in msg and "type: tts" in msg
        assert "IMAGE field" in msg
        assert "TTS/audio field" in msg


class TestParseImprovedPrompts:
    def test_parses_clean_json(self):
        out = parse_improved_prompts('{"Example": "Write {{Word}} examples"}')
        assert out == {"Example": "Write {{Word}} examples"}

    def test_drops_non_strings_and_blanks(self):
        out = parse_improved_prompts('{"A": "good", "B": 123, "C": "   "}')
        assert out == {"A": "good"}

    def test_tolerates_fences(self):
        out = parse_improved_prompts('```json\n{"A": "x"}\n```')
        assert out == {"A": "x"}

    def test_no_json_raises(self):
        with pytest.raises(ProviderError):
            parse_improved_prompts("I cannot help with that.")


# ---------------------------------------------------------------------------
# PromptAuthor: behaviour contract against fake + real LLMs.
# ---------------------------------------------------------------------------


class PromptAuthorContract:
    """Shared assertions for :class:`PromptAuthor`. Subclasses supply the LLM via make_llm()."""

    def make_llm(self):
        raise NotImplementedError

    def test_improve_returns_a_nonempty_prompt(self):
        author = PromptAuthor(self.make_llm())
        out = call_or_xfail(
            author.improve,
            note_type="Vocab",
            base_field="Word",
            target_field="Example",
            rough="make a couple of simple example sentences",
            other_fields=["Word", "Definition"],
        )
        assert isinstance(out, str) and out.strip()

    def test_improve_blank_rough_is_a_noop(self):
        # Blank input returns unchanged WITHOUT calling the model (true for fake and real).
        author = PromptAuthor(self.make_llm())
        assert (
            author.improve(
                note_type="V",
                base_field="Word",
                target_field="Example",
                rough="   ",
                other_fields=[],
            )
            == "   "
        )


class TestPromptAuthorFake(PromptAuthorContract):
    """The contract against a canned LLM — always runs, no quota."""

    def make_llm(self):
        return FakeLLMProvider(
            text="You are an expert. Write 2-3 examples for {{Word}}; bold it with <b>."
        )


@pytest.mark.llm
class TestPromptAuthorReal(PromptAuthorContract):
    """The contract against the REAL configured LLM (skips without credentials)."""

    def make_llm(self):
        return real_llm_provider_or_skip()


# ---------------------------------------------------------------------------
# PromptAuthor.auto_smart / improve_all with a canned (JSON-returning) fake.
# ---------------------------------------------------------------------------


class TestPromptAuthorWithCannedJson:
    def test_improve_all_parses_the_json_map(self):
        author = PromptAuthor(
            FakeLLMProvider(text='{"Example": "Polished {{Word}} prompt"}')
        )
        out = author.improve_all(
            note_type="Vocab", base_field="Word", items=[("Example", "rough", "text")]
        )
        assert out == {"Example": "Polished {{Word}} prompt"}

    def test_improve_all_skips_blank_items_without_calling_llm(self):
        class _NoCall(FakeLLMProvider):
            def generate_text(self, *a, **k):
                raise AssertionError("must not call the LLM when nothing to improve")

        author = PromptAuthor(_NoCall())
        assert (
            author.improve_all(
                note_type="V", base_field="W", items=[("X", "   ", "text")]
            )
            == {}
        )


# ---------------------------------------------------------------------------
# Two-way sync: parse_classified_deps (pure, tolerant).
# ---------------------------------------------------------------------------


class TestParseClassifiedDeps:
    def test_parses_wrapper_key(self):
        out = parse_classified_deps(
            '{"dependencies": [{"field": "Word", "kind": "hard", "reason": "core"}]}'
        )
        assert out == (EdgeKinding(field="Word", kind="hard", reason="core"),)

    def test_parses_bare_array_fallback(self):
        out = parse_classified_deps('[{"field": "Word", "kind": "soft"}]')
        assert out == (EdgeKinding(field="Word", kind="soft"),)

    def test_wrapper_object_with_inner_array_and_fences(self):
        # Realistic LLM drift: fenced wrapper object whose value is an inner array. The
        # precedence guard must take the wrapper path and not choke on the inner "[".
        raw = (
            'Sure:\n```json\n{"dependencies": [{"field": "Word", "kind": "soft"}]}\n```'
        )
        assert parse_classified_deps(raw) == (EdgeKinding(field="Word", kind="soft"),)

    def test_malformed_kind_defaults_to_hard(self):
        out = parse_classified_deps(
            '{"dependencies": [{"field": "Word", "kind": "??"}]}'
        )
        assert out == (EdgeKinding(field="Word", kind="hard"),)

    def test_missing_field_is_dropped(self):
        out = parse_classified_deps(
            '{"dependencies": [{"kind": "hard"}, {"field": "Word", "kind": "soft"}]}'
        )
        assert out == (EdgeKinding(field="Word", kind="soft"),)

    def test_case_insensitive_dedup_keeps_first(self):
        out = parse_classified_deps(
            '{"dependencies": [{"field": "Word", "kind": "hard"}, '
            '{"field": "word", "kind": "soft"}]}'
        )
        assert out == (EdgeKinding(field="Word", kind="hard"),)

    def test_no_json_raises(self):
        with pytest.raises(ProviderError):
            parse_classified_deps("sorry, I can't")


# ---------------------------------------------------------------------------
# Two-way sync: classify_dependencies (no LLM call when there are no refs).
# ---------------------------------------------------------------------------


class TestClassifyDependencies:
    def test_empty_refs_returns_nothing_without_calling_llm(self):
        author = PromptAuthor(_RaisingLLM())
        out = author.classify_dependencies(
            note_type="Kanji",
            base_field="Kanji",
            target_field="Example",
            prompt="Write an example.",
            refs=[],
        )
        assert out == ()

    def test_classifies_each_ref(self):
        author = PromptAuthor(
            _ScriptedLLM(['{"dependencies": [{"field": "Kanji", "kind": "hard"}]}'])
        )
        out = author.classify_dependencies(
            note_type="Kanji",
            base_field="Kanji",
            target_field="Example",
            prompt="Use {{Kanji}}.",
            refs=["Kanji"],
        )
        assert out == (EdgeKinding(field="Kanji", kind="hard"),)


# ---------------------------------------------------------------------------
# Two-way sync: batched classifier (one LLM call for many fields).
# ---------------------------------------------------------------------------


class TestBuildClassifyDepsBatchMessage:
    def test_lists_each_field_its_prompt_and_refs(self):
        msg = build_classify_deps_batch_message(
            "Chemistry",
            "Compound",
            [
                (
                    "Reaction",
                    "React {{Compound}} with {{Catalyst}}.",
                    ["Compound", "Catalyst"],
                ),
                ("Hazard", "Risks of {{Compound}}.", ["Compound"]),
            ],
        )
        assert "Chemistry" in msg and "{{Compound}}" in msg
        assert "Reaction" in msg and "Hazard" in msg
        assert "Catalyst" in msg
        # Asks for a JSON map keyed by field name.
        assert "JSON object" in msg

    def test_is_field_name_agnostic(self):
        msg = build_classify_deps_batch_message(
            "Chemistry", "Compound", [("Reaction", "Use {{Compound}}.", ["Compound"])]
        )
        _assert_no_vocab_leak(msg)


class TestParseClassifiedDepsBatch:
    def test_parses_map_of_verdicts(self):
        raw = (
            '{"Reaction": [{"field": "Compound", "kind": "hard"}, '
            '{"field": "Catalyst", "kind": "soft"}], '
            '"Hazard": [{"field": "Compound", "kind": "hard"}]}'
        )
        out = parse_classified_deps_batch(raw)
        assert out == {
            "Reaction": (
                EdgeKinding(field="Compound", kind="hard"),
                EdgeKinding(field="Catalyst", kind="soft"),
            ),
            "Hazard": (EdgeKinding(field="Compound", kind="hard"),),
        }

    def test_malformed_entries_are_dropped_per_field(self):
        # A missing-field entry and a bad kind: the first is dropped, the second defaults hard.
        raw = '{"Reaction": [{"kind": "hard"}, {"field": "Compound", "kind": "??"}]}'
        out = parse_classified_deps_batch(raw)
        assert out == {"Reaction": (EdgeKinding(field="Compound", kind="hard"),)}

    def test_non_list_value_is_dropped(self):
        raw = '{"Reaction": "oops", "Hazard": [{"field": "Compound", "kind": "soft"}]}'
        out = parse_classified_deps_batch(raw)
        assert out == {"Hazard": (EdgeKinding(field="Compound", kind="soft"),)}

    def test_case_insensitive_dedup_within_a_field(self):
        raw = (
            '{"Reaction": [{"field": "Compound", "kind": "hard"}, '
            '{"field": "compound", "kind": "soft"}]}'
        )
        out = parse_classified_deps_batch(raw)
        assert out == {"Reaction": (EdgeKinding(field="Compound", kind="hard"),)}

    def test_no_json_raises(self):
        with pytest.raises(ProviderError):
            parse_classified_deps_batch("nope")


class TestClassifyDependenciesBatch:
    def test_no_call_when_every_item_has_empty_refs(self):
        author = PromptAuthor(_RaisingLLM())
        out = author.classify_dependencies_batch(
            note_type="Kanji",
            base_field="Kanji",
            items=[("Example", "Write something.", []), ("Notes", "", [])],
        )
        assert out == {}

    def test_classifies_only_items_with_refs_in_one_call(self):
        llm = _ScriptedLLM(['{"Example": [{"field": "Kanji", "kind": "hard"}]}'])
        author = PromptAuthor(llm)
        out = author.classify_dependencies_batch(
            note_type="Kanji",
            base_field="Kanji",
            items=[
                ("Example", "Use {{Kanji}}.", ["Kanji"]),
                ("Notes", "Plain note.", []),
            ],
        )
        assert out == {"Example": (EdgeKinding(field="Kanji", kind="hard"),)}
        assert len(llm.calls) == 1  # ONE batched call, not one per field
        # Deterministic classify temperature (B2: no flicker).
        assert llm.calls[0][2] == 0.0


# ---------------------------------------------------------------------------
# Two-way sync: reconcile_field_deps (pure, deterministic — B1/B2).
# ---------------------------------------------------------------------------


class TestReconcileFieldDeps:
    def test_new_ref_gets_classified_kind_as_auto(self):
        out = reconcile_field_deps(
            "Use {{Reading}} for the example.",
            {"Reading": "soft"},
            [],
        )
        assert out == [FieldDep(field="Reading", kind="soft", auto=True)]

    def test_existing_ref_is_reclassified_to_prompt_semantic(self):
        # The prompt is the source of truth: an existing edge is RE-COLOURED to the fresh
        # classification (a prompt edit that flips required↔optional flips hard↔soft). The auto
        # flag (existence) is preserved; only the kind changes.
        existing = [FieldDep(field="Reading", kind="hard", auto=False)]
        out = reconcile_field_deps("Use {{Reading}}.", {"Reading": "soft"}, existing)
        assert out == [FieldDep(field="Reading", kind="soft", auto=False)]

    def test_auto_edge_whose_ref_vanished_is_dropped(self):
        out = reconcile_field_deps(
            "No references here.",
            {},
            [FieldDep(field="Reading", kind="soft", auto=True)],
        )
        assert out == []

    def test_user_edge_whose_ref_vanished_is_kept(self):
        user_edge = [FieldDep(field="Reading", kind="hard", auto=False)]
        out = reconcile_field_deps("No references here.", {}, user_edge)
        assert out == user_edge

    def test_explicit_only_user_edge_kept_with_no_refs(self):
        # A user edge with no matching {{ref}} (explicit-only) survives.
        user_edge = [FieldDep(field="Meaning", kind="soft", auto=False)]
        out = reconcile_field_deps("plain prompt", {}, user_edge)
        assert out == user_edge

    def test_classified_missing_kind_defaults_hard(self):
        out = reconcile_field_deps("Use {{Kanji}}.", {}, [])
        assert out == [FieldDep(field="Kanji", kind="hard", auto=True)]


# ---------------------------------------------------------------------------
# Two-way sync: rewrite_for_edge_change + improve_in_popover (guard rail).
# ---------------------------------------------------------------------------

_KANJI_FIELDS = ["Kanji", "Reading", "Example"]


class TestRewriteForEdgeChange:
    def test_consistent_rewrite_is_accepted(self):
        author = PromptAuthor(
            _ScriptedLLM(["Write a sentence using {{Kanji}} in context."])
        )
        out = author.rewrite_for_edge_change(
            note_type="Kanji",
            base_field="Kanji",
            target_field="Example",
            old_prompt="Write a sentence with {{Kanji}}.",
            kept_deps=[FieldDep(field="Kanji", kind="hard")],
            change=EdgeChange(
                action="toggle", src="Kanji", old_kind="soft", new_kind="hard"
            ),
            known_fields=_KANJI_FIELDS,
            intended_depends_on=[FieldDep(field="Kanji", kind="hard")],
        )
        assert out.ok is True
        assert "{{Kanji}}" in out.prompt

    def test_dropping_a_kept_ref_retries_then_fails_with_old_prompt(self):
        old = "Write a sentence with {{Kanji}}."
        # Both attempts drop the required {{Kanji}} ref → gate fails twice.
        llm = _ScriptedLLM(["Write a generic sentence.", "Still no reference."])
        author = PromptAuthor(llm)
        out = author.rewrite_for_edge_change(
            note_type="Kanji",
            base_field="Kanji",
            target_field="Example",
            old_prompt=old,
            kept_deps=[FieldDep(field="Kanji", kind="hard")],
            change=EdgeChange(action="add", src="Kanji", new_kind="hard"),
            known_fields=_KANJI_FIELDS,
            intended_depends_on=[FieldDep(field="Kanji", kind="hard")],
        )
        assert out.ok is False
        assert out.prompt == old
        assert len(llm.calls) == 2  # one initial attempt + one bounded repair retry

    def test_soft_add_passes_the_gate_against_intended_soft_deps(self):
        # A SOFT add: the intended deps carry kind=soft. The rewrite references {{Reading}};
        # the gate must NOT falsely fail because a bare derived ref defaults to hard.
        author = PromptAuthor(
            _ScriptedLLM(
                ["Write a sentence with {{Kanji}}; if {{Reading}} is present, use it."]
            )
        )
        out = author.rewrite_for_edge_change(
            note_type="Kanji",
            base_field="Kanji",
            target_field="Example",
            old_prompt="Write a sentence with {{Kanji}}.",
            kept_deps=[FieldDep(field="Kanji", kind="hard")],
            change=EdgeChange(action="add", src="Reading", new_kind="soft"),
            known_fields=_KANJI_FIELDS,
            intended_depends_on=[
                FieldDep(field="Kanji", kind="hard"),
                FieldDep(field="Reading", kind="soft"),
            ],
        )
        assert out.ok is True
        assert "{{Reading}}" in out.prompt

    def test_retry_then_succeeds_on_second_attempt(self):
        # First attempt drops {{Kanji}} (fails the gate); the bounded repair retry references
        # it and passes — proving the retry path can recover, not only fail.
        llm = _ScriptedLLM(["A generic sentence.", "Write a sentence using {{Kanji}}."])
        author = PromptAuthor(llm)
        out = author.rewrite_for_edge_change(
            note_type="Kanji",
            base_field="Kanji",
            target_field="Example",
            old_prompt="Write a sentence with {{Kanji}}.",
            kept_deps=[FieldDep(field="Kanji", kind="hard")],
            change=EdgeChange(action="add", src="Kanji", new_kind="hard"),
            known_fields=_KANJI_FIELDS,
            intended_depends_on=[FieldDep(field="Kanji", kind="hard")],
        )
        assert out.ok is True
        assert "{{Kanji}}" in out.prompt
        assert len(llm.calls) == 2  # initial fail + one repair retry that succeeds


class TestImproveInPopover:
    def test_pinned_rewrite_that_adds_a_ref_fails(self):
        old = "Write a sentence using {{Kanji}}."
        # The rewrite sneaks in a new {{Reading}} ref → must fail the pinned gate.
        author = PromptAuthor(
            _ScriptedLLM(
                [
                    "Write using {{Kanji}} and {{Reading}}.",
                    "Write using {{Kanji}} and {{Reading}} again.",
                ]
            )
        )
        out = author.improve_in_popover(
            note_type="Kanji",
            base_field="Kanji",
            target_field="Example",
            prompt=old,
            fixed_deps=[FieldDep(field="Kanji", kind="hard")],
            known_fields=_KANJI_FIELDS,
        )
        assert out.ok is False
        assert out.prompt == old

    def test_pinned_rewrite_keeping_the_dep_set_is_accepted(self):
        author = PromptAuthor(
            _ScriptedLLM(["Carefully write a sentence using {{Kanji}}."])
        )
        out = author.improve_in_popover(
            note_type="Kanji",
            base_field="Kanji",
            target_field="Example",
            prompt="Write using {{Kanji}}.",
            fixed_deps=[FieldDep(field="Kanji", kind="hard")],
            known_fields=_KANJI_FIELDS,
        )
        assert out.ok is True
        assert "{{Kanji}}" in out.prompt


# ---------------------------------------------------------------------------
# Two-way sync: message builders are field-name-agnostic (no vocab leak).
# ---------------------------------------------------------------------------

# Words specific to the vocab domain that must never appear as hard-coded RULES in a generic
# builder (the builders are reused across Kanji, Chemistry, etc.).
_VOCAB_LEAK_WORDS = ("definition", "headword", "ipa", "pronunciation", "vocabulary")


def _assert_no_vocab_leak(message: str) -> None:
    lowered = message.lower()
    leaked = [word for word in _VOCAB_LEAK_WORDS if word in lowered]
    assert not leaked, f"vocab-specific words leaked into a generic builder: {leaked}"


class TestMessageBuildersAreGeneric:
    def test_classify_message_for_chemistry_note_type(self):
        msg = build_classify_deps_message(
            "Chemistry",
            "Compound",
            "Reaction",
            "Describe the reaction of {{Compound}} using {{Catalyst}}.",
            ["Compound", "Catalyst"],
        )
        assert "Chemistry" in msg and "{{Compound}}" in msg
        assert "Compound" in msg and "Catalyst" in msg
        _assert_no_vocab_leak(msg)

    def test_edge_change_message_for_chemistry_note_type(self):
        msg = build_edge_change_message(
            "Chemistry",
            "Compound",
            "Reaction",
            "Describe the reaction of {{Compound}}.",
            [FieldDep(field="Compound", kind="hard")],
            EdgeChange(action="add", src="Catalyst", new_kind="soft"),
        )
        assert "{{Catalyst}}" in msg and "{{Compound}}" in msg
        _assert_no_vocab_leak(msg)

    def test_improve_in_popover_message_for_chemistry_note_type(self):
        msg = build_improve_in_popover_message(
            "Chemistry",
            "Compound",
            "Reaction",
            "Describe the reaction of {{Compound}}.",
            [FieldDep(field="Compound", kind="hard")],
        )
        assert "{{Compound}}" in msg
        _assert_no_vocab_leak(msg)


# ---------------------------------------------------------------------------
# Two-way sync: the auto/improve fold re-classifies ALL refs (the prompt is the source of truth
# for hard/soft), so reconcile re-colours existing edges to the classifier — no longer disjoint.
# ---------------------------------------------------------------------------


class TestAutoSmartReconcileReclassifies:
    def test_fold_recolours_existing_edges_to_classifier(self):
        from omnia.plugins.smart_notes.config import (
            SmartNotesFieldConfig,
            SmartNotesNoteTypeConfig,
        )

        # Auto-smart proposes Example depends on Reading and writes the prompt referencing it.
        config = SmartNotesNoteTypeConfig(
            note_type="Kanji",
            base_field="Kanji",
            fields=[SmartNotesFieldConfig(field="Example", enabled=True)],
        )
        suggestions = {
            "Example": AutoSmartField(
                type="text",
                prompt="Write a sentence using {{Kanji}} and {{Reading}}.",
                depends_on=(AutoSmartDep(field="Reading", kind="soft"),),
            )
        }
        applied = apply_auto_smart(config, suggestions)
        field = applied.fields[0]
        # apply_auto_smart seeds Reading=soft (only the {{ref}}-matching dep is kept).
        reading = next(d for d in field.depends_on if d.field == "Reading")
        assert reading.kind == "soft"

        # The fold classifies ALL refs and reconcile RE-COLOURS every referenced edge to the
        # classifier — the prompt is the source of truth (no longer disjoint / B2). Here the
        # classifier says both are hard, so Reading flips soft→hard and Kanji is added hard.
        reconciled = reconcile_field_deps(
            field.prompt,
            {"Kanji": "hard", "Reading": "hard"},
            list(field.depends_on),
        )
        by_field = {d.field: d for d in reconciled}
        assert (
            by_field["Reading"].kind == "hard"
        )  # re-coloured to the fresh classification
        assert by_field["Kanji"].kind == "hard" and by_field["Kanji"].auto is True


class TestTheAuthorIsToldWhatSilentlyGoesWrong:
    """Two lessons the prompt did not carry, each paid for by a real failure.

    An authored tool inherits whatever the prompt neglects to mention, and both of these fail
    invisibly: the tool simply is not offered, or the field simply never generates.
    """

    def _prompt(self) -> str:
        from omnia.plugins.smart_notes.authoring.tool_author import (
            user_tool_system_prompt,
        )

        return user_tool_system_prompt()

    def test_it_explains_reads_prompt(self):
        """`Tool.reads_prompt` defaults to True, and the prompt never mentioned it.

        So every authored tool kept the prompt's `{{refs}}` as HARD dependency edges even when
        its inputs came entirely from its own params — and a prompt left over from an earlier
        configuration then blocked the field on every note where that other field was empty.
        """
        text = self._prompt()

        assert "reads_prompt" in text
        assert "HARD" in text

    def test_it_explains_that_a_pass_through_tool_declares_every_kind(self):
        # `kinds` gates which fields offer the tool. A clone-a-field tool that declared only
        # 'text' was not offered on the sound field it was written for, with no reason given.
        text = self._prompt()

        assert "PASS-THROUGH" in text

    def test_the_worked_example_demonstrates_reads_prompt(self):
        """The prompt warns that pattern-matching the example is the commonest failure, so the
        example has to model the thing rather than only the rule describing it."""
        text = self._prompt()
        example = text[text.index("class ExtractExtTool") :]

        assert "def reads_prompt" in example

    def test_the_rule_and_the_example_do_not_contradict_each_other(self):
        """Rule 11 used to ask for the example's body "'s inverse", and the example's body was
        already correct.

        A model following the prose rather than the example — which this very prompt calls the
        safer of the two — would then answer False exactly when the param is BLANK, i.e. exactly
        when the tool falls through to the prompt's first ref. The ref loses its edge, the field
        is neither ordered after it nor blocked on it, and on a note where it is still
        ungenerated the tool reads empty and writes nothing. The other branch inverts straight
        back into the 2,700-note block.
        """
        text = self._prompt()
        body = "not str(params.get("
        example = text[text.index("class ExtractExtTool") :]

        assert body in example, "the example no longer shows the body the rule cites"
        rule = text[: text.index("class ExtractExtTool")]
        assert body in rule, "rule 11 stopped stating the body it wants"
        assert (
            "inverse" not in rule
        ), "rule 11 asks for the inverse of a body that is already correct"
