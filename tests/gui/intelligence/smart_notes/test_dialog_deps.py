"""Tests for the Smart Notes controllers' prompt↔graph dependency sync glue.

The off-thread classify + main-thread reconcile + push live on the
:class:`~omnia.gui.intelligence.smart_notes.controllers.graph.GraphController` (Features 1 & 2); the save
cycle guard lives on the :class:`~omnia.gui.intelligence.smart_notes.controllers.config.ConfigController`.
Both take a shared ``SmartNotesContext``; here we hand them a tiny fake context (a
``SimpleNamespace`` exposing just ``eval_js`` / ``build_hub`` / ``friendly`` / ``store`` as each
test needs) so the pure-ish glue runs headless — no Qt stack, no real dialog. The extra ``aqt``
symbols the controllers import at module load are stubbed here before importing them.
"""

from __future__ import annotations

import copy
import json
import types
from typing import Any

import pytest

# --- stub the extra aqt symbols the dialogs package imports at module load ----------------
# Importing any ``dialogs.controllers.*`` submodule first runs the ``dialogs`` package
# __init__, which loads studio.py + prompt.py (and web_dialog.py) — so the Qt symbols all of
# those import at module top have to be in place before the import below runs.
from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.intelligence.smart_notes.controllers.ai_settings_link import (  # noqa: E402
    AiSettingsLinkController,
)
from omnia.gui.intelligence.smart_notes.controllers.authoring import (  # noqa: E402
    AuthoringController,
)
from omnia.gui.intelligence.smart_notes.controllers.config import (  # noqa: E402
    ConfigController,
)
from omnia.gui.intelligence.smart_notes.controllers.graph import (  # noqa: E402
    GraphController,
    _DepPlan,
)
from omnia.plugins.intelligence.smart_notes.config import (  # noqa: E402
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from tests.conftest import FakeLLMProvider as _FakeLLMProvider  # noqa: E402


def _fake_ctx(**overrides: Any) -> types.SimpleNamespace:
    """A minimal stand-in for ``SmartNotesContext`` (only the helpers a test touches).

    ``friendly`` mirrors the real generic-message branch so error-path assertions stay honest;
    ``eval_js`` / ``build_hub`` / ``store`` default to inert stubs and are overridden per test.
    """
    ctx = types.SimpleNamespace(
        eval_js=lambda js: None,
        build_hub=lambda: None,
        friendly=lambda exc, prefix: f"{prefix} — see logs.",
    )
    for key, value in overrides.items():
        setattr(ctx, key, value)
    return ctx


def _graph(**overrides: Any) -> GraphController:
    """A graph controller over a fake context with an empty deps memo."""
    return GraphController(_fake_ctx(**overrides))


class TestOpRegistryCompleteness:
    """Lock the decomposition invariant: these controllers together register EXACTLY the op set
    the page calls, with no op dropped, duplicated, or accidentally re-registered across two
    controllers. Guards future drift when handlers move between controllers."""

    _EXPECTED_OPS = {
        "list_note_types",
        "load",
        "set_base_field",
        "create_field",
        "save",
        "cancel",
        "chain_reads_prompt",
        "graph_recompute",
        "classify_deps",
        "validate_prompt",
        "rewrite_edges",
        "improve_prompt_pinned",
        "auto_smart",
        "improve_prompt",
        "improve_all",
        "preview",
        # Providers, keys, usage and runtimes are the Settings window's ops now
        # (tests/gui/intelligence/settings); Smart Notes only opens it. The clippers are the
        # Clippers page's (tests/gui/shell/clippers); Smart Notes only opens that too.
        "open_ai_settings",
        "open_clippers",
        "save_ai_choice",
        "endpoint_models",
    }

    def test_controllers_cover_every_op_exactly_once(self):
        ctx = _fake_ctx()
        graph = GraphController(ctx)
        controllers = [
            ConfigController(ctx, reject=lambda _note_type: None),
            graph,
            AuthoringController(ctx, graph),
            AiSettingsLinkController(ctx),
        ]
        keys: list[str] = []
        for controller in controllers:
            keys.extend(controller.ops().keys())
        assert len(keys) == len(set(keys)), "an op is registered by two controllers"
        assert set(keys) == self._EXPECTED_OPS


def _row(field: str, prompt: str, depends_on=None) -> dict:
    return {"field": field, "prompt": prompt, "depends_on": depends_on or []}


class TestPlanDepClassification:
    def test_all_refs_become_uncached_items(self):
        ctrl = _graph()
        rows = [
            _row(
                "Example",
                "Use {{Kanji}} and {{Reading}}.",
                [{"field": "Reading", "kind": "soft", "auto": False}],
            )
        ]
        plan = ctrl._plan_dep_classification("Vocab", "Kanji", rows)
        # ALL refs are (re)classified — the prompt is the source of truth for hard/soft, so an
        # existing edge (Reading) is re-read too, not only genuinely-new refs.
        assert plan.uncached_items == [
            ("Example", "Use {{Kanji}} and {{Reading}}.", ["Kanji", "Reading"])
        ]
        assert plan.cached == {}

    def test_row_with_no_new_refs_is_omitted(self):
        ctrl = _graph()
        rows = [_row("Example", "Plain prompt, no refs.")]
        plan = ctrl._plan_dep_classification("Vocab", "Kanji", rows)
        assert plan == _DepPlan()

    def test_memo_hit_skips_the_llm_item(self):
        ctrl = _graph()
        # Pre-seed the memo for this exact (field, prompt) — a prior classify this session.
        ctrl._deps_memo[("Vocab", "Kanji", "Example", "Use {{Kanji}}.")] = {
            "Kanji": "hard"
        }
        rows = [_row("Example", "Use {{Kanji}}.")]
        plan = ctrl._plan_dep_classification("Vocab", "Kanji", rows)
        assert plan.uncached_items == []  # no LLM call needed
        assert plan.cached == {"Example": {"Kanji": "hard"}}


class TestReconcileRows:
    def test_fresh_classification_adds_auto_edges(self):
        ctrl = _graph()
        from omnia.plugins.intelligence.smart_notes.authoring import EdgeKinding

        rows = [_row("Example", "Use {{Kanji}}.")]
        plan = _DepPlan(
            uncached_items=[("Example", "Use {{Kanji}}.", ["Kanji"])], cached={}
        )
        classified = {"Example": (EdgeKinding(field="Kanji", kind="soft"),)}
        items = ctrl._reconcile_rows("Vocab", "Kanji", rows, plan, classified)
        assert items == [
            {
                "field": "Example",
                "depends_on": [{"field": "Kanji", "kind": "soft", "auto": True}],
            }
        ]
        # The fresh verdict is memoised by (field, prompt) for a later re-save.
        assert ctrl._deps_memo[("Vocab", "Kanji", "Example", "Use {{Kanji}}.")] == {
            "Kanji": "soft"
        }

    def test_memo_cached_verdicts_are_used_without_classification(self):
        ctrl = _graph()
        rows = [_row("Example", "Use {{Kanji}}.")]
        plan = _DepPlan(uncached_items=[], cached={"Example": {"Kanji": "hard"}})
        items = ctrl._reconcile_rows("Vocab", "Kanji", rows, plan, {})
        assert items == [
            {
                "field": "Example",
                "depends_on": [{"field": "Kanji", "kind": "hard", "auto": True}],
            }
        ]

    def test_existing_edge_is_recoloured_to_classification(self):
        # The prompt is the source of truth: reconcile RE-COLOURS Reading soft→hard per the fresh
        # classification (its auto=False existence is preserved; only the kind changes).
        ctrl = _graph()
        from omnia.plugins.intelligence.smart_notes.authoring import EdgeKinding

        rows = [
            _row(
                "Example",
                "Use {{Kanji}} and {{Reading}}.",
                [{"field": "Reading", "kind": "soft", "auto": False}],
            )
        ]
        plan = _DepPlan(
            uncached_items=[("Example", rows[0]["prompt"], ["Kanji", "Reading"])],
            cached={},
        )
        classified = {
            "Example": (
                EdgeKinding(field="Kanji", kind="hard"),
                EdgeKinding(field="Reading", kind="hard"),
            )
        }
        items = ctrl._reconcile_rows("Vocab", "Kanji", rows, plan, classified)
        deps = {d["field"]: d for d in items[0]["depends_on"]}
        assert deps["Reading"] == {"field": "Reading", "kind": "hard", "auto": False}
        assert deps["Kanji"] == {"field": "Kanji", "kind": "hard", "auto": True}

    def test_vanished_auto_edge_is_dropped_with_no_classification(self):
        ctrl = _graph()
        rows = [
            _row(
                "Example",
                "No references anymore.",
                [{"field": "Kanji", "kind": "hard", "auto": True}],
            )
        ]
        # No new refs → no classify; reconcile still drops the stale auto edge.
        plan = _DepPlan()
        items = ctrl._reconcile_rows("Vocab", "Kanji", rows, plan, {})
        assert items == [{"field": "Example", "depends_on": []}]


class TestValidatePromptBoundary:
    """The graph→prompt popover's live guard rail (``on_validate_prompt``): SYNCHRONOUS, no LLM.
    A candidate must derive EXACTLY the full intended dependency edge set at the node.
    """

    def _validate(self, monkeypatch, *, prompt, intended, known):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(
            anki_compat, "note_type_field_names", lambda nt: list(known)
        )
        ctrl = _graph()
        return ctrl.on_validate_prompt(
            {
                "note_type": "Vocab",
                "base_field": "Word",
                "target_field": "Definition",
                "prompt": prompt,
                "intended_depends_on": intended,
            }
        )

    def test_clean_reword_same_refs_is_ok(self, monkeypatch):
        res = self._validate(
            monkeypatch,
            prompt="Write the definition of {{Word}} in one line.",
            intended=[{"field": "Word", "kind": "hard"}],
            known=["Word", "Definition", "Note"],
        )
        assert res["consistency"]["ok"] is True
        assert res["consistency"]["added_fields"] == []
        assert res["consistency"]["removed_fields"] == []

    def test_extra_ref_fails_with_added_field_message(self, monkeypatch):
        res = self._validate(
            monkeypatch,
            prompt="Define {{Word}} using {{Note}}.",  # Note is not in the intended set
            intended=[{"field": "Word", "kind": "hard"}],
            known=["Word", "Definition", "Note"],
        )
        assert res["consistency"]["ok"] is False
        assert "note" in res["consistency"]["added_fields"]
        assert any("note" in m.lower() for m in res["consistency"]["messages"])

    def test_dropped_ref_fails_with_removed_field_message(self, monkeypatch):
        res = self._validate(
            monkeypatch,
            prompt="A definition.",  # dropped {{Word}}
            intended=[{"field": "Word", "kind": "hard"}],
            known=["Word", "Definition", "Note"],
        )
        assert res["consistency"]["ok"] is False
        assert "word" in res["consistency"]["removed_fields"]

    def test_brace_syntax_error_is_reported(self, monkeypatch):
        res = self._validate(
            monkeypatch,
            prompt="Define {{Word",  # unclosed
            intended=[{"field": "Word", "kind": "hard"}],
            known=["Word", "Definition"],
        )
        assert res["syntax_errors"]
        assert res["consistency"]["ok"] is False


class TestRewriteEdgesThreadRouting:
    """Mirror of the classify thread-routing guard: the rewrite push must happen ONLY in the
    run_in_background success callback (main thread), never inside the worker (off-main eval_js
    is a native Qt segfault)."""

    def test_push_is_in_the_success_callback_not_the_worker(self, monkeypatch):
        from omnia.core.system import anki_compat
        from tests.conftest import FakeLLMProvider

        monkeypatch.setattr(
            anki_compat,
            "note_type_field_names",
            lambda nt: ["Word", "Definition", "Reading"],
        )
        captured: dict = {}

        def fake_run(op, *, on_success, on_failure=None, parent=None, label=None):
            captured["op"] = op
            captured["on_success"] = on_success

        monkeypatch.setattr(anki_compat, "run_in_background", fake_run)

        evals: list[str] = []
        ctrl = _graph(
            eval_js=lambda js: evals.append(js),
            build_hub=lambda: types.SimpleNamespace(
                llm=lambda: FakeLLMProvider(text="Define {{Word}} clearly.")
            ),
        )

        ctrl.on_rewrite_edges(
            {
                "note_type": "Vocab",
                "base_field": "Word",
                "changes": [
                    {
                        "target": "Definition",
                        "old_prompt": "Define {{Word}}.",
                        "kept_deps": [],
                        "change": {
                            "action": "toggle",
                            "src": "Word",
                            "new_kind": "soft",
                        },
                        "intended_depends_on": [{"field": "Word", "kind": "soft"}],
                    }
                ],
            }
        )
        # The worker computes off-thread — it must NOT touch the WebView.
        result = captured["op"]()
        assert evals == []
        # The success callback (main thread) is the only place that pushes.
        captured["on_success"](result)
        assert any("__snRewriteResult" in js for js in evals)
        assert result and result[0]["field"] == "Definition"


class TestImprovePinnedThreadRouting:
    def test_push_is_in_the_success_callback_not_the_worker(self, monkeypatch):
        from omnia.core.system import anki_compat
        from tests.conftest import FakeLLMProvider

        monkeypatch.setattr(
            anki_compat, "note_type_field_names", lambda nt: ["Word", "Definition"]
        )
        captured: dict = {}

        def fake_run(op, *, on_success, on_failure=None, parent=None, label=None):
            captured["op"] = op
            captured["on_success"] = on_success

        monkeypatch.setattr(anki_compat, "run_in_background", fake_run)

        evals: list[str] = []
        ctrl = _graph(
            eval_js=lambda js: evals.append(js),
            build_hub=lambda: types.SimpleNamespace(
                llm=lambda: FakeLLMProvider(text="Define {{Word}} concisely.")
            ),
        )

        ctrl.on_improve_prompt_pinned(
            {
                "note_type": "Vocab",
                "base_field": "Word",
                "target_field": "Definition",
                "prompt": "Define {{Word}}.",
                "fixed_deps": [{"field": "Word", "kind": "hard"}],
            }
        )
        result = captured["op"]()
        assert evals == []
        captured["on_success"](result)
        # W1: the pinned improve pushes to the DEDICATED popover hook, NEVER the prompt editor's
        # shared __snImproveResult (so a stale result can't fall through and write a row).
        assert any("__snDiffImproveResult" in js for js in evals)
        assert not any(
            "__snImproveResult(" in js and "__snDiffImproveResult" not in js
            for js in evals
        )


class TestSaveCycleGuard:
    """The save-path persistence backstop (W2): a cyclic config is refused, not persisted."""

    def _save(self, rows, stored: SmartNotesSettings | None = None, options=None):
        """Run ``on_save`` over a fake store holding ``stored``; return (result, saved)."""
        from omnia.core.components.config.models import LLMSettings

        saved: list[SmartNotesSettings] = []
        settings = SmartNotesSettings() if stored is None else stored
        store = types.SimpleNamespace(
            load=lambda: settings, save=lambda updated: saved.append(updated)
        )
        # The save resolves stored pins through the provider settings, as the real context's
        # repo provides them.
        repo = types.SimpleNamespace(llm_settings=lambda: LLMSettings())
        ctrl = ConfigController(
            _fake_ctx(store=store, repo=repo), reject=lambda _note_type: None
        )
        payload = {
            "note_type": "Vocab",
            "base_field": "Word",
            "rows": rows,
            "decks": [],
        }
        if options is not None:
            payload["options"] = options
        result = ctrl.on_save(payload)
        return result, saved

    def test_cyclic_config_is_rejected_and_not_persisted(self):
        rows = [
            _row("A", "", [{"field": "B", "kind": "hard"}]),
            _row("B", "", [{"field": "A", "kind": "hard"}]),
        ]
        for r in rows:
            r["enabled"] = True
        result, saved = self._save(rows)
        assert "cycle" in (result.get("error") or "").lower()
        assert saved == []  # nothing written

    def test_acyclic_config_saves(self):
        rows = [_row("Definition", "Define {{Word}}")]
        rows[0]["enabled"] = True
        result, _ = self._save(rows)
        assert result == {"ok": True}

    def test_a_stored_tool_chain_survives_a_save_from_this_page(self):
        # A payload that carries NO ``tools`` key never rendered a chain (an older page, a
        # partial payload) — saving from it must NOT be how a chain configured elsewhere gets
        # deleted. (A page that DOES render the picker posts the key, so clearing still works.)
        stored = SmartNotesSettings(
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Vocab",
                    base_field="Word",
                    fields=[
                        SmartNotesFieldConfig(
                            field="Definition",
                            enabled=True,
                            prompt="Define {{Word}}",
                            tools=[
                                FieldToolConfig(tool="cloze"),
                                FieldToolConfig(tool="ai"),
                            ],
                        )
                    ],
                )
            ]
        )
        rows = [_row("Definition", "Define {{Word}}")]
        rows[0]["enabled"] = True

        result, saved = self._save(rows, stored)

        assert result == {"ok": True}
        persisted = saved[0].note_type_config("Vocab")
        assert persisted is not None
        assert [t.tool for t in persisted.fields[0].tools] == ["cloze", "ai"]


