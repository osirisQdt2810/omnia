"""Tests for the per-row Tools picker: the payload contract and the page it is rendered by.

A field's tool chain has to survive FIVE places that each know its shape, and a chain silently
drops if ANY one of them forgets it:

1. ``collectRows`` (web/03-render.js) — the row must POST its chain;
2. ``row_to_payload`` (gui/intelligence/smart_notes/document.py) — a loaded row must CARRY it to the page;
3. ``field_configs_from_payload`` (same file) — the posted chain must be PARSED, while a
   payload that carries no ``tools`` key still falls back to the stored one;
4. ``SmartNotesFieldConfig.tools`` — it must PERSIST;
5. the row Preview path (``dialogs/controllers/authoring.py``) — a preview must run the row's
   OWN chain, or a "cloze → ai" row previews the AI it never reaches in a real run.

:class:`TestFiveSyncPoints` walks the whole loop so that missing any one of them fails here.
The two JS sync points are asserted against the built page source, which is how this suite has
always covered the page (there is no JS runner); Python owns everything else.
"""

from __future__ import annotations

import json
import re

from omnia.gui.intelligence.smart_notes.document import build_smart_notes_html
from omnia.gui.intelligence.smart_notes.payload import FieldRowCodec, PagePayload
from omnia.plugins.intelligence.smart_notes.config import (
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.engine import compile_field_rule


def _row(field: str, **kw) -> dict:
    """One posted row payload, as ``collectRows`` builds it."""
    base = {
        "field": field,
        "enabled": True,
        "type": "text",
        "prompt": "",
        "prompt_locked": False,
        "provider": "",
        "model": "",
        "voice": "",
        "language": "",
        "speed": 0.0,
        "audio_split": "",
        "applies_when": "",
        "overwrite": False,
        "depends_on": [],
        "tools": [],
    }
    base.update(kw)
    return base


def _chain(*tools: dict) -> list[dict]:
    return list(tools)


_CLOZE_AI = _chain(
    {"tool": "cloze", "params": {"sentence_field": "Sentence"}},
    {"tool": "ai", "params": {}},
)


def _css_rule(html: str, selector: str) -> str:
    """The declarations of one CSS rule from the built page, or "" when it has no such rule.

    Scoped on purpose: a bare substring search over the whole document passes on a declaration
    that lives in some other rule, which is how a layout assertion becomes theatre.
    """
    found = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", html)
    return " ".join(found.group(1).split()) if found else ""


def _js(html: str, marker: str, length: int = 1400) -> str:
    """The slice of the built page starting at ``marker`` (a function/handler to inspect)."""
    start = html.index(marker)
    return html[start : start + length]


class TestFiveSyncPoints:
    """One chain, all the way around the loop and back — and into the preview path."""

    def test_a_chain_survives_page_to_config_to_page(self):
        rows = [_row("Cloze", tools=_CLOZE_AI)]

        config = FieldRowCodec.note_type_config_from_payload("Vocab", "Word", rows)
        stored = config.fields[0]
        # 3 + 4: parsed off the payload and persisted on the model…
        assert [entry.tool for entry in stored.tools] == ["cloze", "ai"]
        assert stored.tools[0].params == {"sentence_field": "Sentence"}
        assert stored.dict()["tools"][0]["tool"] == "cloze"
        # 2: …and handed back to the page unchanged.
        assert FieldRowCodec.row_to_payload(stored)["tools"] == _CLOZE_AI
        assert [FieldRowCodec.row_to_payload(row) for row in config.fields] == [
            dict(row, reads_prompt=True) for row in rows
        ]

    def test_load_payload_carries_the_saved_chain_to_the_first_paint(self):
        saved = SmartNotesFieldConfig(
            field="Cloze",
            enabled=True,
            tools=[
                FieldToolConfig(tool="cloze", params={"sentence_field": "Sentence"})
            ],
        )
        payload = PagePayload.load_payload(
            "Vocab",
            SmartNotesNoteTypeConfig(
                note_type="Vocab", base_field="Word", fields=[saved]
            ),
            ["Word", "Cloze"],
            ["gemini"],
        )
        assert payload["rows"][0]["tools"] == [
            {"tool": "cloze", "params": {"sentence_field": "Sentence"}}
        ]

    def test_the_preview_path_compiles_the_posted_chain(self):
        # 5: the Preview op builds its rule through field_configs_from_payload +
        # compile_field_rule, so the row's chain (and base field) reach the pipeline.
        posted = _row("Cloze", prompt="Cloze {{Sentence}}", tools=_CLOZE_AI)

        rule = compile_field_rule(
            FieldRowCodec.field_configs_from_payload([posted])[0], "Word"
        )

        assert [spec.name for spec in rule.tools] == ["cloze", "ai"]
        assert rule.tools[0].params == {"sentence_field": "Sentence"}
        assert rule.base_field == "Word"

    def test_a_row_the_page_posted_with_no_chain_compiles_to_no_tool(self):
        """The page renders a picker on every row, so an empty chain from it is deliberate.

        This used to compile to `ai`, which meant unticking every tool still reached a provider
        and still cost money — with only a chip in the Tools column to hint at it. The page's
        payload always carries a `tools` key, and its presence is what says "somebody could see
        this picker and left it empty".
        """
        rule = compile_field_rule(
            FieldRowCodec.field_configs_from_payload([_row("Def")])[0], "Word"
        )

        assert [spec.name for spec in rule.tools] == []

    def test_a_row_from_a_pre_tools_config_still_compiles_to_ai(self):
        """The other half, and why this is read from `__fields_set__` rather than migrated.

        A config written before tool chains existed has no `tools` key at all, and its fields
        did generate — with AI. Recording a migration marker instead would put a new key into
        the SYNCED blob, where a device on a pre-ADR-010 release validates with `extra="forbid"`
        and crashes on every note-add.
        """
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        legacy = SmartNotesFieldConfig(
            **{"field": "Def", "enabled": True, "type": "text"}
        )
        assert "tools" not in legacy.__fields_set__

        rule = compile_field_rule(legacy, "Word")

        assert [spec.name for spec in rule.tools] == ["ai"]

    def test_collect_rows_posts_the_chain(self):
        # 1: the JS sync point. collectRows must emit `tools` — without it every save would
        # look like "this page cannot render chains" and silently keep the stored value.
        collect = _js(build_smart_notes_html(dark=False), "function collectRows()")
        assert "tools: readTools(tr)" in collect

    def test_the_preview_payload_posts_the_chain(self):
        payload = _js(build_smart_notes_html(dark=False), "function previewPayload(")
        assert "tools: readTools(tr)" in payload


class TestChainPayloadParsing:
    """``field_configs_from_payload`` must be tolerant, and must not confuse absent with empty."""

    def _stored(self) -> SmartNotesFieldConfig:
        return SmartNotesFieldConfig(
            field="Cloze", enabled=True, tools=[FieldToolConfig(tool="cloze")]
        )

    def test_a_posted_empty_chain_clears_the_stored_one(self):
        stored = self._stored()
        rebuilt = FieldRowCodec.field_configs_from_payload(
            [_row("Cloze", tools=[])], [stored]
        )
        assert rebuilt[0].tools == []

    def test_a_payload_with_no_tools_key_keeps_the_stored_chain(self):
        stored = self._stored()
        posted = _row("Cloze")
        posted.pop("tools")

        rebuilt = FieldRowCodec.field_configs_from_payload([posted], [stored])

        assert [entry.tool for entry in rebuilt[0].tools] == ["cloze"]

    def test_a_stored_list_cleanup_survives_a_save(self):
        # The page does not render it, so a save must carry it forward rather than drop it.
        from omnia.plugins.intelligence.smart_notes.config import ListCleanup

        stored = SmartNotesFieldConfig(
            field="Antonyms", list_cleanup=ListCleanup(exclude_field="Synonyms")
        )

        rebuilt = FieldRowCodec.field_configs_from_payload([_row("Antonyms")], [stored])

        assert rebuilt[0].list_cleanup == stored.list_cleanup

    def test_a_stored_audio_tag_survives_a_save(self):
        # Not on the page either (ADR-102): carried forward like list_cleanup.
        stored = SmartNotesFieldConfig(field="Word (audio)", audio_tag="html5")

        rebuilt = FieldRowCodec.field_configs_from_payload(
            [_row("Word (audio)")], [stored]
        )

        assert rebuilt[0].audio_tag == "html5"

    def test_one_clip_per_item_is_saved_from_the_page_and_kept_when_not_posted(self):
        stored = SmartNotesFieldConfig(
            field="Parts audio", type="tts", audio_split="items"
        )

        older_page = _row("Parts audio", type="tts")
        del older_page["audio_split"]
        kept = FieldRowCodec.field_configs_from_payload([older_page], [stored])
        cleared = FieldRowCodec.field_configs_from_payload(
            [_row("Parts audio", type="tts", audio_split="")], [stored]
        )
        chosen = FieldRowCodec.field_configs_from_payload(
            [_row("Parts audio", type="tts", audio_split="items")], []
        )
        text_row = FieldRowCodec.field_configs_from_payload(
            [_row("Parts audio", audio_split="items")], []
        )

        assert kept[0].audio_split == "items"
        assert cleared[0].audio_split == ""
        assert chosen[0].audio_split == "items"
        assert text_row[0].audio_split == ""

    def test_a_stored_prompt_mode_survives_a_save(self):
        stored = SmartNotesFieldConfig(field="Image", type="image", prompt_mode="llm")

        rebuilt = FieldRowCodec.field_configs_from_payload([_row("Image")], [stored])

        assert rebuilt[0].prompt_mode == "llm"

    def test_an_unknown_tool_name_is_kept_verbatim(self):
        # A user tool authored on another device: this build cannot run it (the pipeline
        # degrades it to unknown_tool), but dropping the name here would delete it on sync.
        rebuilt = FieldRowCodec.field_configs_from_payload(
            [
                _row(
                    "Cloze",
                    tools=_chain({"tool": "user:extract-ext", "params": {"x": 1}}),
                )
            ]
        )
        assert rebuilt[0].tools[0].tool == "user:extract-ext"
        assert rebuilt[0].tools[0].params == {"x": 1}

    def test_malformed_entries_are_dropped_without_raising(self):
        rebuilt = FieldRowCodec.field_configs_from_payload(
            [
                _row(
                    "Cloze",
                    tools=[
                        "cloze",  # not a dict
                        {"params": {"a": 1}},  # no tool name
                        {"tool": "  "},  # blank tool name
                        {"tool": "ai", "params": "nope"},  # params not a dict
                    ],
                )
            ],
            # A row that ALREADY has a chain, so what survives sanitizing is read as the
            # deliberate choice it is. Without a stored chain, a payload reducing to a bare
            # `ai` is the implicit default and is left unset — same generation, no persisted
            # key (see TestTheThreeChainStatesSurviveTheWholeLoOP).
            [
                SmartNotesFieldConfig(
                    field="Cloze", tools=[FieldToolConfig(tool="cloze")]
                )
            ],
        )
        assert [entry.tool for entry in rebuilt[0].tools] == ["ai"]
        assert rebuilt[0].tools[0].params == {}

    def test_a_non_list_tools_value_yields_an_empty_chain(self):
        rebuilt = FieldRowCodec.field_configs_from_payload(
            [_row("Cloze", tools="cloze")]
        )
        assert rebuilt[0].tools == []


def _strip_css_comments(source: str) -> str:
    """Return ``source`` with ``/* … */`` blocks removed.

    Same reason as :func:`_strip_comments` for JS: this stylesheet explains WHY a declaration
    is absent, naming it, and an assertion that greps the prose fails on its own comment.
    """
    return re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)


