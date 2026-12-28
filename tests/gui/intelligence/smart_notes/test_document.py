"""Tests for the pure Smart Notes HTML builder + row↔config mapping (no Qt/aqt)."""

from __future__ import annotations

import json
import shutil

import pytest

from omnia.gui.intelligence.smart_notes.dependency_graph import DependencyGraphPayload
from omnia.gui.intelligence.smart_notes.document import build_smart_notes_html
from omnia.gui.intelligence.smart_notes.payload import FieldRowCodec, PagePayload
from omnia.plugins.intelligence.smart_notes.authoring import (
    AutoSmartField,
    apply_auto_smart,
)
from omnia.plugins.intelligence.smart_notes.config import (
    MAX_NOTES_PER_CALL,
    MAX_WORKERS,
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)


def _config(base: str = "Word", fields=None) -> SmartNotesNoteTypeConfig:
    return SmartNotesNoteTypeConfig(
        note_type="Vocab", base_field=base, fields=fields or []
    )


def _row(field: str, **kw) -> dict:
    base = {
        "field": field,
        "enabled": False,
        "type": "text",
        "prompt": "",
        "prompt_locked": False,
        "provider": "",
        "model": "",
        "voice": "",
        "language": "",
        # Posted on every row for the same reason as `tools`: 0 is the page saying "inherit the
        # central rate", and a row that omitted it would model an OLDER page instead.
        "speed": 0.0,
        # Posted on every row like `speed`: "" is one clip, the page saying so.
        "audio_split": "",
        # And "" is every note: the "Only notes with" picker under the field's name.
        "applies_when": "",
        "overwrite": False,
        "depends_on": [],
        # The page posts the row's tool chain on every row (empty = the legacy AI default), so
        # the canonical row payload carries it too — see TestToolChainPayloadRoundTrip.
        "tools": [],
    }
    base.update(kw)
    return base


class TestGraphPayload:
    def test_nodes_and_derived_edge(self):
        cfg = _config(
            base="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    enabled=True,
                    type="text",
                    prompt="Define {{Word}}",
                )
            ],
        )
        gp = DependencyGraphPayload.graph_payload(cfg)
        names = {n["name"] for n in gp["nodes"]}
        assert {"Word", "Definition"} <= names
        base = next(n for n in gp["nodes"] if n["name"] == "Word")
        assert base["is_base"] is True
        # the {{Word}} reference yields a derived, default-hard edge Word -> Definition —
        # `from_tool` False because it came from the PROMPT, which the graph can still offer to
        # rewrite (a tool-param edge can only be changed in the Tools picker).
        assert {
            "src": "Word",
            "dst": "Definition",
            "kind": "hard",
            "derived": True,
            "from_tool": False,
            "cycle": False,
            # …and it really does hold generation back: the prompt reads {{Word}}. `blocks` is
            # narrower than `kind == "hard"` — an edge onto a field the chain never opens
            # orders without blocking — so the gen-order preview reads this rather than the
            # kind, and agrees with the run.
            "blocks": True,
        } in gp["edges"]
        # every node carries a layout column/row (computed in Python)
        assert all("column" in n and "row" in n for n in gp["nodes"])
        # ...plus pixel geometry for the flow canvas and a top-level bounds.
        assert all(
            all(k in n for k in ("x", "y", "w", "h", "lane")) for n in gp["nodes"]
        )
        assert gp["bounds"]["width"] > 0 and gp["bounds"]["height"] > 0

    def test_explicit_soft_overrides_derived_hard(self):
        cfg = _config(
            base="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    enabled=True,
                    type="text",
                    prompt="Define {{Word}}",
                    depends_on=[FieldDep(field="Word", kind="soft")],
                )
            ],
        )
        edge = next(
            e
            for e in DependencyGraphPayload.graph_payload(cfg)["edges"]
            if e["dst"] == "Definition" and e["src"] == "Word"
        )
        assert edge["kind"] == "soft"

    def test_cyclic_config_renders_with_flag(self):
        # Auto-prompt can write two prompts that reference each other (POS <-> Definition). The
        # graph MUST still lay out — it's how the user sees and breaks the cycle — so graph_payload
        # does not raise, sets has_cycle, and flags exactly the looping edges with cycle=True.
        cfg = _config(
            base="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="POS",
                    enabled=True,
                    type="text",
                    prompt="Part of speech of {{Word}} as a {{Definition}}",
                ),
                SmartNotesFieldConfig(
                    field="Definition",
                    enabled=True,
                    type="text",
                    prompt="Define {{Word}} ({{POS}})",
                ),
            ],
        )
        gp = DependencyGraphPayload.graph_payload(cfg)  # no raise
        assert gp["has_cycle"] is True
        cyclic = {(e["src"], e["dst"]) for e in gp["edges"] if e["cycle"]}
        assert ("Definition", "POS") in cyclic
        assert ("POS", "Definition") in cyclic
        # the acyclic Word -> POS / Word -> Definition edges are NOT flagged
        assert all(not e["cycle"] for e in gp["edges"] if e["src"] == "Word")
        # every node is still placed (the whole graph renders)
        assert {"Word", "POS", "Definition"} <= {n["name"] for n in gp["nodes"]}
        # these derived refs default to HARD, so it IS a real (blocking) cycle — save is rejected.
        assert DependencyGraphPayload.cycle_error_for_config(cfg) != ""

    def test_soft_cycle_is_not_flagged_or_blocked(self):
        # POS and Definition SOFTLY reference each other (the classifier labelled the mutual refs
        # soft, as Auto-prompt does). A soft edge is optional metadata the generator can break, so
        # the cycle is generatable: graph_payload must NOT flag it and save must NOT be blocked.
        cfg = _config(
            base="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="POS",
                    enabled=True,
                    type="text",
                    prompt="POS of {{Word}} using {{Definition}}",
                    depends_on=[FieldDep(field="Definition", kind="soft")],
                ),
                SmartNotesFieldConfig(
                    field="Definition",
                    enabled=True,
                    type="text",
                    prompt="Define {{Word}} ({{POS}})",
                    depends_on=[FieldDep(field="POS", kind="soft")],
                ),
            ],
        )
        gp = DependencyGraphPayload.graph_payload(cfg)
        assert gp["has_cycle"] is False
        assert all(not e["cycle"] for e in gp["edges"])
        kinds = {(e["src"], e["dst"]): e["kind"] for e in gp["edges"]}
        assert kinds.get(("Definition", "POS")) == "soft"
        assert kinds.get(("POS", "Definition")) == "soft"
        # the hard Word -> POS / Word -> Definition edges keep it a valid DAG → save allowed.
        assert DependencyGraphPayload.cycle_error_for_config(cfg) == ""

    def test_acyclic_config_has_no_cycle_flag(self):
        cfg = _config(
            base="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    enabled=True,
                    type="text",
                    prompt="Define {{Word}}",
                )
            ],
        )
        gp = DependencyGraphPayload.graph_payload(cfg)
        assert gp["has_cycle"] is False
        assert all(e["cycle"] is False for e in gp["edges"])

    def test_depends_on_round_trips_through_payload(self):
        rows = [
            _row(
                "Definition",
                enabled=True,
                type="text",
                depends_on=[{"field": "Word", "kind": "soft"}],
            )
        ]
        cfg = FieldRowCodec.note_type_config_from_payload("Vocab", "Word", rows)
        field = cfg.fields[0]
        assert [(d.field, d.kind) for d in field.depends_on] == [("Word", "soft")]
        # auto defaults to False (a user/explicit edge) and round-trips through the payload.
        assert FieldRowCodec.row_to_payload(field)["depends_on"] == [
            {"field": "Word", "kind": "soft", "auto": False}
        ]

    def test_node_carries_locked_flag_from_field_config(self):
        # A locked field's node reports locked=True; every other node (incl. the base) is False.
        cfg = _config(
            base="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    enabled=True,
                    type="text",
                    prompt="Define {{Word}}",
                    prompt_locked=True,
                ),
                SmartNotesFieldConfig(
                    field="Example",
                    enabled=True,
                    type="text",
                    prompt="Use {{Word}}",
                ),
            ],
        )
        by_name = {
            n["name"]: n for n in DependencyGraphPayload.graph_payload(cfg)["nodes"]
        }
        assert by_name["Definition"]["locked"] is True
        assert by_name["Example"]["locked"] is False
        assert by_name["Word"]["locked"] is False

    def test_node_positions_override_layout_and_grow_bounds(self):
        # A pinned position replaces the node's flow x/y, is echoed in node_positions, and grows
        # the canvas bounds to include it (case-insensitive on the field name).
        cfg = _config(
            base="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    enabled=True,
                    type="text",
                    prompt="Define {{Word}}",
                )
            ],
        ).copy(update={"node_positions": {"Definition": [500.0, 300.0]}})
        gp = DependencyGraphPayload.graph_payload(cfg)
        node = next(n for n in gp["nodes"] if n["name"] == "Definition")
        assert node["x"] == 500.0 and node["y"] == 300.0
        assert gp["node_positions"] == {"Definition": [500.0, 300.0]}
        # bounds grow to include the moved node (its right/bottom edge + padding).
        assert gp["bounds"]["width"] >= 500.0 + node["w"]
        assert gp["bounds"]["height"] >= 300.0 + node["h"]

    def test_auto_flag_round_trips_so_classifier_kind_is_not_downgraded(self):
        # A classifier-written edge carries auto=True; the page must preserve it through
        # readDependsOn/collectRows so a re-save keeps it an auto edge (not downgraded to user).
        rows = [
            _row(
                "Definition",
                enabled=True,
                type="text",
                depends_on=[{"field": "Word", "kind": "hard", "auto": True}],
            )
        ]
        cfg = FieldRowCodec.note_type_config_from_payload("Vocab", "Word", rows)
        dep = cfg.fields[0].depends_on[0]
        assert (dep.field, dep.kind, dep.auto) == ("Word", "hard", True)
        assert FieldRowCodec.row_to_payload(cfg.fields[0])["depends_on"] == [
            {"field": "Word", "kind": "hard", "auto": True}
        ]