class TestConcurrencyOptionSaveCycle:
    """The Advanced pane's worker count must survive a save that does not mention it."""

    _save = TestSaveCycleGuard._save

    def _rows(self):
        rows = [_row("Definition", "Define {{Word}}")]
        rows[0]["enabled"] = True
        return rows

    def test_a_payload_that_omits_the_option_does_not_reset_it(self):
        # An older page — or one where seeding failed — sends no key. Treating that as "the
        # user chose the default" is how a value set on another device silently disappears.
        stored = SmartNotesSettings(max_concurrent_generations=7)

        _result, saved = self._save(self._rows(), stored, options={})

        assert saved[0].max_concurrent_generations == 7

    def test_a_sent_value_is_persisted(self):
        _result, saved = self._save(
            self._rows(), None, options={"max_concurrent_generations": 5}
        )

        assert saved[0].max_concurrent_generations == 5

    def test_a_nonsense_value_falls_back_to_the_stored_one(self):
        # JavaScript will happily post Infinity or null for a number input; an unbounded worker
        # count is an unbounded fan-out at the provider.
        stored = SmartNotesSettings(max_concurrent_generations=4)

        _result, saved = self._save(
            self._rows(), stored, options={"max_concurrent_generations": None}
        )

        assert saved[0].max_concurrent_generations == 4

    def test_an_out_of_range_value_is_clamped_not_rejected(self):
        _result, saved = self._save(
            self._rows(), None, options={"max_concurrent_generations": 9999}
        )

        assert saved[0].max_concurrent_generations == 16

    def test_a_payload_that_omits_the_batch_size_does_not_reset_it(self):
        # The stakes are higher for this one than for the worker count: its default is 1, i.e.
        # OFF, so treating an absent key as "the default" would silently switch off grouping the
        # user turned on somewhere else.
        stored = SmartNotesSettings(batch_notes_per_call=8)

        _result, saved = self._save(self._rows(), stored, options={})

        assert saved[0].batch_notes_per_call == 8

    def test_a_sent_batch_size_is_persisted(self):
        _result, saved = self._save(
            self._rows(), None, options={"batch_notes_per_call": 6}
        )

        assert saved[0].batch_notes_per_call == 6

    def test_an_out_of_range_batch_size_is_clamped_not_rejected(self):
        _result, saved = self._save(
            self._rows(), None, options={"batch_notes_per_call": 9999}
        )

        assert saved[0].batch_notes_per_call == 20

    def test_an_infinite_batch_size_falls_back_instead_of_clamping(self):
        # ADR-011's post-mortem: Number("1e999") is Infinity, and a number input will post it.
        # There is no honest clamp for "not a number" — a wildly out-of-range VALUE is a slider
        # pushed too far, but Infinity is a broken payload, so the stored value stands.
        stored = SmartNotesSettings(batch_notes_per_call=5)

        _result, saved = self._save(
            self._rows(), stored, options={"batch_notes_per_call": float("inf")}
        )

        assert saved[0].batch_notes_per_call == 5

    def test_saving_an_untouched_pane_writes_no_performance_key_at_all(self):
        """Opening the dialog and pressing Save must not start writing these two keys.

        The pane always posts both numbers when its controls render, so the controller cannot
        tell "the user chose 8" from "the seeded 8 came back unchanged" by presence alone — it
        compares against the STORED value. Naming a key in ``copy(update=…)`` marks it set, and
        :meth:`SmartNotesSettings.dict` serializes exactly the keys that are set, so including an
        unchanged value would make every save write two keys a pre-ADR-010 device rejects with a
        crash on every note-add hook.
        """
        defaults = {
            "max_concurrent_generations": SmartNotesSettings.__fields__[
                "max_concurrent_generations"
            ].default,
            "batch_notes_per_call": SmartNotesSettings.__fields__[
                "batch_notes_per_call"
            ].default,
        }

        _result, saved = self._save(self._rows(), None, options=dict(defaults))

        blob = saved[0].dict()
        assert "max_concurrent_generations" not in blob
        assert "batch_notes_per_call" not in blob

    def test_choosing_this_build_s_default_on_purpose_is_written(self):
        """The other half: a real change TO the default value must persist.

        The old prune dropped any value equal to the current default, so the day the default
        moved to 8 a user who deliberately picked 8 wrote nothing and every other device kept
        running its own default. Changing 4 -> 8 is a change, and it is stored as one.
        """
        default = SmartNotesSettings.__fields__["max_concurrent_generations"].default
        stored = SmartNotesSettings(max_concurrent_generations=4)

        _result, saved = self._save(
            self._rows(), stored, options={"max_concurrent_generations": default}
        )

        assert saved[0].dict()["max_concurrent_generations"] == default


