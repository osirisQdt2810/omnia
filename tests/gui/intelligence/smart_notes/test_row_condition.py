"""A row may be meant for one kind of note: the "Only notes with …" picker under its name.

The Python half is the codec: what the page is shown, what a save keeps, and what the graph
preview is told. The page half runs the shipped picker in node on the shared fake DOM, with the
page's own translator, so the labels are checked in both languages.
"""

from __future__ import annotations

import json
import re

import omnia.gui.intelligence.smart_notes.document as html_module
from omnia.gui.intelligence.smart_notes.document import build_smart_notes_html
from omnia.gui.intelligence.smart_notes.payload import FieldRowCodec, PagePayload
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from tests.conftest import SRC_ROOT
from tests.gui.intelligence.smart_notes.test_document import _row

_TRANSLATOR = (SRC_ROOT / "omnia/gui/shell/kit/web/i18n.js").read_text(encoding="utf-8")
#: The note type's fields, as the base-field picker holds them; "Audio" is the row's own.
_FIELDS = ["Script", "Audio", "Gap", "ExamCard"]


def _function(source: str, name: str) -> str:
    """The top-level page function ``name``, cut out of its piece of the page IIFE."""
    found = re.search(rf"  function {name}\(.*?\n  \}}", source, re.S)
    assert found, f"{name} moved"
    return found.group(0)


def _picker(run_in_page, saved: str, *, lang: str = "en", then: str = "") -> list:
    """The options the shipped picker shows for the row "Audio" saved with ``saved``."""
    bridge = read_asset(html_module.__file__, "web", "01-bridge.js")
    render = read_asset(html_module.__file__, "web", "03-render.js")
    return run_in_page(
        f"window.__OMNIA_LANG = {json.dumps(lang)};",
        _TRANSLATOR,
        _function(bridge, "opt"),
        _function(render, "makeWhenSelect"),
        "const baseSel = document.createElement('select');",
        f"{json.dumps(_FIELDS)}.forEach(function (n) {{ baseSel.appendChild(opt(n, n)); }});",
        "const tr = document.createElement('tr');",
        f"tr.dataset = {{field: 'Audio', appliesWhen: {json.dumps(saved)}}};",
        "const sel = makeWhenSelect(tr);",
        then,
        "out.push(sel.children.map(function (o) {"
        " return [o.value, o.textContent, !!o.selected]; }));",
        "out.push(tr.dataset.appliesWhen);",
    )


class TestTheCodec:
    def test_a_posted_condition_is_saved_and_shown_again(self):
        config = FieldRowCodec.note_type_config_from_payload(
            "IELTS", "Script", [_row("Audio", applies_when="Gap")]
        )

        assert config.fields[0].applies_when == "Gap"
        assert config.fields[0].dict()["applies_when"] == "Gap"
        assert FieldRowCodec.row_to_payload(config.fields[0])["applies_when"] == "Gap"

    def test_a_page_that_never_drew_the_picker_keeps_the_stored_one(self):
        stored = [SmartNotesFieldConfig(field="Audio", applies_when="Gap")]
        older_page = _row("Audio")
        del older_page["applies_when"]

        rebuilt = FieldRowCodec.field_configs_from_payload([older_page], stored)

        assert rebuilt[0].applies_when == "Gap"

    def test_every_note_clears_it_and_writes_no_key(self):
        stored = [SmartNotesFieldConfig(field="Audio", applies_when="Gap")]

        rebuilt = FieldRowCodec.field_configs_from_payload([_row("Audio")], stored)

        assert rebuilt[0].applies_when == ""
        assert "applies_when" not in rebuilt[0].dict()

    def test_the_graph_names_each_rows_condition(self):
        config = SmartNotesNoteTypeConfig(
            note_type="IELTS",
            base_field="Script",
            fields=[
                SmartNotesFieldConfig(
                    field="Audio", enabled=True, prompt="{{Script}}", applies_when="Gap"
                )
            ],
        )

        payload = PagePayload.load_payload("IELTS", config, _FIELDS, [])

        nodes = {node["name"]: node for node in payload["graph"]["nodes"]}
        assert nodes["Audio"]["applies_when"] == "Gap"
        assert nodes["Script"]["applies_when"] == ""


class TestThePicker:
    def test_it_offers_every_note_and_each_other_field(self, run_in_page):
        options, _saved = _picker(run_in_page, "Gap")

        assert options == [
            ["", "Every note", False],
            ["Script", "Only notes with Script", False],
            ["Gap", "Only notes with Gap", True],
            ["ExamCard", "Only notes with ExamCard", False],
        ]

    def test_a_row_with_no_condition_shows_every_note(self, run_in_page):
        options, _saved = _picker(run_in_page, "")

        assert options[0] == ["", "Every note", True]
        assert not any(selected for _v, _l, selected in options[1:])

    def test_a_saved_field_the_note_type_lacks_is_kept_as_saved(self, run_in_page):
        options, _saved = _picker(run_in_page, "Marker")

        assert options[-1] == ["Marker", "Only notes with Marker (saved)", True]

    def test_a_choice_is_what_the_row_posts(self, run_in_page):
        _options, saved = _picker(
            run_in_page,
            "",
            then="sel.value = 'ExamCard'; fire(sel, 'change');",
        )

        assert saved == "ExamCard"
        collect = build_smart_notes_html(dark=False)
        start = collect.index("function collectRows()")
        assert 'applies_when: tr.dataset.appliesWhen || ""' in collect[start:]

    def test_it_speaks_vietnamese(self, run_in_page):
        options, _saved = _picker(run_in_page, "Gap", lang="vi")

        assert options[0][1] == "Mọi note"
        assert options[2][1] == "Chỉ note có Gap"


class TestTheGenerationOrderPreview:
    def test_it_passes_over_a_row_the_seed_is_not_meant_for(self):
        preview = read_asset(html_module.__file__, "web", "08-genpreview.js")
        start = preview.index("function next()")
        step = preview[start : preview.index("const blockers", start)]

        assert "node.applies_when && !working[node.applies_when.toLowerCase()]" in step
        assert "sn-gp-off" in step