class TestCycleErrorForConfig:
    """The save-path persistence backstop (W2): reject a config whose deps form a cycle."""

    def test_acyclic_config_has_no_error(self):
        cfg = FieldRowCodec.note_type_config_from_payload(
            "Vocab",
            "Word",
            [
                _row(
                    "Definition",
                    enabled=True,
                    prompt="Define {{Word}}",
                ),
                _row(
                    "Example",
                    enabled=True,
                    prompt="Use {{Word}} in a sentence",
                ),
            ],
        )
        assert DependencyGraphPayload.cycle_error_for_config(cfg) == ""

    def test_cyclic_config_is_rejected(self):
        # A <-> B via explicit deps forms a cycle the save path must refuse to persist.
        cfg = FieldRowCodec.note_type_config_from_payload(
            "Vocab",
            "Word",
            [
                _row(
                    "A",
                    enabled=True,
                    depends_on=[{"field": "B", "kind": "hard"}],
                ),
                _row(
                    "B",
                    enabled=True,
                    depends_on=[{"field": "A", "kind": "hard"}],
                ),
            ],
        )
        msg = DependencyGraphPayload.cycle_error_for_config(cfg)
        assert msg and "cycle" in msg.lower()

    def test_self_loop_is_rejected(self):
        cfg = FieldRowCodec.note_type_config_from_payload(
            "Vocab",
            "Word",
            [_row("A", enabled=True, prompt="Use {{A}}")],
        )
        assert DependencyGraphPayload.cycle_error_for_config(cfg)


class TestRowsForNoteType:
    def test_excludes_base_field(self):
        rows = FieldRowCodec.rows_for_note_type(
            _config("Word"), ["Word", "Meaning", "IPA"], "Word"
        )
        assert [r.field for r in rows] == ["Meaning", "IPA"]

    def test_new_field_gets_defaults(self):
        rows = FieldRowCodec.rows_for_note_type(
            _config("Word"), ["Word", "Meaning"], "Word"
        )
        meaning = rows[0]
        assert meaning.field == "Meaning"
        assert meaning.enabled is False
        assert meaning.type == "text"
        assert meaning.prompt == ""

    def test_saved_row_is_preserved(self):
        saved = SmartNotesFieldConfig(
            field="Meaning", enabled=True, prompt="Define {{Word}}", prompt_locked=True
        )
        rows = FieldRowCodec.rows_for_note_type(
            _config("Word", [saved]), ["Word", "Meaning"], "Word"
        )
        assert rows[0].enabled is True
        assert rows[0].prompt == "Define {{Word}}"
        assert rows[0].prompt_locked is True

    def test_saved_row_for_missing_field_is_dropped(self):
        saved = SmartNotesFieldConfig(field="Gone", enabled=True)
        rows = FieldRowCodec.rows_for_note_type(
            _config("Word", [saved]), ["Word", "Meaning"], "Word"
        )
        assert [r.field for r in rows] == ["Meaning"]

    def test_order_follows_live_fields(self):
        saved = [
            SmartNotesFieldConfig(field="IPA"),
            SmartNotesFieldConfig(field="Meaning"),
        ]
        rows = FieldRowCodec.rows_for_note_type(
            _config("Word", saved), ["Word", "Meaning", "IPA"], "Word"
        )
        assert [r.field for r in rows] == ["Meaning", "IPA"]

    def test_no_saved_config(self):
        rows = FieldRowCodec.rows_for_note_type(None, ["Word", "Meaning"], "Word")
        assert [r.field for r in rows] == ["Meaning"]

    def test_base_change_excludes_new_base(self):
        rows = FieldRowCodec.rows_for_note_type(
            _config("Word"), ["Word", "Meaning", "IPA"], "Meaning"
        )
        assert [r.field for r in rows] == ["Word", "IPA"]


class TestResolveBaseField:
    def test_saved_base_kept_when_present(self):
        assert (
            FieldRowCodec.resolve_base_field(_config("Word"), ["Word", "Meaning"])
            == "Word"
        )

    def test_falls_back_to_first_field_when_saved_missing(self):
        assert (
            FieldRowCodec.resolve_base_field(_config("Gone"), ["Front", "Back"])
            == "Front"
        )

    def test_first_field_when_no_config(self):
        assert FieldRowCodec.resolve_base_field(None, ["Front", "Back"]) == "Front"

    def test_empty_when_no_fields(self):
        assert FieldRowCodec.resolve_base_field(None, []) == ""


class TestFieldConfigsFromPayload:
    def test_maps_every_field(self):
        configs = FieldRowCodec.field_configs_from_payload(
            [_row("Meaning", enabled=True, prompt="Define {{Word}}")]
        )
        assert len(configs) == 1
        assert configs[0].field == "Meaning"
        assert configs[0].enabled is True
        assert configs[0].prompt == "Define {{Word}}"

    def test_skips_rows_without_a_field_name(self):
        configs = FieldRowCodec.field_configs_from_payload([_row(""), _row("Meaning")])
        assert [c.field for c in configs] == ["Meaning"]

    def test_invalid_type_falls_back_to_text(self):
        configs = FieldRowCodec.field_configs_from_payload([_row("X", type="bogus")])
        assert configs[0].type == "text"

    def test_preserves_overrides_and_flags(self):
        configs = FieldRowCodec.field_configs_from_payload(
            [
                _row(
                    "Audio",
                    type="tts",
                    provider="gemini",
                    model="gemini-2.0-flash",
                    voice="alloy",
                    overwrite=True,
                    prompt_locked=True,
                )
            ]
        )
        c = configs[0]
        assert (c.type, c.provider, c.model, c.voice) == (
            "tts",
            "gemini",
            "gemini-2.0-flash",
            "alloy",
        )
        assert c.overwrite is True and c.prompt_locked is True