class TestClassifyDepsThreadRouting:
    """Guards the single most dangerous invariant: an off-main-thread eval_js is a native Qt
    segfault, so the page push must happen ONLY in the run_in_background success callback (main
    thread), NEVER inside the worker. A refactor that moved the push into the worker would pass
    every other test and crash users — this catches it."""

    def test_push_is_in_the_success_callback_not_the_worker(self, monkeypatch):
        from omnia.core.system import anki_compat
        from tests.conftest import FakeLLMProvider

        captured: dict = {}

        def fake_run(op, *, on_success, on_failure=None, parent=None, label=None):
            captured["op"] = op
            captured["on_success"] = on_success

        monkeypatch.setattr(anki_compat, "run_in_background", fake_run)

        evals: list[str] = []
        ctrl = _graph(
            eval_js=lambda js: evals.append(js),
            build_hub=lambda: types.SimpleNamespace(
                llm=lambda: FakeLLMProvider(
                    text='{"Example": [{"field": "Kanji", "kind": "hard"}]}'
                )
            ),
        )

        ctrl.on_classify_deps(
            {
                "note_type": "Vocab",
                "base_field": "Kanji",
                "rows": [_row("Example", "Use {{Kanji}}.")],
            }
        )
        # The worker (op) computes off-thread — it must NOT touch the WebView.
        result = captured["op"]()
        assert evals == []
        # The success callback (main thread) is the only place that pushes.
        captured["on_success"](result)
        assert any("__snDepsResult" in js for js in evals)