def _strip_comments(source: str) -> str:
    """Return ``source`` with ``//`` line comments removed.

    These tests assert on the built page's JS as text, and this file is heavily commented —
    including comments that NAME the very class or keyword an assertion checks is absent. Two
    of them passed or failed on prose rather than code before this.
    """
    return "\n".join(
        line.split("//")[0] if "//" in line else line for line in source.splitlines()
    )


class TestToolsPickerPage:
    """The column, the modal, the baked catalog, and the behaviours only the page owns."""

    def _html(self, tools=None) -> str:
        return build_smart_notes_html(dark=False, tools=tools)

    def test_the_tools_column_sits_beside_generate(self):
        # Moved (was: between Prompt and Provider). Tools decides HOW a field is produced —
        # including whether the prompt is read at all — so it belongs next to the switch that
        # decides WHETHER it is produced, not buried among the provider settings. It took the
        # slot the removed Lock column left.
        html = self._html()

        assert ">Tools</th>" in html
        assert html.index(">Generate</th>") < html.index(">Tools</th>")
        assert html.index(">Tools</th>") < html.index(">Type</th>")

    def test_the_picker_modal_is_present(self):
        html = self._html()
        for marker in (
            "sn-tools-modal",
            "sn-tools-list",
            "sn-tools-done",
            "sn-tools-cancel",
        ):
            assert marker in html

    def test_the_catalog_is_baked_for_the_first_paint(self):
        catalog = [
            {
                "name": "cloze",
                "label": "Cloze",
                "description": "Wrap the word.",
                "kinds": ["text"],
                "deterministic": True,
                "params_schema": {"properties": {"sentence_field": {"type": "string"}}},
                "unavailable_reason": None,
            }
        ]
        html = self._html(tools=catalog)
        assert "window.__SN_TOOLS" in html
        assert json.dumps(catalog) in html

    def test_no_catalog_bakes_an_empty_list(self):
        # A dialog that could not build a provider hub still renders; the picker says so.
        assert "window.__SN_TOOLS = [];" in self._html()
        assert "No tool can generate this field type" in self._html()

    def test_the_row_seeds_and_reads_its_chain_from_one_place(self):
        html = self._html()
        assert "tr.dataset.tools = JSON.stringify(row.tools || []);" in html
        assert "function readTools(tr)" in html

    def test_changing_the_type_keeps_the_tools_that_serve_it(self):
        # Tools are kind-scoped (cloze is text-only): the chain keeps only what serves the
        # new kind, and never ends empty (an empty chain generates nothing).
        kind_change = _js(build_smart_notes_html(dark=False), "function onKindChange(")
        assert "writeTools(tr, toolsForKind(readTools(tr), kind));" in kind_change

    def test_an_unusable_tool_is_rendered_greyed_with_its_reason(self):
        html = self._html()
        assert "sn-tool-unavailable" in html
        assert "not installed on this device" in html
        # An unusable tool cannot be ADDED, but one already in the chain stays removable.
        assert "cb.disabled = !!blocked && index < 0;" in html

    def test_what_a_tool_reports_missing_is_advice_and_never_gates_it(self):
        # cloze_audio works with a WAV voice and NOTHING installed, and it cannot see which
        # voice a row will resolve to — so gating on its report would lock a zero-install user
        # out of the tool entirely. Only "not installed here" and "wrong field type" gate.
        html = self._html()
        blocked = _js(html, "function toolBlocked(", 330)
        assert "spec.unavailable_reason" not in blocked
        advice = _js(html, "function toolAdvice(", 200)
        assert "spec.unavailable_reason" in advice
        assert 'note.className = "sn-tool-note";' in html

    def test_done_refuses_a_chain_with_a_required_param_left_blank(self):
        # Generic: WHICH params matter is the tool's declaration (`required_params` in the
        # catalog), so a user-authored tool gets the same gate with no page changes. Blank is
        # exactly the state a fallback would silently resolve, and the picker cannot show which
        # field that fallback picks — so it refuses instead of accepting an unreadable row.
        html = self._html()
        missing = _js(html, "function missingRequired(", 900)
        assert "spec.required_params" in _js(html, "function requiredParams(", 400)
        # A tool this build lacks has no schema to judge; a tool that cannot serve this row's
        # kind never runs. Neither may gate Done.
        assert "!spec ||" in missing
        done = _js(html, 'toolsDone.addEventListener("click"', 600)
        assert "if (missingRequired().length) {" in done
        assert "return;" in done  # neither written nor closed
        assert "sn-tools-warn" in html
        assert "sn-tool-param-missing" in html

    def test_the_required_error_appears_only_after_a_rejected_done(self):
        # Flagging every blank the moment a tool is ticked shouts before the user has had a
        # chance to fill anything in; once Done has been refused it stays live and self-clears.
        html = self._html()
        assert "toolsShowErrors = false;" in _js(html, "function openToolsPicker(", 700)
        assert "toolsShowErrors = true;" in _js(
            html, 'toolsDone.addEventListener("click"', 600
        )
        assert "toolsShowErrors ? missingRequiredMessage(" in html

    def test_a_required_field_param_offers_no_blank_option(self):
        # "(default)" IS the rejected state, so leaving it selectable is a trap, not a choice.
        html = self._html()
        assert "? prop.enum" in html
        assert '(required ? [] : [""]).concat(fieldNames())' in html

    def test_a_long_option_cannot_widen_the_params_row(self):
        # Reported as the Word and Format controls hanging past the right edge of the row.
        # Both are <select>s, and a select's min-content width is its WIDEST OPTION — so the
        # cloze tool's Format list stretched its grid track, because a bare `1fr` track has an
        # automatic minimum of min-content. Same story one level down: a flex item defaults to
        # `min-width: auto`, which also refuses to shrink under its content.
        html = self._html()

        assert "minmax(0, 1fr)" in _css_rule(html, ".sn-tool-params")
        assert "min-width: 0" in _css_rule(html, ".sn-tool-param")
        assert "min-width: 0" in _css_rule(html, ".sn-tool-param-input")

    def test_a_param_control_truncates_instead_of_growing(self):
        # The cap alone would clip the text mid-glyph; the row's `title` carries the full text.
        rule = _css_rule(html=self._html(), selector=".sn-tool-param-input")

        assert "max-width: 55%" in rule
        assert "text-overflow: ellipsis" in rule

    def test_no_feature_tools_semantics_live_in_the_picker(self):
        # The first version hard-coded `entry.tool === "cloze_audio"` plus a narrative of that
        # tool's failure mode into shared page infrastructure — which is exactly why the check
        # only covered the ordering that tool happened to be first in. A tool's safety rules
        # belong on the tool; the page reads a declared flag.
        assert "cloze_audio" not in self._html()

    def test_the_lock_freezes_only_what_the_generator_writes(self):
        # Changed deliberately (was: asserts the tools button is frozen too). The lock means one
        # thing — the auto-smart generator must not overwrite a hand-written prompt — and that
        # generator writes exactly `type` and `prompt` (authoring/author.py). The tool chain,
        # provider, model, voice, overwrite and preview are the user's own knobs; freezing them
        # made a locked row unconfigurable for no reason anyone could point at.
        lock_state = _js(build_smart_notes_html(dark=False), "function applyLockState(")

        assert '"sn-type"' in lock_state
        for owned_by_the_user in (
            '"sn-tools-btn"',
            '"sn-provider"',
            '"sn-voice"',
            '"sn-overwrite"',
        ):
            assert owned_by_the_user not in lock_state

    def test_the_lock_has_no_column_but_lock_all_survives(self):
        # The lock affects ONLY the prompt, so a whole column claimed table width to say
        # something about one neighbouring cell — with ten columns already overflowing the
        # card. It moved into the prompt cell's corner; the toggle-all it used to carry moved
        # into the Prompt header so the capability is not silently lost with the column.
        html = self._html()

        assert ">Lock</th>" not in html
        assert 'data-toggle="lock"' in html  # still reachable
        assert "sn-prompt-cell" in _js(html, "function makePromptCell(", 900)

    def test_the_lock_tooltip_says_prompt_not_settings(self):
        # It said "freeze its settings" — true when the lock froze the whole row, and a plain
        # lie once it was narrowed to Type and Prompt.
        button = _strip_comments(_js(self._html(), "function makeLockButton(", 900))

        assert "Freeze this prompt" in button
        assert "settings" not in button

    def test_the_prompt_fades_when_the_chain_never_reads_it(self):
        # Changed deliberately (was: fades when the chain never reaches a provider). Whether a
        # chain reads its prompt is the tool's own `reads_prompt`, which the server answers per
        # row (tests/gui/intelligence/smart_notes/test_prompt_fade.py runs it). Keyed on `uses_provider`, a
        # user tool that reads only its params kept its prompt lit although nothing read it.
        state = _js(self._html(), "function applyKindState(", 2200)

        assert 'tr.dataset.readsPrompt !== "0"' in state
        assert '.sn-prompt-body").classList.toggle("sn-na", !readsPrompt)' in state

    def test_each_tool_gets_its_own_chip(self):
        # "Cloze audio → AI" as one run-on string could not show which step costs money. Each
        # tool now wears a chip carrying a per-tool class, so the chain reads as a sequence.
        html = self._html()
        # A wider window than the 1400 default: the function grew an early return for the empty
        # chain (and its tooltips their Vietnamese), and a fixed-size slice that stops short
        # reads as "the chip code is gone".
        summary = _js(html, "function updateToolsSummary(", 3200)

        assert 'sn-chip sn-chip-" +' in summary
        assert "sn-chip-arrow" in summary
        # An empty chain must NOT render an `ai` chip. It used to, because empty compiled to
        # the AI tool — which is exactly how unticking every tool still cost a provider call.
        assert "sn-chip-none" in summary
        assert '[{tool: "ai"}]' not in summary
        # The sanitiser maps `cloze_audio` -> `cloze-audio`; the CSS must target THAT, or the
        # chip renders unstyled (it did).
        assert ".sn-chip-cloze-audio" in html
        assert ".sn-chip-cloze_audio" not in html

    def test_the_table_fits_instead_of_becoming_a_scroll_container(self):
        """Reported from a screenshot: the card's right edge cut through Voice and put Preview
        and Overwrite outside the modal, unreachable.

        `overflow-x: auto` was the obvious fix and wrong twice. Per CSS Overflow 3 a
        non-visible value on ONE axis computes the other to `auto`, so the wrap became a scroll
        container in BOTH — re-parenting the sticky header to a scrollport that never scrolls
        vertically. And this element is a flex item of `.sn-shell`, which is exactly the inner
        auto-scroller the comment above it says blanks the whole page on QtWebEngine/macOS
        Metal. The columns are sized to FIT instead.
        """
        css = _strip_css_comments(self._html())
        # Scoped to the wrap's OWN rule: an unrelated `overflow-x: auto` elsewhere in the sheet
        # (the user-tool source viewer needs one) must not make this pass or fail by accident.
        wrap = css[css.index(".sn-table-wrap {") :].split("}")[0]

        assert "overflow" not in wrap
        assert "table-layout: fixed" in css
        # Widths live on <col>, not on the <th>: `.sn-th-field` was `display: flex`, which
        # overrode `display: table-cell`, so the browser wrapped that header in an anonymous
        # cell and fixed layout read the width from THAT — a width set on the th never
        # reached the column (it collapsed the Field header to 16px, with the sort button
        # sitting on top of the label).
        assert "<colgroup>" in css
        assert "th:nth-child" not in css

    def test_the_lock_gutter_outranks_the_cell_padding_shorthand(self):
        # `.sn-table td` is (0,1,1) and beats a bare `.sn-prompt-cell` (0,1,0), so the 26px
        # reserved for the badge was never reserved: the glyph sat on the summary's last ~18px
        # — precisely its ellipsis — and at FULL opacity on a locked row, where the text
        # underneath is frozen.
        css = _strip_css_comments(self._html())

        assert "td.sn-prompt-cell { position: relative; padding-right: 26px; }" in css

    def test_the_voice_col_is_hidden_with_its_cells(self):
        # The <col> must carry the same class that hides the th and td. It did not, so with no
        # sound field — the DEFAULT state — the row had 9 cells against 10 columns, every
        # column from Voice on took its neighbour's width, and the last 5.5% became a dead
        # cell-less gap. The budget still summed to 100%; it was just applied to the wrong
        # columns, which is why the sum test alone could not catch it.
        html = self._html()

        assert '<col class="sn-col-voice sn-col-voicecol">' in html
        assert ":not(.sn-has-sound) .sn-col-voice { display: none; }" in html

    def test_the_column_budget_sums_to_one_hundred_percent(self):
        # One unit, in one place. Mixing % with px let the two halves over-allocate against
        # each other — 54% + 426px at the 1040px dialog left Prompt about 37px — and the
        # shortfall is invisible until something is measured.
        css = _strip_css_comments(self._html())
        widths = [
            float(w) for w in re.findall(r"\.sn-col-\w+\s*\{ width: ([\d.]+)%", css)
        ]

        assert len(widths) == 10, widths
        assert sum(widths) == 100.0, sum(widths)

    def test_the_lock_badge_survives_the_prompt_fade(self):
        """`.sn-na` sets `pointer-events: none`, and that INHERITS.

        Fading the prompt CELL took the lock badge inside it down with it: lock a prompt, then
        set the row's chain to `cloze` alone, and the badge became unclickable while
        `applyLockState` kept Type disabled — the row could not be unlocked from this tab at
        all. The same 'a dead button is worse than a disabled one' as the preview fix.
        """
        state = _js(self._html(), "function applyKindState(", 2200)

        assert '.sn-prompt-body").classList.toggle("sn-na"' in state
        assert '.sn-prompt-cell").classList.toggle("sn-na"' not in state

    def test_preview_is_not_blocked_by_the_lock(self):
        """A dead button is worse than a disabled one.

        `previewRow` returned early on `sn-row-locked`, which was survivable only while the
        cell was ALSO blurred by `sn-lockable` — the button plainly looked frozen. Narrowing
        the lock to Type and Prompt freed the cell, and the same early return then produced a
        fully-lit button that did nothing at all on click: no request, no message, no error.

        Preview only READS the row and generates a throwaway sample, so the lock — which exists
        to stop auto-smart overwriting a hand-written prompt — must not gate it.
        """
        # Wide enough to reach past this function's (long) explanatory comment.
        preview = _strip_comments(_js(self._html(), "function previewRow(", 1400))

        assert "sn-row-locked" not in preview
        assert 'send("preview"' in preview

    def test_the_lock_does_not_freeze_the_tools_cell_by_css_either(self):
        # The mechanism that ACTUALLY froze the cell, and which a grep of `applyLockState`
        # cannot see: the lock works through the `sn-lockable` class (`pointer-events: none`
        # plus a blur in page.css) and a `sn-row-locked` guard on the click. Dropping the name
        # from `applyLockState` while the cell was still BUILT as `sn-lockable` left the
        # behaviour untouched.
        html = self._html()
        # Comments are stripped first: this file explains WHY the cell is not `sn-lockable`,
        # and an assertion that greps the prose instead of the code fails on its own comment.
        cell = _strip_comments(_js(html, "function makeToolsCell(", 800))

        assert 'cell("sn-tools-cell")' in cell
        assert "sn-lockable" not in cell
        assert "sn-row-locked" not in cell
        # …while the lock still covers what the auto-smart generator writes.
        assert ".sn-row-locked .sn-lockable" in html
        # The prompt's BODY still blurs; the lock badge sits outside it so it stays clickable
        # (a lock you cannot see to undo is a trap).
        assert 'body.className = "sn-prompt-body sn-lockable"' in html

    def test_editing_the_chain_refreshes_the_rows_applicability(self):
        # `applyKindState` ran at row build and on a Type change only — never when the CHAIN
        # changed, which is the one event that decides whether the row reaches a provider. A
        # `cloze`-only row kept its faded Provider/Model after `ai` was appended, and `.sn-na`
        # carries `pointer-events: none`, so those cells could not even be clicked.
        html = self._html()
        write = _js(html, "function writeTools(", 900)
        refresh = _js(html, "function refreshReadsPrompt(", 900)

        assert "refreshReadsPrompt(tr)" in write
        assert "applyKindState(tr," in refresh

    def test_the_fade_asks_the_catalog_not_a_hardcoded_tool_name(self):
        uses_ai = _js(self._html(), "function chainUsesAi(", 900)

        assert "uses_provider" in uses_ai
        assert "deterministic" not in uses_ai  # NOT the inverse — see the Tool contract
        assert "!spec" in uses_ai  # a tool this build lacks cannot be judged away

    def test_a_row_cannot_read_the_field_it_generates(self):
        # A self-edge in the dependency graph, and never what the user meant: `cloze` would be
        # asked to find its word in the very field it is about to overwrite. One click away now
        # that the field params are required and the dropdown holds only real field names.
        names = _js(self._html(), "function fieldNames(", 800)

        assert "toolsRow && toolsRow.dataset.field" in names
        assert "name.toLowerCase() !== own" in names

    def test_deleting_a_tool_edge_repaints_the_graph(self):
        # `from_tool` was tested on the Python side (the payload field) but not in the JS that
        # consumes it. The branch MUTATES the row — clicking a tool edge toggles hard/soft,
        # which writes a real depends_on entry, and Delete drops it — so returning without a
        # repaint left the canvas drawing the old kind while Save persisted the new one.
        remove = _strip_comments(_js(self._html(), "function removeEdge(", 1800))
        branch = remove[remove.index("sel.fromTool") :]

        assert "updateRowDep(sel.dst, sel.src, null)" in branch
        # The repaint must come BEFORE the branch's own `return;` — matching the bare word
        # would hit "returning" in the comment, which is why comments are stripped above.
        assert "recomputeGraph();" in branch
        assert branch.index("recomputeGraph();") < branch.index("return;")

    def test_done_ignores_a_tool_that_cannot_serve_the_row(self):
        # A chain synced from a device whose row had a different Type can hold, say, a tts tool
        # on a text row. The pipeline discards it as `wrong_kind`, so refusing Done over its
        # required params would gate on a tool that can never run.
        missing = _js(self._html(), "function missingRequired(", 1000)

        assert "(spec.kinds || []).indexOf(kind) < 0" in missing

    def test_params_are_merged_not_rebuilt(self):
        # A param this build cannot render (a newer release's) must survive Done: the picker
        # edits a COPY of the stored params object rather than building a fresh one.
        html = self._html()
        assert "params[key] = entry.params[key];" in html