class TestUnrenderedRowStateSurvivesASave:
    """State the table cannot render must be carried over from the STORED row, not deleted.

    The tools chain is the live case: there is no tools column yet, so a posted row can never
    mention it — and rebuilding the row from the payload alone would erase a chain configured
    by a newer release or on another device (CONVENTIONS Part 2: keep what you could read but
    not parse).
    """

    def _stored_row(self) -> SmartNotesFieldConfig:
        return SmartNotesFieldConfig(
            field="Meaning",
            enabled=True,
            tools=[
                FieldToolConfig(tool="cloze", params={"sentence_field": "Sentence"}),
                FieldToolConfig(tool="ai"),
            ],
        )

    def test_a_stored_chain_survives_a_payload_that_never_mentions_it(self):
        stored = self._stored_row()

        rebuilt = FieldRowCodec.field_configs_from_payload(
            [FieldRowCodec.row_to_payload(stored)], [stored]
        )

        assert [t.tool for t in rebuilt[0].tools] == ["cloze", "ai"]
        assert rebuilt[0].tools[0].params == {"sentence_field": "Sentence"}

    def test_note_type_config_from_payload_threads_the_stored_rows(self):
        stored_config = _config("Word", [self._stored_row()])

        rebuilt = FieldRowCodec.note_type_config_from_payload(
            "Vocab",
            "Word",
            [FieldRowCodec.row_to_payload(row) for row in stored_config.fields],
            stored=stored_config,
        )

        assert [t.tool for t in rebuilt.fields[0].tools] == ["cloze", "ai"]

    def test_a_row_with_no_stored_counterpart_keeps_the_default_empty_chain(self):
        rebuilt = FieldRowCodec.note_type_config_from_payload(
            "Vocab", "Word", [_row("Brand New", enabled=True)], stored=_config("Word")
        )

        assert rebuilt.fields[0].tools == []

    def test_without_stored_rows_nothing_is_invented(self):
        # The graph/preview callers pass no stored config; they must still build cleanly.
        rebuilt = FieldRowCodec.note_type_config_from_payload(
            "Vocab", "Word", [_row("Meaning")]
        )

        assert rebuilt.fields[0].tools == []


class TestNoteTypeConfigFromPayload:
    def test_assembles_full_config(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "Vocab", "Word", [_row("Meaning", enabled=True)]
        )
        assert config.note_type == "Vocab"
        assert config.base_field == "Word"
        assert [f.field for f in config.fields] == ["Meaning"]

    def test_generatable_excludes_base_and_disabled(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "Vocab",
            "Word",
            [_row("Meaning", enabled=True), _row("IPA", enabled=False)],
        )
        assert [f.field for f in config.generatable_fields()] == ["Meaning"]


class TestRoundTrip:
    def test_payload_to_config_to_payload_is_stable(self):
        rows = [
            _row("Meaning", enabled=True, prompt="Define {{Word}}", overwrite=True),
            _row("Audio", type="tts", provider="gemini"),
        ]
        config = FieldRowCodec.note_type_config_from_payload("Vocab", "Word", rows)
        round_tripped = [FieldRowCodec.row_to_payload(f) for f in config.fields]
        # Every posted key comes back as posted; `reads_prompt` is derived, display only.
        assert round_tripped == [dict(row, reads_prompt=True) for row in rows]

    def test_load_payload_round_trips_saved_config(self):
        saved = SmartNotesFieldConfig(
            field="Meaning", enabled=True, prompt="Define {{Word}}"
        )
        payload = PagePayload.load_payload(
            "Vocab", _config("Word", [saved]), ["Word", "Meaning"], ["gemini"]
        )
        rebuilt = FieldRowCodec.note_type_config_from_payload(
            payload["note_type"], payload["base_field"], payload["rows"]
        )
        assert rebuilt.base_field == "Word"
        assert rebuilt.fields[0].prompt == "Define {{Word}}"


class TestLoadPayload:
    def test_includes_providers_and_base(self):
        payload = PagePayload.load_payload(
            "Vocab", _config("Word"), ["Word", "Meaning"], ["gemini", "openai"]
        )
        assert payload["providers"] == ["gemini", "openai"]
        assert payload["base_field"] == "Word"
        assert payload["all_fields"] == ["Word", "Meaning"]
        assert [r["field"] for r in payload["rows"]] == ["Meaning"]

    def test_includes_decks_and_all_decks(self):
        config = _config("Word").copy(update={"decks": [1, 2]})
        payload = PagePayload.load_payload(
            "Vocab",
            config,
            ["Word", "Meaning"],
            ["gemini"],
            all_decks=[{"id": 1, "name": "Default"}],
        )
        assert payload["decks"] == [1, 2]
        assert payload["all_decks"] == [{"id": 1, "name": "Default"}]

    def test_decks_and_all_decks_default_empty(self):
        payload = PagePayload.load_payload(
            "Vocab", None, ["Word", "Meaning"], ["gemini"]
        )
        assert payload["decks"] == []
        assert payload["all_decks"] == []


class TestNoteTypeConfigDecks:
    def test_decks_passed_through(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "Vocab", "Word", [_row("Meaning", enabled=True)], [1, 2]
        )
        assert config.decks == [1, 2]

    def test_decks_default_empty(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "Vocab", "Word", [_row("Meaning", enabled=True)]
        )
        assert config.decks == []


class TestNoteTypeConfigPositions:
    def test_positions_passed_through_as_floats(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "Vocab",
            "Word",
            [_row("Meaning", enabled=True)],
            positions={"X": [1, 2]},
        )
        assert config.node_positions == {"X": [1.0, 2.0]}

    def test_malformed_positions_dropped(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "Vocab",
            "Word",
            [_row("Meaning", enabled=True)],
            positions={
                "Ok": [3, 4],
                "TooShort": [5],
                "TooLong": [6, 7, 8],
                "NotAList": "nope",
            },
        )
        assert config.node_positions == {"Ok": [3.0, 4.0]}

    def test_positions_default_empty(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "Vocab", "Word", [_row("Meaning", enabled=True)]
        )
        assert config.node_positions == {}


class TestMergeNoteTypeInto:
    def test_replaces_same_name(self):
        existing = [
            _config("Word").copy(update={"note_type": "Vocab", "base_field": "A"}),
            _config("Word").copy(update={"note_type": "Other"}),
        ]
        updated = _config("Word").copy(update={"note_type": "Vocab", "base_field": "B"})
        merged = FieldRowCodec.merge_note_type_into(existing, updated)
        by_name = {nt.note_type: nt for nt in merged}
        assert len(merged) == 2
        assert by_name["Vocab"].base_field == "B"
        assert "Other" in by_name

    def test_appends_new_name(self):
        merged = FieldRowCodec.merge_note_type_into([], _config("Word"))
        assert [nt.note_type for nt in merged] == ["Vocab"]


class TestAutoSmartRowRoundTrip:
    def test_auto_smart_fills_only_enabled_unlocked(self):
        # Build a config from posted rows, apply suggestions, and confirm what changed.
        rows = [
            _row("Meaning", enabled=True),
            _row("IPA", enabled=True, prompt_locked=True, prompt="keep me"),
            _row("Notes", enabled=False),
        ]
        config = FieldRowCodec.note_type_config_from_payload("Vocab", "Word", rows)
        suggestions = {
            "Meaning": AutoSmartField(type="text", prompt="Define {{Word}}"),
            "IPA": AutoSmartField(type="text", prompt="overwrite?"),
            "Notes": AutoSmartField(type="text", prompt="ignored"),
        }
        updated = apply_auto_smart(config, suggestions)
        by_field = {f.field: f for f in updated.fields}
        assert by_field["Meaning"].prompt == "Define {{Word}}"  # enabled + unlocked
        assert by_field["IPA"].prompt == "keep me"  # locked -> untouched
        assert by_field["Notes"].prompt == ""  # disabled -> untouched

    def test_updated_config_serializes_back_to_rows(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "Vocab", "Word", [_row("Meaning", enabled=True)]
        )
        updated = apply_auto_smart(
            config, {"Meaning": AutoSmartField(type="tts", prompt="Say {{Word}}")}
        )
        payload = [FieldRowCodec.row_to_payload(f) for f in updated.fields]
        assert payload[0]["type"] == "tts"
        assert payload[0]["prompt"] == "Say {{Word}}"