class TestThePreviewNamesOnlyWhatWasRead:
    """The panel lists INPUTS, and a dependency is not an input.

    ``rule_prerequisites`` unions what a rule reads with its explicit ``depends_on`` — ordering
    edges: an ``auto`` classifier edge left behind by a prompt the chain stopped reading, a
    hand-drawn SOFT edge that by definition only orders. Listing those names a field the run
    never opened, with a sample value attached, which reads as "this is what I ran against".
    Wide in a way that looks right, which is why it needs a test that says no.
    """

    def _rule(self, **kw):
        from omnia.plugins.intelligence.smart_notes.config import (
            CompiledToolSpec,
            SmartNotesFieldRule,
        )

        base = {
            "note_type": "Vocab",
            "base_field": "Word",
            "target_field": "Audio",
            "kind": "tts",
            "tools": (
                CompiledToolSpec(name="cloze", params={"sentence_field": "Backup"}),
            ),
        }
        base.update(kw)
        return SmartNotesFieldRule(**base)

    def _shown(self, rule, fields=None):
        from omnia.gui.intelligence.smart_notes.controllers.authoring import (
            AuthoringController,
        )

        controller = AuthoringController.__new__(AuthoringController)
        return [
            entry["field"]
            for entry in controller._preview_inputs(rule, fields or {"WORD": "cat"})
        ]

    def test_a_leftover_prompt_ref_is_not_listed(self):
        """The motivating case, all the way through.

        A field with a stale ``{{WORD}}`` prompt and a Clone Field tool: the prompt text is
        still there, so the classifier keeps a ``FieldDep(WORD, auto=True)`` on the rule. The
        chain never reads the prompt, so WORD is not an input — it is only an edge.
        """
        from omnia.plugins.intelligence.smart_notes.config import FieldDep

        rule = self._rule(
            prompt="say {{WORD}}",
            depends_on=[FieldDep(field="WORD", kind="hard", auto=True)],
        )

        assert self._shown(rule) == [
            "Backup"
        ], "the preview named the prompt the chain never read, beside the field it did"

    def test_a_hand_drawn_soft_edge_is_not_listed(self):
        # Soft means "order me after this", never "read this". The general form of the above.
        from omnia.plugins.intelligence.smart_notes.config import FieldDep

        rule = self._rule(
            depends_on=[FieldDep(field="Meaning", kind="soft", auto=False)]
        )

        assert self._shown(rule) == ["Backup"]

    def test_a_prompt_the_chain_DOES_read_is_listed(self):
        # The negative must not overshoot: an `ai` tool's inputs ARE its prompt refs.
        from omnia.plugins.intelligence.smart_notes.config import (
            CompiledToolSpec,
            FieldDep,
        )

        rule = self._rule(
            prompt="define {{WORD}}",
            tools=(CompiledToolSpec(name="ai"),),
            depends_on=[FieldDep(field="WORD", kind="hard", auto=True)],
        )

        assert self._shown(rule) == ["WORD"]