class TestTheNotGeneratingFade:
    """A row with Generate off fades every column but Field and Generate.

    Source assertions, the same way the `.sn-na` fade above is pinned: the built page is the
    artefact that ships, and these three pieces are silent on removal — a later refactor drops
    a `dispatchEvent` and the fade quietly stops following the column and graph toggles, with
    nothing failing.
    """

    @staticmethod
    def _page() -> str:
        return build_smart_notes_html(dark=False, init={}, catalog={}, tools=[])

    def test_the_row_class_follows_the_toggle(self):
        state = _js(self._page(), "function applyEnabledState")

        assert 'classList.toggle("sn-row-off"' in state
        assert ".sn-enabled" in state

    def test_field_and_generate_are_excluded_from_the_fade(self):
        """Excluding both is what keeps the row identifiable AND re-enableable.

        Dropping either exclusion is the failure that matters: without `sn-fieldname` you
        cannot tell which field the row is, and without `sn-gen-cell` `pointer-events: none`
        makes the switch unclickable, so a row turned off could never be turned back on.
        """
        css = self._page()

        assert ".sn-row-off td:not(.sn-fieldname):not(.sn-gen-cell)" in css

    def test_the_generate_cell_is_identifiable(self):
        # `sn-center` is shared with Preview and Overwrite, so the fade needs its own hook.
        page = self._page()

        assert 'cell("sn-center sn-gen-cell")' in page

    def test_both_scripted_toggles_announce_themselves(self):
        """`.checked = x` in code fires no event, so the fade would not follow those paths.

        One is the graph node toggle, the other the whole-column header toggle; both set the
        checkbox directly.
        """
        page = self._page()

        assert page.count('dispatchEvent(new Event("change", { bubbles: true }))') >= 2