class TestBuildSmartNotesHtml:
    def test_dark_flag_selects_body_class(self):
        assert "omnia-dark" in build_smart_notes_html(dark=True)
        assert "omnia-light" in build_smart_notes_html(dark=False)

    def test_header_and_persona_copy_present(self):
        html = build_smart_notes_html(dark=False)
        assert "Smart Notes" in html
        assert "senior language master" in html

    def test_baked_json_is_script_safe(self):
        # A prompt containing a closing </script> must not terminate the inline <script> that
        # bakes window.__SN_INIT — it is escaped to <\/script> instead (M6).
        init = {
            "note_types": ["Vocab"],
            "note_type": "Vocab",
            "base_field": "Word",
            "all_fields": ["Word", "Def"],
            "rows": [
                {"field": "Def", "prompt": "close </script><script>x</script> here"}
            ],
            "providers": [],
        }
        html = build_smart_notes_html(dark=False, init=init)
        marker = "window.__SN_INIT = "
        start = html.index(marker) + len(marker)
        end = html.index("</script>", start)  # the first REAL closing tag
        baked = html[start:end]
        assert "</script>" not in baked  # the injected close tag was neutralized...
        assert "<\\/script>" in baked  # ...escaped instead

    def test_ops_wired_in_js(self):
        html = build_smart_notes_html(dark=False)
        for op in (
            "list_note_types",
            "load",
            "set_base_field",
            "create_field",
            "auto_smart",
            "save",
        ):
            assert f'send("{op}"' in html or f'"{op}"' in html

    def test_field_types_injected_for_the_type_dropdown(self):
        html = build_smart_notes_html(dark=False)
        assert json.dumps(("text", "tts", "image")) in html

    def test_table_columns_present(self):
        html = build_smart_notes_html(dark=False)
        for col in ("Field", "Type", "Prompt", "Provider", "Model", "Overwrite"):
            assert col in html

    def test_the_concurrency_control_is_wired_end_to_end(self):
        """One assertion covers all four edited web files — the builder concatenates them.

        The half that is invisible until a second device disagrees is the SEEDING: a control
        that is read back on save but never seeded posts its own blank value and resets
        whatever another device set.
        """
        html = build_smart_notes_html(dark=False)

        assert 'id="sn-opt-concurrency"' in html  # page.html: the control
        assert (
            'getElementById("sn-opt-concurrency")' in html
        )  # 01-bridge.js: the handle
        assert "optConcurrency.value =" in html  # 05-handlers.js: seeded
        assert (
            "String(opts.max_concurrent_generations)" in html
        )  # ...from the stored value
        # Read back INSIDE the `if (optConcurrency)` guard: the key must be omitted, not
        # defaulted, when the control did not render — see collectOptions.
        assert "opts.max_concurrent_generations = clampInt(" in html
        assert "function clampInt(" in html  # bounded before it leaves the page

    def test_an_absent_control_omits_its_key_instead_of_posting_a_default(self):
        """The page must not send a number it did not read from a control.

        The controller keeps the STORED value for an absent key, which is what a device whose
        Advanced pane failed to render needs. A hard-coded fallback in the page sends the key,
        bypasses that branch, and overwrites what another device set — so no literal fallback
        may appear on either read-back line.
        """
        html = build_smart_notes_html(dark=False)

        assert "if (optConcurrency) {\n      opts.max_concurrent_generations" in html
        assert "if (optBatchNotes) {\n      opts.batch_notes_per_call" in html
        assert "max_concurrent_generations: optConcurrency" not in html
        assert "batch_notes_per_call: optBatchNotes" not in html

    def test_the_batch_size_control_is_wired_end_to_end(self):
        """Same four-file wiring for the notes-per-request control (LAYER 3)."""
        html = build_smart_notes_html(dark=False)

        assert 'id="sn-opt-batch-notes"' in html  # page.html: the control
        assert 'getElementById("sn-opt-batch-notes")' in html  # 01-bridge.js
        assert "optBatchNotes.value =" in html  # 05-handlers.js: seeded
        assert "String(opts.batch_notes_per_call)" in html  # ...from the stored value
        assert "opts.batch_notes_per_call = clampInt(" in html  # …and read back
        # The env knob caps this number and can switch grouping off entirely, so the pane must
        # name it — a control the environment can silently override is worse than no control.
        assert "OMNIA_SMART_NOTES_BATCHING" in html

    def test_the_batch_size_control_claims_requests_and_claims_nothing_about_speed(
        self,
    ):
        """The one description of LAYER 3 inside the product must match what was measured.

        Three times now this tooltip has claimed something about SPEED and been wrong. It first
        sold grouping as a cost AND speed win. It was then rewritten to say grouping is
        "measurably SLOWER" above one worker — from a fake rig that charged a chunk per OUTPUT
        ITEM, which makes K answers in one call cost exactly what K calls cost, so grouping could
        not have measured any other way. It was then rewritten again to say grouping is faster
        everywhere, from ONE live session; a second session against the same collection had K=20
        tied with solo and K=10 2.2x slower, and each arm varied run to run as much as the arms
        differed from each other. Both sessions' rows are committed in
        ``tests/benchmarks/data/``, so the next person to touch this string can check it.

        So the pane claims the half that reproduced — REQUESTS, 1300 to 769 and 820 at the shipped
        K=10 —
        and says explicitly that the time effect is unsettled. A superlative about speed, in
        either direction, may not reappear here.
        """
        html = build_smart_notes_html(dark=False)

        assert (
            "39% fewer requests (1300 \u2192 769 and 820 across the two runs)" in html
        )
        # A single mean here would be 794.5 — a fractional request, which is why the pane
        # quotes both runs instead. Truncating it to 794 is what this line replaced.
        assert "1300 \u2192 794)" not in html
        assert "Whether it also saves TIME is not settled" in html
        assert "do not count on fewer seconds either way" in html
        # Every retired claim, in both directions.
        assert "does NOT make a batch finish sooner" not in html
        assert "Fewer requests, not less waiting" not in html
        assert "roughly as fast, not dependably faster" not in html
        assert "measurably SLOWER" not in html

    def test_the_batch_size_tooltip_states_the_bleed_check_is_weak(self):
        """A weak instrument reported as a clean result is how the last round went wrong.

        The bleed column is a headword scan: it only sees one note's answer landing on another
        when the right answer would have restated its own headword. Against a constructed
        neighbour swap on the measured deck it caught 42% of the mis-attributions, and 0-12% on
        Definition, Antonyms, Meaning (vi), part of speech and IPA. Wherever the pane leans on
        that number it must say so, so "we measured no bleed" cannot be read as "there is none".
        """
        html = build_smart_notes_html(dark=False)

        assert "that check is blunt" in html
        assert "not detected rather than ruled out" in html

    def test_the_pane_fallbacks_match_the_python_defaults(self):
        """The four JS fallbacks are the Python model's defaults, or the pane rewrites a value.

        ``applyOptions`` seeds each Advanced control from the posted options and falls back to a
        literal when the key is ABSENT — which it is for every user who has never set it, because
        :meth:`SmartNotesSettings.dict` prunes unset keys. ``collectOptions`` then posts what the
        control holds. So a literal here that has drifted from the model default seeds the stale
        number, posts it, and the controller writes it: exactly the "silently resets what another
        device set" failure the comment above those lines warns about, with nothing red to catch
        it. Both defaults have now moved twice, so pin them.
        """
        html = build_smart_notes_html(dark=False)
        workers = SmartNotesSettings.__fields__["max_concurrent_generations"].default
        notes_per_call = SmartNotesSettings.__fields__["batch_notes_per_call"].default

        # The ABSENT-key fallbacks, which are the only place this build's own numbers belong.
        # A STORED value is seeded as stored — clamping it would let this build narrow a newer
        # release's setting merely by opening the pane (see applyOptions), so the seed path is
        # deliberately NOT a clampInt call any more and asserting one here would re-forbid the
        # fix.
        assert f'? "{workers}"' in html, "the workers fallback is not the model default"
        assert (
            f'? "{notes_per_call}"' in html
        ), "the notes-per-call fallback is not the model default"

        # What the user TYPES is still clamped to what this build can honour, on read-back.
        assert f"clampInt(optConcurrency.value, 1, {MAX_WORKERS}, {workers})" in html
        assert (
            f"clampInt(optBatchNotes.value, 1, {MAX_NOTES_PER_CALL}, "
            f"{notes_per_call})" in html
        )

    def test_auto_result_hook_exposed(self):
        # Auto-smart's off-thread result is pushed via this global hook.
        assert "window.__snAutoResult" in build_smart_notes_html(dark=False)

    def test_the_expected_columns_are_present(self):
        # ">Lock<" is deliberately absent: the lock affects only the prompt, so it moved into
        # the prompt cell's corner rather than holding a column of the (already overflowing)
        # table. Its toggle-all lives on the Prompt header now.
        html = build_smart_notes_html(dark=False)

        for col in (">Generate<", ">Tools</th>", ">Preview<", ">Model<"):
            assert col in html, col
        assert ">Lock</th>" not in html
        assert 'data-toggle="lock"' in html

    def test_catalog_is_baked_with_providers(self):
        html = build_smart_notes_html(dark=False)
        assert "window.__SN_CATALOG" in html
        # The curated provider names land in the baked catalog JSON.
        assert "gemini" in html and "edge_tts" in html

    def test_new_ops_wired_in_js(self):
        html = build_smart_notes_html(dark=False)
        for op in ("improve_prompt", "improve_all", "preview"):
            assert op in html

    def test_voice_column_present_and_no_language_picker(self):
        html = build_smart_notes_html(dark=False)
        # The Voice column stays; the Language picker was removed (a voice fixes the language,
        # else the engine auto-detects). The conditional-column mechanism still gates Voice.
        assert ">Voice<" in html and "sn-col-voice" in html
        assert "sn-has-sound" in html  # the conditional-column mechanism
        assert ">Language<" not in html and "sn-col-language" not in html

    def test_prompt_editor_and_improve_hooks_present(self):
        html = build_smart_notes_html(dark=False)
        assert "sn-modal" in html  # the popup prompt editor
        assert "window.__snImproveResult" in html
        assert "window.__snImproveAllResult" in html
        assert "window.__snPreviewResult" in html

    def test_decks_picker_present(self):
        html = build_smart_notes_html(dark=False)
        assert "sn-decks-modal" in html  # the searchable deck-scope popup
        assert "sn-decks-search" in html
        assert "selectedDeckIds" in html  # the JS helper read into the payloads
        assert (
            "buildDeckTree" in html and "sn-deck-tog" in html
        )  # collapsible hierarchy

    def test_toggle_all_headers_and_options_present(self):
        html = build_smart_notes_html(dark=False)
        assert 'data-toggle="generate"' in html and "sn-th-toggle" in html
        assert "sn-options-modal" in html and "⚙ Options" in html
        assert "toggleAllColumn" in html  # the header click handler

    def test_field_sort_present(self):
        html = build_smart_notes_html(dark=False)
        assert "sn-sort-field" in html and "sortByField" in html

    def test_tabbed_options_link_to_ai_settings(self):
        # Providers, keys, usage and local models moved to Omnia's Settings window
        # (tests/gui/intelligence/settings); the Options strip keeps a link where "Usage & Keys" was.
        html = build_smart_notes_html(dark=False)
        assert "sn-tabs" in html and 'id="sn-open-ai-settings"' in html
        assert "Settings ↗" in html
        assert 'data-tab="account"' not in html and "Usage &amp; Keys" not in html

    def test_the_link_opens_the_window_on_keys(self):
        html = build_smart_notes_html(dark=False)
        assert 'send("open_ai_settings", {tab: "keys"}' in html

    def test_advanced_links_to_the_local_models(self):
        html = build_smart_notes_html(dark=False)
        assert "Local models" in html and 'id="sn-open-ai-runtimes"' in html
        assert 'send("open_ai_settings", {tab: "runtimes"}' in html
        # The panel itself is the Settings window's now.
        assert "sn-native-list" not in html and "set_native_runtime" not in html

    def test_advanced_links_to_the_clippers_page(self):
        """The clippers were the Integrations tab; they are a page of their own now."""
        html = build_smart_notes_html(dark=False)
        advanced = html[html.index('data-pane="advanced"') :]
        assert 'id="sn-open-clippers"' in advanced
        assert 'send("open_clippers", {}' in html

    def test_there_is_no_integrations_tab(self):
        html = build_smart_notes_html(dark=False)
        assert 'data-tab="integrations"' not in html
        assert 'data-pane="integrations"' not in html
        assert "sn-integrations-list" not in html

    def test_the_link_is_not_wired_as_a_pane(self):
        """It wears .sn-tab to sit in the strip; switching to its missing pane would hide all."""
        html = build_smart_notes_html(dark=False)
        assert 'querySelectorAll(".sn-tab[data-tab]")' in html
        link = html[html.index('id="sn-open-ai-settings"') - 80 :]
        link = link[: link.index("</button>")]
        assert "data-tab" not in link

    def test_a_catalog_rebuilt_after_the_window_closes_reaches_the_rows(self):
        html = build_smart_notes_html(dark=False)
        hook = html[html.index("window.__snCatalogRefreshed = function") :]
        hook = hook[: hook.index("\n  };")]
        assert "CATALOG[key] = fresh[key]" in hook
        assert "rebuildProvider(" in hook

    def test_per_field_voice_takes_auto_detect_from_the_catalog(self):
        # The per-row Voice picker's Auto-detect (its words and stored value) is the catalog's;
        # test_voice_picker_random.py runs the picker.
        html = build_smart_notes_html(dark=False)
        assert "const auto = CATALOG.auto_voice;" in html

    def test_classify_deps_op_and_push_hook_wired(self):
        # Feature 1 (prompt → graph): modalSave posts classify_deps; the result recolours via
        # window.__snDepsResult, applied per field through applyFieldDeps.
        html = build_smart_notes_html(dark=False)
        assert 'send(\n      "classify_deps"' in html or '"classify_deps"' in html
        assert "window.__snDepsResult" in html
        assert "function applyFieldDeps" in html

    def test_auto_and_improve_apply_optional_deps_map(self):
        # The auto/improve folds carry an optional res.deps map the page applies per field, and
        # append the "Updated dependency colours" sentence to the completion message.
        html = build_smart_notes_html(dark=False)
        assert "applyDepsMap" in html
        assert "res.deps" in html
        assert "Updated dependency colours for" in html

    def test_graph_to_prompt_ops_and_hooks_wired(self):
        # Feature 2 (graph → prompt): Save reconciles changed edges via rewrite_edges; the popover's
        # live guard rail posts validate_prompt; its ✨ Improve posts improve_prompt_pinned. The
        # off-thread results push via window.__snRewriteResult / window.__snImproveResult.
        html = build_smart_notes_html(dark=False)
        for op in ("validate_prompt", "rewrite_edges", "improve_prompt_pinned"):
            assert op in html
        assert "window.__snRewriteResult" in html
        # The popover's pinned improve uses a DEDICATED hook (not the editor's shared one) so a
        # stale result can never write an unverified prompt onto a row (W1).
        assert "window.__snDiffImproveResult" in html
        assert "openDiffPopover" in html

    def test_save_folds_in_edge_sync(self):
        # The former "↻ Sync prompts" button is gone; Save (beginSaveWithSync) reconciles any
        # changed edges — including pending derived deletions (removedEdges) — before performSave
        # persists the config.
        html = build_smart_notes_html(dark=False)
        assert (
            "sn-graph-reload" not in html
        )  # the separate Sync-prompts control is removed
        assert "removedEdges" in html
        assert "function beginSaveWithSync" in html
        assert "function performSave" in html
        assert "beginSaveWithSync" in html  # wired as the Save click handler

    def test_diff_popover_markup_present(self):
        # The compact floating "Was → Now" diff card (NOT the full-screen modal).
        html = build_smart_notes_html(dark=False)
        assert "sn-diff-pop" in html and "sn-diff-card" in html
        assert "sn-diff-old" in html and "sn-diff-new" in html
        assert "sn-diff-apply" in html and "sn-diff-improve" in html

    def test_node_prompt_tooltip_present(self):
        # Feature 1: a styled hover tooltip (its element + CSS + the show helper) replaces <title>.
        html = build_smart_notes_html(dark=False)
        assert 'id="sn-node-tip"' in html and "sn-tip-name" in html
        assert "showNodeTip" in html and ".sn-node-tip" in html

    def test_node_positions_persisted_in_payloads(self):
        # Feature 2: positions ride on graph_recompute + save; collectPositions is the hoisted
        # source, seeded from the graph's node_positions.
        html = build_smart_notes_html(dark=False)
        assert "function collectPositions" in html
        assert "savedPositions" in html
        assert "positions: collectPositions()" in html
        assert "node_positions" in html

    def test_border_connect_and_routing_present(self):
        # Feature 3: dynamic border anchoring + the text-zone interaction (drag the label to move,
        # drag elsewhere to connect); no fixed connector port.
        html = build_smart_notes_html(dark=False)
        # The geometry is the kit's (gui/shell/kit/web/flow-graph.js), shared with Study Path.
        assert "omniaFlow.borderPoint(nodeBox(node)" in html
        assert "omniaFlow.edgePath(nodeBox(s), nodeBox(d))" in html
        assert (
            "function isOverText" in html
        )  # the label = move zone, elsewhere = connect + tip
        assert "sn-handle" not in html  # the fixed connector dot is gone
        assert "border" in html  # the updated hint text

    def test_lock_integration_present(self):
        # Feature 4: persistent lock toggle, edge-edit guard, and the lock helpers.
        html = build_smart_notes_html(dark=False)
        assert "sn-node-locked" in html and "sn-lock-btn" in html
        assert "function toggleFieldLock" in html and "function isFieldLocked" in html
        assert "is locked — unlock it to change its dependencies." in html

    def test_prompt_editor_guard_rail_present(self):
        # Direct prompt-editor guard rail: warns + blocks Save on a {{ref}} to a non-existent
        # field or a broken placeholder.
        html = build_smart_notes_html(dark=False)
        assert "sn-modal-warn" in html
        assert (
            "function promptRefIssues" in html and "function refreshModalWarn" in html
        )
        assert "Not a field on this note type" in html