class TestThePreviewSaysWhatItActuallyRead:
    """The inputs a preview reports must be the inputs it used.

    `rule_source_fields` answers only the prompt's `{{refs}}` and the rule's `source_field`;
    ordering, blocking and the graph all use `rule_prerequisites`, which UNIONs those with the
    fields a TOOL's params name. The preview used the narrow one — so a row whose chain reads
    `Example 1 (audio) (backup)` reported `{{WORD}}`, the prompt that chain never touches, and
    described a run that did not happen.
    """

    def _inputs(self, rule, fields):
        from omnia.gui.intelligence.smart_notes.controllers.authoring import (
            AuthoringController,
        )

        controller = AuthoringController.__new__(AuthoringController)
        return controller._preview_inputs(rule, fields)

    def _rule(self, **kw):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesFieldConfig,
        )
        from omnia.plugins.intelligence.smart_notes.engine import compile_field_rule

        row = SmartNotesFieldConfig(
            field="Audio", enabled=True, type="text", tools=[], **kw
        )
        return compile_field_rule(row, "Word")

    def test_a_field_a_tool_param_names_is_shown(self, monkeypatch):
        """The case that was wrong: the tool's input, not the prompt's."""
        from omnia.plugins.intelligence.smart_notes.config import CompiledToolSpec

        rule = self._rule(prompt="say {{Word}}").copy(
            update={
                "tools": (
                    CompiledToolSpec(
                        name="cloze", params={"sentence_field": "Sentence"}
                    ),
                )
            }
        )

        shown = [row["field"] for row in self._inputs(rule, {"Sentence": "a sentence"})]

        assert "Sentence" in shown

    def test_its_sample_value_comes_along(self):
        from omnia.plugins.intelligence.smart_notes.config import CompiledToolSpec

        rule = self._rule(prompt="say {{Word}}").copy(
            update={
                "tools": (
                    CompiledToolSpec(
                        name="cloze", params={"sentence_field": "Sentence"}
                    ),
                )
            }
        )

        shown = {
            row["field"]: row["value"]
            for row in self._inputs(rule, {"Sentence": "a sentence"})
        }

        assert shown["Sentence"] == "a sentence"

    def test_a_promptless_field_still_reports_its_source(self):
        # The one case where what generation READS is wider than what it DEPENDS on: the base
        # field is always present, so it is not an edge — but the run does read it, and a
        # preview claiming to have run on nothing is worse than a redundant row.
        rule = self._rule()

        shown = [row["field"] for row in self._inputs(rule, {"Word": "survive"})]

        assert shown == ["Word"]