class TestTheThreeChainStatesSurviveTheWholeLoOP:
    """stored → page → posted → stored → **generated**, for all three states of a chain.

    The compiler distinguishes "never configured" (generate with AI) from "emptied" (generate
    nothing) by `__fields_set__`, and that distinction has to cross the persistence boundary or
    the whole feature is inert: `SmartNotesStore.save` writes `settings.dict()` and `load`
    re-parses it, so a pruned key comes back UNSET and an emptied chain silently becomes AI
    again — the field the user switched off goes on generating and goes on billing.

    The earlier tests here built `SmartNotesFieldConfig(**{...})` directly and never crossed
    that boundary in either direction, so they pass in exactly that state.
    """

    def _compiled(self, row) -> list[str]:
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        return [spec.name for spec in compile_field_rule(row, "Word").tools]

    def _reload(self, row):
        """What the store gives back: `dict()` out, `parse_obj` in."""
        return SmartNotesFieldConfig(**row.dict())

    def _save(self, page_rows, stored):
        return FieldRowCodec.field_configs_from_payload(page_rows, stored)[0]

    # --- never configured ---------------------------------------------------------------
    def test_an_untouched_row_is_shown_the_ai_default(self):
        """Not the bare `[]`. The Tools column would read "none" and the preview would refuse,
        for a field that generates perfectly well — the old lie inverted, not corrected.
        """
        stored = SmartNotesFieldConfig(field="Def")

        assert FieldRowCodec.row_to_payload(stored)["tools"] == [
            {"tool": "ai", "params": {}}
        ]

    def test_saving_without_touching_the_picker_writes_no_key(self):
        # The page is HANDED the default, so an untouched row posts it back. Persisting that
        # would add a `tools` key to the synced blob for everyone who merely opens the dialog.
        stored = SmartNotesFieldConfig(field="Def")

        saved = self._save([FieldRowCodec.row_to_payload(stored)], [stored])

        assert "tools" not in saved.dict()
        assert self._compiled(self._reload(saved)) == ["ai"]

    # --- emptied ------------------------------------------------------------------------
    def test_an_emptied_chain_survives_save_and_load(self):
        stored = SmartNotesFieldConfig(field="Def")
        page = dict(FieldRowCodec.row_to_payload(stored), tools=[])

        saved = self._save([page], [stored])

        assert (
            saved.dict()["tools"] == []
        ), "the key was pruned, so 'no tool' was destroyed"
        assert (
            self._compiled(self._reload(saved)) == []
        ), "the field the user switched off still generates with AI, and still bills"

    def test_reopening_does_not_quietly_re_tick_ai(self):
        stored = SmartNotesFieldConfig(field="Def")
        emptied = self._reload(
            self._save([dict(FieldRowCodec.row_to_payload(stored), tools=[])], [stored])
        )

        assert FieldRowCodec.row_to_payload(emptied)["tools"] == []

    def test_it_stays_empty_across_a_second_save(self):
        # The state has to be a FIXED POINT, not merely survive one trip.
        stored = SmartNotesFieldConfig(field="Def")
        emptied = self._reload(
            self._save([dict(FieldRowCodec.row_to_payload(stored), tools=[])], [stored])
        )

        again = self._reload(
            self._save([FieldRowCodec.row_to_payload(emptied)], [emptied])
        )

        assert self._compiled(again) == []

    # --- a real chain -------------------------------------------------------------------
    def test_a_configured_chain_survives_the_loop(self):
        stored = SmartNotesFieldConfig(field="Def")
        page = dict(FieldRowCodec.row_to_payload(stored), tools=_CLOZE_AI)

        saved = self._reload(self._save([page], [stored]))

        assert self._compiled(saved) == ["cloze", "ai"]
        assert FieldRowCodec.row_to_payload(saved)["tools"] == _CLOZE_AI

    def test_clearing_a_configured_chain_really_clears_it(self):
        stored = SmartNotesFieldConfig(field="Def")
        configured = self._reload(
            self._save(
                [dict(FieldRowCodec.row_to_payload(stored), tools=_CLOZE_AI)], [stored]
            )
        )

        cleared = self._reload(
            self._save(
                [dict(FieldRowCodec.row_to_payload(configured), tools=[])], [configured]
            )
        )

        assert self._compiled(cleared) == []