class TestANewerReleasesValueSurvivesThisPane:
    """ADR-010, at the pane: opening a dialog must not narrow what a newer Omnia stored.

    ``applyOptions`` used to seed each Advanced control with
    ``clampInt(stored, 1, THIS_BUILD_MAX, default)``. A collection synced from a release whose
    ceiling is higher would arrive with, say, ``max_concurrent_generations = 64``; this build
    would display 16, that differs from what is stored, and the next Save writes 16 back. The
    user loses a setting they made on another device by doing nothing but opening a dialog.
    """

    def test_a_stored_value_above_this_builds_ceiling_is_seeded_as_stored(self):
        html = build_smart_notes_html(dark=False)

        # The seed path takes the stored number itself; only the ABSENT-key branch is a literal.
        assert "String(opts.max_concurrent_generations)" in html
        assert f"clampInt(opts.max_concurrent_generations, 1, {MAX_WORKERS}" not in html
        assert "String(opts.batch_notes_per_call)" in html
        assert (
            f"clampInt(opts.batch_notes_per_call, 1, {MAX_NOTES_PER_CALL}" not in html
        )

    def test_what_the_user_types_is_still_clamped(self):
        """The other half: this build must not honour a number it cannot run.

        Clamping on READ-BACK is right — that is a value this build's user just chose. Clamping
        on SEED is what destroys someone else's.
        """
        html = build_smart_notes_html(dark=False)

        assert f"clampInt(optConcurrency.value, 1, {MAX_WORKERS}" in html
        assert f"clampInt(optBatchNotes.value, 1, {MAX_NOTES_PER_CALL}" in html