class TestPreviewRunsTheRowsToolChain:
    """Sync point 5: ▶ Preview must run the row's OWN chain, not always the AI path.

    The preview builds its rule straight from the posted row, so before the picker landed it
    inherited the default ``("ai",)`` chain. A row configured "cloze → ai" would then preview an
    LLM call the real run never makes — wrong output AND a bill for it.
    """

    class _CountingLLM(_FakeLLMProvider):
        """A real ``LLMProvider`` subclass — the preview drives the whole interface."""

        def __init__(self) -> None:
            super().__init__()
            self.prompts: list[str] = []

        def generate_text(
            self, prompt, *, system=None, temperature=0.7, max_tokens=None
        ):
            self.prompts.append(prompt)
            return f"llm:{prompt}"

    class _Note:
        def __init__(self, fields: dict[str, str]) -> None:
            self._fields = fields

        def keys(self):
            return list(self._fields)

        def __getitem__(self, key: str) -> str:
            return self._fields[key]

    def _preview(self, monkeypatch, row: dict) -> tuple[list[str], list[str]]:
        """Run ``on_preview`` inline and return (pushed js, LLM prompts)."""
        from omnia.core.system import anki_compat

        llm = self._CountingLLM()
        monkeypatch.setattr(
            anki_compat,
            "random_note_of_type",
            lambda nt: self._Note(
                {"Word": "survive", "Sentence": "They survived.", "Cloze": ""}
            ),
        )
        captured: dict[str, Any] = {}

        def fake_run(op, *, on_success, on_failure=None, parent=None, label=None):
            captured["result"] = op()
            on_success(captured["result"])

        monkeypatch.setattr(anki_compat, "run_in_background", fake_run)
        evals: list[str] = []
        ctx = _fake_ctx(
            eval_js=lambda js: evals.append(js),
            build_hub=lambda: types.SimpleNamespace(
                llm=lambda **kwargs: llm, tts=lambda **kwargs: None
            ),
            result_payload=lambda result: {"kind": result.kind, "text": result.text},
        )
        AuthoringController(ctx, GraphController(ctx)).on_preview(row)
        return evals, llm.prompts

    def _row(self, **kw) -> dict:
        row = {
            "note_type": "Vocab",
            "base_field": "Word",
            "field": "Cloze",
            "type": "text",
            "prompt": "Cloze {{Word}} in {{Sentence}}",
            "provider": "",
            "model": "",
            "voice": "",
            "language": "",
            "tools": [],
        }
        row.update(kw)
        return row

    def test_a_cloze_row_previews_the_cloze_never_the_llm(self, monkeypatch):
        evals, prompts = self._preview(
            monkeypatch,
            self._row(
                tools=[
                    {"tool": "cloze", "params": {"sentence_field": "Sentence"}},
                    {"tool": "ai", "params": {}},
                ]
            ),
        )

        assert prompts == []  # the LLM was never asked
        # The mask, not Anki cloze markup: eight letters, first one shown.
        assert "They s_______." in evals[0]

    def test_a_row_the_page_posted_with_no_chain_previews_nothing(self, monkeypatch):
        """Unticking every tool must not reach a provider.

        It used to: an empty chain compiled to `ai`, so Preview generated — and billed — with a
        tool the row does not list, and the only hint was a chip in a column. The preview says
        why instead of guessing.
        """
        evals, prompts = self._preview(monkeypatch, self._row())

        assert prompts == [], "it called the provider for a row with no tool"
        assert "No tool is configured" in evals[0]


class _Col:
    """A collection whose config is a dict, and which records every write."""

    def __init__(self, conf: dict[str, Any]) -> None:
        self.conf = conf
        self.writes: list[str] = []

    def get_config(self, key: str, default: Any = None) -> Any:
        return copy.deepcopy(self.conf.get(key, default))

    def set_config(self, key: str, value: Any) -> None:
        self.writes.append(key)
        self.conf[key] = value


def _pinned_blob(*note_types: str) -> dict[str, Any]:
    """A stored blob whose note types pin the retired slot, as an older build wrote it."""
    return SmartNotesSettings(
        note_types=[
            SmartNotesNoteTypeConfig(
                note_type=name,
                base_field="Word",
                fields=[
                    SmartNotesFieldConfig(
                        field="Meaning",
                        enabled=True,
                        type="text",
                        provider="openai_compatible",
                        model="omnia-local",
                    ),
                    SmartNotesFieldConfig(
                        field="Audio",
                        enabled=True,
                        type="tts",
                        provider="openai_compatible",
                    ),
                ],
            )
            for name in note_types
        ]
    ).dict()