class TestHowFastAFieldsVoiceSpeaks:
    """The Speed picker, and the rule that keeps an older page from clearing it.

    A payload with no ``speed`` key never rendered the picker. Treating that as "the user chose
    inherit" would let an older release — or a device on an older build — silently undo a pace
    set elsewhere, the same trap ``tools`` already has a rule for.
    """

    def _rows(self, **kw):
        row = {
            "field": "Audio",
            "enabled": True,
            "type": "tts",
            "prompt": "{{Word}}",
            "voice": "v",
        }
        row.update(kw)
        return [row]

    def _stored(self, speed):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        return [SmartNotesFieldConfig(field="Audio", type="tts", speed=speed)]

    def test_a_posted_pace_is_kept(self):
        configs = FieldRowCodec.field_configs_from_payload(self._rows(speed=0.8))

        assert configs[0].speed == 0.8

    def test_a_posted_zero_really_means_inherit(self):
        # The page DID render the picker, so zero is the user choosing inherit — persist it.
        configs = FieldRowCodec.field_configs_from_payload(
            self._rows(speed=0), self._stored(1.25)
        )

        assert configs[0].speed == 0.0

    def test_a_payload_without_the_key_keeps_the_stored_pace(self):
        configs = FieldRowCodec.field_configs_from_payload(
            self._rows(), self._stored(1.25)
        )

        assert (
            configs[0].speed == 1.25
        ), "an older page that cannot render the picker cleared a pace set on a newer one"

    def test_a_malformed_pace_keeps_the_stored_one(self):
        # A payload that will not parse is not a user asking for the default.
        configs = FieldRowCodec.field_configs_from_payload(
            self._rows(speed="quickly"), self._stored(1.25)
        )

        assert configs[0].speed == 1.25

    def test_a_negative_pace_cannot_be_stored(self):
        configs = FieldRowCodec.field_configs_from_payload(self._rows(speed=-2))

        assert configs[0].speed == 0.0


class TestAPaceSurvivesTheRoundTrip:
    """Stored → page → posted → stored. The half that was missing loses data on the NEXT save.

    ``row_to_payload`` is the only way a stored row reaches the page. Omit ``speed`` there and
    the picker shows "inherit" for a field that has a pace — which is not merely cosmetic,
    because ``collectRows`` posts what the picker SHOWS. Saving any unrelated field on the same
    note type then writes that zero back, `dict()` prunes it, and nothing records that the
    choice ever existed. The feature would appear to work on the save that set it and undo
    itself on the next one.

    The picker tests below assert on the JS source, and they pass in exactly that state. This
    is the assertion that does not.
    """

    def _stored(self, speed):
        return SmartNotesFieldConfig(
            field="Audio", type="tts", voice="v", speed=speed, enabled=True
        )

    def test_a_saved_pace_reaches_the_page(self):
        assert FieldRowCodec.row_to_payload(self._stored(1.25))["speed"] == 1.25

    def test_it_survives_a_resave_that_touched_nothing(self):
        stored = self._stored(1.25)

        again = FieldRowCodec.field_configs_from_payload(
            [FieldRowCodec.row_to_payload(stored)], [stored]
        )

        assert (
            again[0].speed == 1.25
        ), "reopening the dialog and saving erased a pace the user had set"

    def test_inherit_still_round_trips_as_inherit(self):
        stored = self._stored(0.0)

        payload = FieldRowCodec.row_to_payload(stored)
        again = FieldRowCodec.field_configs_from_payload([payload], [stored])

        assert payload["speed"] == 0.0
        assert again[0].speed == 0.0

    def test_changing_the_pace_on_the_page_wins(self):
        # The stored value must not outrank what the user just chose.
        stored = self._stored(1.25)
        payload = FieldRowCodec.row_to_payload(stored)
        payload["speed"] = 0.8

        assert (
            FieldRowCodec.field_configs_from_payload([payload], [stored])[0].speed
            == 0.8
        )