class TestAPinOnTheRetiredSlotIsShownAsItsEndpoint:
    """The table shows a field pinned to `openai_compatible` as the endpoint the slot moved
    to, and a save keeps the STORED id unless the user picks another provider for that row.

    The collection is shared by every device, each with its own providers.toml (ADR-022).
    `openai_compatible` resolves on all of them; `custom:Self-hosted` is a label THIS machine
    chose. On a device whose slot got another label it is someone else's server, and on the
    previous release it is not listed, so that device's picker shows "(inherit)" and its next
    save un-pins the field everywhere.
    """

    def _controller(self, config_dir, monkeypatch, blob, *, moved=True):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader
        from omnia.core.system import anki_compat
        from omnia.plugins.intelligence.smart_notes.generation.records.store import (
            SmartNotesStore,
        )

        (config_dir / "providers.toml").write_text(
            '[llm.openai_compatible]\nbase_url = "https://gpu.example/v1"\n'
            'api_key = "k"\n',
            encoding="utf-8",
        )
        repo = ConfigRepository(ConfigLoader(config_dir))
        if moved:
            repo.migrate_legacy_endpoint()
        monkeypatch.setattr(
            anki_compat,
            "note_type_field_names",
            lambda _nt: ["Word", "Meaning", "Audio"],
        )
        monkeypatch.setattr(anki_compat, "find_note_ids", lambda _query: [])
        col = _Col({"omnia:smart_notes": blob})
        store = SmartNotesStore(col_provider=lambda: col)
        ctx = _fake_ctx(
            repo=repo, store=store, settings=store.load, all_decks=lambda: []
        )
        return ConfigController(ctx, reject=lambda _note_type: None), col

    @staticmethod
    def _providers(payload: dict[str, Any]) -> dict[str, str]:
        return {row["field"]: row["provider"] for row in payload["rows"]}

    @staticmethod
    def _save_vocab(
        controller: ConfigController, picks: dict[str, str] | None = None
    ) -> None:
        """Open Vocab, choose each ``picks`` provider in its row, and press Save."""
        payload = controller.load_payload_for("Vocab")
        for row in payload["rows"]:
            row["provider"] = (picks or {}).get(row["field"], row["provider"])
        result = controller.on_save(
            {
                "note_type": "Vocab",
                "base_field": payload["base_field"],
                "rows": payload["rows"],
                "decks": payload["decks"],
            }
        )
        assert result == {"ok": True}

    def test_a_moved_slot_shows_as_its_endpoint(self, config_dir, monkeypatch):
        controller, _col = self._controller(
            config_dir, monkeypatch, _pinned_blob("Vocab")
        )

        shown = self._providers(controller.load_payload_for("Vocab"))

        assert shown["Meaning"] == "custom:Self-hosted"
        assert shown["Audio"] == "openai_compatible"  # a TTS id: nothing retired it

    def test_switching_the_base_field_shows_it_the_same_way(
        self, config_dir, monkeypatch
    ):
        controller, _col = self._controller(
            config_dir, monkeypatch, _pinned_blob("Vocab")
        )

        shown = self._providers(
            controller.on_set_base_field({"note_type": "Vocab", "base_field": "Word"})
        )

        assert shown["Meaning"] == "custom:Self-hosted"

    def test_an_unmoved_slot_shows_as_it_is(self, config_dir, monkeypatch):
        controller, _col = self._controller(
            config_dir, monkeypatch, _pinned_blob("Vocab"), moved=False
        )

        shown = self._providers(controller.load_payload_for("Vocab"))

        assert shown["Meaning"] == "openai_compatible"

    def test_looking_writes_nothing(self, config_dir, monkeypatch):
        controller, col = self._controller(
            config_dir, monkeypatch, _pinned_blob("Vocab")
        )

        controller.load_payload_for("Vocab")
        controller.on_set_base_field({"note_type": "Vocab", "base_field": "Word"})

        assert col.writes == []

    @staticmethod
    def _saved_providers(col: _Col, note_type: str = "Vocab") -> dict[str, str]:
        saved = {
            nt["note_type"]: nt for nt in col.conf["omnia:smart_notes"]["note_types"]
        }
        return {f["field"]: f["provider"] for f in saved[note_type]["fields"]}

    def test_an_untouched_save_keeps_the_stored_id(self, config_dir, monkeypatch):
        """Editing another row and saving must not trade a pin every device resolves for a
        label only this one has."""
        controller, col = self._controller(
            config_dir, monkeypatch, _pinned_blob("Vocab")
        )

        self._save_vocab(controller)

        assert self._saved_providers(col) == {
            "Meaning": "openai_compatible",
            "Audio": "openai_compatible",
        }

    def test_an_untouched_save_leaves_the_note_type_as_it_was(
        self, config_dir, monkeypatch
    ):
        blob = _pinned_blob("Vocab")
        before = json.dumps(blob["note_types"][0])
        controller, col = self._controller(config_dir, monkeypatch, blob)

        self._save_vocab(controller)

        assert json.dumps(col.conf["omnia:smart_notes"]["note_types"][0]) == before

    @pytest.mark.parametrize("chosen", ["gemini", ""], ids=["another", "inherit"])
    def test_a_row_the_user_repins_is_written_as_chosen(
        self, config_dir, monkeypatch, chosen
    ):
        controller, col = self._controller(
            config_dir, monkeypatch, _pinned_blob("Vocab")
        )

        self._save_vocab(controller, picks={"Meaning": chosen})

        assert self._saved_providers(col)["Meaning"] == chosen

    def test_every_other_note_type_is_left_byte_for_byte(self, config_dir, monkeypatch):
        blob = _pinned_blob("Vocab", "Grammar")
        stored = {nt["note_type"]: json.dumps(nt) for nt in blob["note_types"]}
        controller, col = self._controller(config_dir, monkeypatch, blob)

        self._save_vocab(controller)

        saved = {
            nt["note_type"]: json.dumps(nt)
            for nt in col.conf["omnia:smart_notes"]["note_types"]
        }
        assert saved["Grammar"] == stored["Grammar"]

    def test_the_saved_rows_carry_no_new_keys(self, config_dir, monkeypatch):
        """An older build validating the blob sees the keys it always saw."""
        blob = _pinned_blob("Vocab")
        stored = {f["field"]: set(f) for f in blob["note_types"][0]["fields"]}
        controller, col = self._controller(config_dir, monkeypatch, blob)

        self._save_vocab(controller)

        saved_fields = col.conf["omnia:smart_notes"]["note_types"][0]["fields"]
        assert {f["field"]: set(f) for f in saved_fields} == stored


class TestTheAiSettingsLink:
    """Smart Notes opens the AI settings (their pane, or their window), then re-offers what they
    may have changed."""

    def _ctx(self, config_dir, evals):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader
        from omnia.gui.intelligence.smart_notes.context import SmartNotesContext

        class _VoiceCache:
            def load(self) -> dict:
                return {}

        return SmartNotesContext(
            eval_js=evals.append,
            parent_widget=lambda: "the-dialog",
            repo=ConfigRepository(ConfigLoader(config_dir)),
            store=None,
            native_manager=None,
            voice_cache=_VoiceCache(),
        )

    def _open(self, config_dir, monkeypatch, tab, while_open=None):
        import omnia.gui.intelligence.settings.dialog as ai_dialog

        evals: list[str] = []
        ctx = self._ctx(config_dir, evals)
        opened: list = []

        def fake_open(repo, parent=None, *, tab=""):
            opened.append((repo, parent, tab))
            if while_open:
                while_open(repo)

        monkeypatch.setattr(ai_dialog, "open_ai_settings", fake_open)
        # The root conftest's QTimer runs the deferred open inline.
        AiSettingsLinkController(ctx).on_open_ai_settings({"tab": tab})
        return ctx, opened, evals

    def test_in_the_settings_window_it_opens_their_pane_on_the_tab(
        self, config_dir, monkeypatch
    ):
        import omnia.gui.intelligence.settings.dialog as ai_dialog

        monkeypatch.setattr(
            ai_dialog,
            "open_ai_settings",
            lambda *a, **k: pytest.fail("a window opened"),
        )
        opened: list = []
        ctx = self._ctx(config_dir, [])

        AiSettingsLinkController(
            ctx, open_pane=lambda pane, script: opened.append((pane, script))
        ).on_open_ai_settings({"tab": "keys"})

        assert opened == [
            (
                "settings:AI",
                'window.aiSettings && window.aiSettings.showTab("keys");',
            )
        ]

    def test_it_opens_the_window_on_the_tab_asked_for(self, config_dir, monkeypatch):
        ctx, opened, _evals = self._open(config_dir, monkeypatch, "runtimes")

        assert opened == [(ctx.repo, "the-dialog", "runtimes")]

    def test_an_endpoint_added_there_reaches_the_pickers_here(
        self, config_dir, monkeypatch
    ):
        _ctx, _opened, evals = self._open(
            config_dir,
            monkeypatch,
            "keys",
            while_open=lambda repo: repo.add_custom_provider("llm", "gpu"),
        )

        assert len(evals) == 1 and evals[0].startswith("window.__snCatalogRefreshed(")
        fresh = json.loads(evals[0][len("window.__snCatalogRefreshed(") : -2])
        assert "custom:gpu" in fresh["llm_providers"]

    def test_the_refreshed_catalog_keeps_smart_notes_random_voices(
        self, config_dir, monkeypatch
    ):
        _ctx, _opened, evals = self._open(config_dir, monkeypatch, "keys")

        fresh = json.loads(evals[0][len("window.__snCatalogRefreshed(") : -2])
        assert "random_voices" in fresh


class TestTheHubFollowsSmartNotesOwnChoice:
    """Its previews, Auto-prompt and Improve reach what its generations reach (ADR-034)."""

    class _VoiceCache:
        def load(self) -> dict:
            return {}

    def _repo(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader

        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.update_section(
            "ai_presets",
            {"smart_notes": {"text": {"provider": "gemini", "model": "flash"}}},
        )
        return repo

    def test_the_smart_notes_window_follows_its_choice(self, config_dir):
        from omnia.core.intelligence.providers.presets import AIChoice
        from omnia.gui.intelligence.smart_notes.context import SmartNotesContext

        ctx = SmartNotesContext(
            eval_js=lambda js: None,
            parent_widget=lambda: None,
            repo=self._repo(config_dir),
            store=None,
            native_manager=None,
            voice_cache=self._VoiceCache(),
        )

        assert ctx.build_hub().preset_choice("text") == AIChoice("gemini", "flash")

    def test_the_ai_settings_playground_tests_omnias_default(self, config_dir):
        from omnia.core.intelligence.providers.presets import AIChoice
        from omnia.gui.intelligence.settings.context import AiSettingsContext

        ctx = AiSettingsContext(
            eval_js=lambda js: None,
            parent_widget=lambda: None,
            repo=self._repo(config_dir),
            native_manager=None,
            voice_cache=self._VoiceCache(),
        )

        assert ctx.build_hub().preset_choice("text") == AIChoice()


class TestTheOneOffPromptUsesSmartNotesHub:
    """The field menu's custom prompt generates with the plugin's own hub (ADR-034)."""

    def test_it_is_handed_the_plugins_providers(self, monkeypatch):
        import omnia.gui.intelligence.smart_notes.prompt as dialogs
        from omnia.plugins.intelligence.smart_notes.generation import field_menu

        made: list = []

        class _Dialog:
            def __init__(self, providers, **_kwargs) -> None:
                made.append(providers)

            def exec(self) -> None:
                pass

        monkeypatch.setattr(dialogs, "CustomPromptDialog", _Dialog)
        ctx = types.SimpleNamespace(providers="smart-notes-hub", config="the-repo")

        field_menu._open_custom_prompt(
            ctx, object(), {}, "Basic", ["Front", "Back"], "Back", "text"
        )

        assert made == ["smart-notes-hub"]