@pytest.mark.skipif(
    shutil.which("node") is None,
    reason="needs a JS engine; CI runners all ship node, a contributor's box may not",
)
class TestEveryOfferedPaceComesBackSelected:
    """The picker's values are matched with `===` against a number that has been through JSON.

    `row_to_payload` emits `1.0`, `json.dumps` writes `1.0`, JS parses that to the number `1`,
    and `String(1)` is `"1"` — which never equals the option's `"1.0"`. No option was marked
    selected, so the browser displayed the first one: "Speed: inherit". `1.0x` is exactly the
    choice where the difference from inherit is load-bearing, because the whole point of the
    central rate is that it is not 1.0.

    Run in a real JS engine rather than asserted against the source. The bug was a string/number
    identity that reads correctly and is invisible to any substring check — the tests already in
    this file assert `"speed: sound ?" in js` and pass throughout it.
    """

    @staticmethod
    def _render_js() -> str:
        import omnia.gui.intelligence.smart_notes.document as html_module
        from omnia.gui.shell.kit.assets import read_asset

        return read_asset(html_module.__file__, "web", "03-render.js")

    def _round_trip(self, stored_speeds: list[float]) -> list[dict]:
        """Ask node what the picker would SELECT for each stored pace.

        Evaluates the page's own `SPEED_CHOICES` and `speedChoiceValue`, lifted out of the IIFE,
        against the payload `row_to_payload` really produces.
        """
        import json
        import re
        import subprocess

        source = self._render_js()
        choices = re.search(r"const SPEED_CHOICES = \[.*?\];", source, re.S)
        fn = re.search(r"  function speedChoiceValue\(raw\) \{.*?\n  \}", source, re.S)
        # The ASSIGNMENT `renderRow` really makes, not a re-spelling of it. Evaluating the helper
        # directly would pass even if `renderRow` stopped calling it — which is exactly the
        # regression this guards, so the line itself is what runs.
        assignment = re.search(r"tr\.dataset\.speed = (.+?);", source)
        assert (
            choices and fn and assignment
        ), "the picker's choices or its assignment moved"

        payload = json.dumps(
            [
                FieldRowCodec.row_to_payload(
                    SmartNotesFieldConfig(field="Audio", type="tts", speed=speed)
                )
                for speed in stored_speeds
            ]
        )
        # The labels are `t(en, vi)` pairs: the page's own translator answers them, in English.
        from omnia.gui.shell.kit import assets

        translator = assets.read_asset(assets.__file__, "web", "i18n.js")
        script = f"""
var window = {{__OMNIA_LANG: "en"}};
{translator}
{choices.group(0)}
{fn.group(0)}
const rows = {payload};
const out = rows.map(function (row) {{
  const tr = {{dataset: {{}}}};
  tr.dataset.speed = {assignment.group(1)};
  const dataset = tr.dataset.speed;
  const hit = SPEED_CHOICES.filter(function (c) {{ return c.value === dataset; }})[0];
  return {{stored: row.speed, dataset: dataset, label: hit ? hit.label : null}};
}});
console.log(JSON.stringify(out));
"""
        result = subprocess.run(
            ["node", "-e", script],
            capture_output=True,
            text=True,
            # node writes UTF-8; `text=True` alone decodes with the LOCALE codec, which is
            # cp1252 on a Windows runner. The labels carry a multiplication sign, so the decode
            # mangles them there and nowhere else.
            encoding="utf-8",
            timeout=60,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    def _offered(self) -> list[float]:
        import re

        block = re.search(r"const SPEED_CHOICES = \[(.*?)\];", self._render_js(), re.S)
        assert block
        return [float(v) for v in re.findall(r'value: "([0-9.]+)"', block.group(1))]

    def test_every_offered_pace_selects_its_own_option(self):
        offered = self._offered()
        assert 1.0 in offered, "the list stopped offering the normal pace"

        for row in self._round_trip(offered):
            assert row["label"] is not None, (
                f"a field saved at {row['stored']}x came back with no option selected — "
                f'the picker shows "Speed: inherit" and the next save erases the choice'
            )

    def test_the_normal_pace_is_not_shown_as_inherit(self):
        """The two mean different things: inherit follows `[tts] speed`, 1.0x pins full speed.

        With a central rate of 0.8, a field pinned to 1.0x that displays "inherit" is telling
        the user it will be slowed when it will not — and posting that back sets it to 0.
        """
        (row,) = self._round_trip([1.0])

        # On the dataset value and an ASCII substring, not on the label verbatim: the label
        # carries a multiplication sign, and an encoding difference between this file and the
        # subprocess would fail the test for a reason that has nothing to do with the picker.
        assert row["dataset"] == "1.0", row
        assert row["label"] is not None and "normal" in row["label"], row

    def test_inherit_stays_inherit(self):
        (row,) = self._round_trip([0.0])

        assert row["dataset"] == ""
        assert row["label"] == "Speed: inherit"


class TestThePacePickerIsOnlyOnSoundRows:
    """Text and image have no pace, so the control should not be drawn on their rows.

    `.sn-na` is not enough. It blurs the cell and blocks clicks, which is the right treatment
    for Voice — a row can be switched to sound and the saved voice still means something — but
    the control is still DRAWN, so every text row carried a visible Speed dropdown it can never
    use and paid its height in the table. A pace on a text row means nothing at all.
    """

    def _render_source(self) -> str:
        import omnia.gui.intelligence.smart_notes.document as html_module
        from omnia.gui.shell.kit.assets import read_asset

        return read_asset(html_module.__file__, "web", "03-render.js")

    def test_the_append_is_guarded_by_the_rows_kind(self):
        """Read off the source rather than the DOM: the guard sits inside `rebuildVoice`,
        which needs the whole page IIFE to run. What matters is that the append is conditional
        on the row's type at all — an unguarded `appendChild` is the regression."""
        source = self._render_source()
        start = source.index("function rebuildVoice")
        body = source[start : source.index("function makeSpeedSelect")]

        assert (
            "makeSpeedSelect(tr)" in body
        ), "the picker stopped being built with the cell"
        append = body[body.index("makeSpeedSelect(tr)") - 400 :]
        assert (
            "isTts(" in append
        ), "the pace picker is appended unconditionally — text and image rows draw one too"

    def test_the_kind_change_path_rebuilds_the_cell(self):
        """Switching text → sound has to make the picker appear, and sound → text remove it.

        Both go through `rebuildProvider`, which ends by calling `rebuildVoice`; if that chain
        is broken the guard above is correct and the UI still stale.
        """
        source = self._render_source()
        start = source.index("function onKindChange")
        body = source[start : source.index("\n  }", start)]

        assert "rebuildProvider(tr, kind" in body, body

        provider = source[source.index("function rebuildProvider") :]
        provider = provider[: provider.index("\n  }")]
        assert "rebuildVoice(tr, current)" in provider, provider


class TestTheSpeedPickerIsOnThePage:
    """The control itself: it exists, it offers inherit, and it posts what it offers."""

    def _js(self) -> str:
        import omnia.gui.intelligence.smart_notes.document as html_module
        from omnia.gui.shell.kit.assets import read_asset

        return read_asset(html_module.__file__, "web", "03-render.js")

    def test_the_row_carries_a_pace(self):
        assert "tr.dataset.speed" in self._js()

    def test_inherit_is_offered_and_is_the_blank_one(self):
        js = self._js()

        assert 'value: "", label: t("Speed: inherit", ' in js

    def test_the_pace_is_collected_into_the_payload(self):
        # Without this the picker would look like it worked and change nothing on save.
        assert "speed: sound ?" in self._js()

    def test_it_is_rebuilt_with_the_voice_cell(self):
        """``fillCellSelect`` clears the cell, so anything appended outside ``rebuildVoice``
        disappears the next time the provider changes — silently, and only for the user who
        changes a provider."""
        js = self._js()
        rebuild = js[js.index("function rebuildVoice") :]
        rebuild = rebuild[: rebuild.index("function makeSpeedSelect")]

        assert "makeSpeedSelect(tr)" in rebuild


class TestAnEdgeKnowsWhetherItActuallyBlocks:
    """`kind == "hard"` and "would hold generation back" stopped being the same question.

    An explicit edge onto a field the chain never reads ORDERS without blocking. The gen-order
    animation filtered on the kind, so it marked a node blocked that generates perfectly well —
    the same wrong message the run itself stopped giving, moved to another screen.

    The payload now carries the run's own answer, so the two cannot drift.
    """

    def _edges(self, depends_on=(), prompt="Define {{Word}}"):
        from omnia.gui.intelligence.smart_notes.dependency_graph import (
            DependencyGraphPayload,
        )
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesFieldConfig,
            SmartNotesNoteTypeConfig,
        )

        config = SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="Definition",
                    enabled=True,
                    type="text",
                    prompt=prompt,
                    depends_on=list(depends_on),
                ),
                SmartNotesFieldConfig(field="Notes", enabled=False, type="text"),
            ],
        )
        return {
            (e["src"], e["dst"]): e
            for e in DependencyGraphPayload.graph_payload(config)["edges"]
        }

    def test_an_edge_the_chain_reads_blocks(self):
        edges = self._edges()

        assert edges[("Word", "Definition")]["blocks"] is True

    def test_a_hard_edge_nothing_reads_does_not(self):
        from omnia.plugins.intelligence.smart_notes.config import FieldDep

        edges = self._edges(depends_on=[FieldDep(field="Notes", kind="hard")])

        edge = edges[("Notes", "Definition")]
        assert edge["kind"] == "hard", "it is still a hard edge — it still ORDERS"
        assert (
            edge["blocks"] is False
        ), "the gen-order preview would mark this node blocked, and the run would generate it"

    def test_a_soft_edge_never_blocks(self):
        from omnia.plugins.intelligence.smart_notes.config import FieldDep

        edges = self._edges(depends_on=[FieldDep(field="Notes", kind="soft")])

        assert edges[("Notes", "Definition")]["blocks"] is False

    def test_a_softened_read_source_stops_blocking(self):
        """The kind override still works: a source the chain DOES read, marked soft, orders
        without blocking."""
        from omnia.plugins.intelligence.smart_notes.config import FieldDep

        edges = self._edges(depends_on=[FieldDep(field="Word", kind="soft")])

        assert edges[("Word", "Definition")]["blocks"] is False


class TestTheConfiguredModelReachesTheCatalog:
    """The glue, against the REAL context — which is the half that was missing.

    `catalog_payload` merging a configured model was tested and correct. What was not tested
    was whether anything ever handed it one: the reader called a method
    `SmartNotesContext` does not have, a bare `except Exception` absorbed the AttributeError,
    and the picker went on offering nothing. Logic perfect, feature inert, no test able to
    tell — so this one goes through the real object.
    """

    def _context(self, config_dir, **endpoint):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage import ConfigLoader

        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.add_custom_provider("llm", "gpu")
        for key, value in endpoint.items():
            repo.set_provider_fields("llm", "custom:gpu", [(key, "text", value)])

        class _Ctx:
            pass

        ctx = _Ctx()
        ctx.repo = repo
        return ctx

    def _models(self, ctx):
        # No Qt stubs needed: the reader moved out of the dialog shell into a pure module, so
        # the Account panel can rebuild what the shell baked without the two derivations
        # drifting apart.
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        inputs = CatalogInputs.read(ctx)
        return inputs.text_models, inputs.image_models

    def test_a_configured_text_model_is_read(self, config_dir):
        ctx = self._context(config_dir, text_model="omnia-local")

        text, _image = self._models(ctx)

        assert (
            text["custom:gpu"] == "omnia-local"
        ), "the dialog read nothing, so the picker can offer nothing"

    def test_a_configured_image_model_is_read(self, config_dir):
        ctx = self._context(config_dir, image_model="my-sdxl")

        _text, image = self._models(ctx)

        assert image["custom:gpu"] == "my-sdxl"

    def test_it_reaches_the_catalog_the_page_receives(self, config_dir):
        ctx = self._context(config_dir, text_model="omnia-local")

        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        payload = CatalogInputs.read(ctx).catalog()

        assert "omnia-local" in payload["text_models"]["custom:gpu"]

    def test_a_broken_context_degrades_without_taking_the_dialog_down(self):
        class _Broken:
            @property
            def repo(self):
                raise RuntimeError("providers.toml is unreadable")

        assert self._models(_Broken()) == ({}, {})


class TestRandomVoicesReachTheCatalog:
    """The page's "Random voice (<Language>)" options come from the catalog the dialog bakes.

    Smart Notes adds them on top of the provider catalog (``smart_notes_catalog``): the AI
    settings window bakes the same provider catalog and must not depend on the feature.
    """

    def test_edge_offers_random_vietnamese(self):
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs
        from omnia.gui.intelligence.smart_notes.payload import PagePayload

        payload = PagePayload.smart_notes_catalog(CatalogInputs([], {}, {}).catalog())

        values = [e["value"] for e in payload["random_voices"]["edge_tts"]]
        assert "random:vi" in values

    def test_a_refreshed_voice_is_never_a_random_candidate(self):
        # Generation picks among the curated seed only, so the picker must list just those.
        from omnia.core.intelligence.providers.tts import TTSVoice
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs
        from omnia.gui.intelligence.smart_notes.payload import PagePayload

        fetched = {
            "edge_tts": [
                TTSVoice(
                    "edge_tts", "vi-VN-NewNeural", "vi-VN", "New", "Male", "", "vi"
                )
            ]
        }
        payload = PagePayload.smart_notes_catalog(
            CatalogInputs([], {}, {}).catalog(fetched)
        )

        vi = next(
            e for e in payload["random_voices"]["edge_tts"] if e["value"] == "random:vi"
        )
        assert vi["voices"] == ["HoaiMy · Female", "NamMinh · Male"]

    def test_an_endpoints_fetched_voices_are_its_random_candidates(self):
        from omnia.core.intelligence.providers.tts import TTSVoice
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs
        from omnia.gui.intelligence.smart_notes.payload import PagePayload

        name = "custom:home-server"
        fetched = {
            name: [TTSVoice(name, i, "vi-VN", i, "", "m", "vi") for i in ("nam", "an")]
        }
        payload = PagePayload.smart_notes_catalog(
            CatalogInputs([name], {}, {}).catalog(fetched), fetched
        )

        assert [e["value"] for e in payload["random_voices"][name]] == [
            "random:vi:an|nam"
        ]

    def test_the_provider_catalog_carries_no_feature_options(self):
        # The Settings window bakes this one; a random choice means nothing there.
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        assert "random_voices" not in CatalogInputs([], {}, {}).catalog()

    def test_the_endpoint_half_still_carries_only_its_keys(self):
        # The half sent back after an endpoint edit must carry only what it owns, or the page
        # would overwrite keys that half never owned (the voices).
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        half = CatalogInputs([], {}, {}).endpoint_catalog()

        assert set(half) == {
            "llm_providers",
            # The Sound list carries the endpoints too (§5.4); their voices stay the page's.
            "tts_providers",
            "image_providers",
            "text_models",
            "image_models",
            "stt",
            "stt_sources",
            "stt_endpoint_models",
            "provider_labels",
        }
        assert set(half["provider_labels"]) == {"llm", "tts", "stt"}
        assert "voices" not in half
