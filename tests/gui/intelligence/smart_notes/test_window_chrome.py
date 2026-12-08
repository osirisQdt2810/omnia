"""The Smart Notes window around its table: the models hero, the scope sentence, the Save bar.

``web/12-window.js`` is run on the shared fake DOM (``tests/fake_dom.js``) inside an IIFE, as the
page runs it, with the names it borrows from the page's other pieces (the three scope controls,
the baked catalog, ``send``, the collectors and the Save path) stood in for.
"""

from __future__ import annotations

import json
import re

import omnia.gui.intelligence.smart_notes.document as html_module
from omnia.core.language import i18n
from omnia.gui.shell.kit.assets import (
    feature_models,
    model_source,
    read_asset,
    with_i18n,
)
from tests.gui.model_menu_page import MENU_STEPS

_STAGE = """
const _create = document.createElement;
document.createElement = function (tag) { return _create(tag); };
document.createTextNode = function (text) {
  const node = _create("#text");
  node.textContent = text;
  return node;
};
window.setInterval = function () { return 0; };
make(document.body, "section", {id: "sn-models"}).hidden = true;
const scope = make(document.body, "div", {id: "sn-scope"});
const dirty = make(document.body, "span", {id: "sn-dirty"});
dirty.hidden = true;
"""


def _chunk(catalog: dict, checks: str, answer: dict | None = None) -> str:
    stand_ins = (
        "const noteTypeSel = make(scope, 'select', {id: 'sn-note-type'});\n"
        "const baseSel = make(scope, 'select', {id: 'sn-base-field'});\n"
        "const decksBtn = make(scope, 'button', {id: 'sn-decks-btn'}, 'All decks');\n"
        "baseSel.value = 'Word';\n"
        f"const CATALOG = {json.dumps(catalog)};\n"
        "let rows = [{field: 'IPA', prompt: ''}];\n"
        "function collectRows() { return rows; }\n"
        "function selectedDeckIds() { return []; }\n"
        "function collectOptions() { return {}; }\n"
        "const saveBtn = {disabled: false};\n"
        "let saved = 0;\n"
        "function beginSaveWithSync() { saved += 1; }\n"
        "function send(op, data, cb) { calls.push(JSON.stringify({op: op, data: data}));"
        f" if (cb) {{ cb({json.dumps(answer)}); }} }}\n"
    )
    # How a provider is named: the catalog piece's own two functions, not a stand-in.
    catalog_piece = read_asset(html_module.__file__, "web", "02-catalog.js")
    labels = "\n".join(
        _shipped(catalog_piece, name) for name in ("isTts", "providerLabel")
    )
    script = read_asset(html_module.__file__, "web", "12-window.js")
    return with_i18n(
        "(function () {\n"
        + stand_ins
        + labels
        + "\n"
        + script
        + "\n"
        + checks
        + "\n})();"
    )


def _shipped(source: str, name: str) -> str:
    """The top-level page function ``name``, cut out of its piece of the page IIFE."""
    found = re.search(rf"  function {name}\(.*?\n  \}}", source, re.S)
    assert found, f"{name} moved"
    return found.group(0)


_IN_USE = {
    "text": {"provider": "gemini", "model": "gemini-2.5-flash", "own": False},
    "image": {"provider": "openai", "model": "", "own": True},
    "sound": {"provider": "edge_tts", "model": "en-GB-RyanNeural", "own": False},
}

#: Reads each chip as ``[kind, provider, model, own]``.
_CHIPS = (
    "out.push(document.getElementById('sn-models').querySelectorAll("
    "'.sn-model-chip').map(function (c) { return [c.children[0].textContent,"
    " c.children[1].textContent, c.children[2].textContent,"
    " c.getAttribute('data-own')]; }));"
)


def _sound_chip(run_in_page, sound: dict) -> list:
    (chips,) = run_in_page(
        _STAGE, _chunk({"in_use": {**_IN_USE, "sound": sound}}, _CHIPS)
    )
    return chips[2]


class TestTheModelsHero:
    def test_it_shows_each_kind_of_work_with_its_provider_and_model(self, run_in_page):
        # Text, Image and Sound (text-to-speech): the names every surface uses. The title is
        # the provider, the subtitle the model; never "its default model".
        (chips,) = run_in_page(_STAGE, _chunk({"in_use": _IN_USE}, _CHIPS))

        assert chips == [
            ["Text", "gemini", "gemini-2.5-flash", "false"],
            # Its own choice says so after the kind; never a stray "Image ·".
            ["Image · set for Smart Notes", "openai", "(not set)", "true"],
            ["Sound", "edge_tts", "en-GB-RyanNeural", "false"],
        ]

    def test_an_endpoints_model_says_where_it_runs(self, run_in_page):
        in_use = {
            **_IN_USE,
            "text": {
                "provider": "custom:home-server",
                "model": "qwen3-4b",
                "mode": "gpu",
            },
        }

        (chips,) = run_in_page(_STAGE, _chunk({"in_use": in_use}, _CHIPS))

        assert chips[0][1:3] == ["custom:home-server", "qwen3-4b · GPU"]

    def test_each_provider_is_named_as_every_picker_names_it(self, run_in_page):
        """``custom:stubserver`` on a chip read as an id; it reads as its picker label."""
        catalog = {
            "in_use": {**_IN_USE, "text": {"provider": "custom:gpu", "model": "m"}},
            "provider_labels": {
                "llm": {"custom:gpu": {"label": "remote::gpu"}},
                "tts": {"edge_tts": {"label": "remote::Edge TTS"}},
            },
        }

        (chips,) = run_in_page(_STAGE, _chunk(catalog, _CHIPS))

        assert [chip[1] for chip in chips] == [
            "remote::gpu",
            "openai",
            "remote::Edge TTS",
        ]

    def test_sound_on_auto_detect_shows_its_model_then_the_voice_and_languages(
        self, run_in_page
    ):
        # The provider and model chosen; never the providers of every language's voice.
        sound = {
            "provider": "custom:home-server",
            "model": "kokoro-82m",
            "mode": "gpu",
            "voice": "auto_voices",
            "auto": True,
            "langs": ["ar", "en", "vi"],
            "own": True,
        }

        assert _sound_chip(run_in_page, sound) == [
            "Sound · set for Smart Notes",
            "custom:home-server · kokoro-82m · GPU",
            "Voice: Auto-detect (ar, en, vi)",
            "true",
        ]

    def test_omnias_default_on_auto_detect_names_its_provider_alone(self, run_in_page):
        sound = {
            "provider": "edge_tts",
            "model": "",
            "voice": "auto_voices",
            "auto": True,
            "langs": ["en", "vi"],
            "own": False,
        }

        assert _sound_chip(run_in_page, sound)[1:3] == [
            "edge_tts",
            "Voice: Auto-detect (en, vi)",
        ]

    def test_sound_on_one_provider_is_titled_by_it_alone(self, run_in_page):
        sound = {
            "provider": "custom:home-server",
            "model": "kokoro-82m",
            "mode": "gpu",
            "own": True,
        }

        assert _sound_chip(run_in_page, sound) == [
            "Sound · set for Smart Notes",
            "custom:home-server",
            "kokoro-82m · GPU",
            "true",
        ]

    def test_the_footnote_is_one_short_line(self, run_in_page):
        (note,) = run_in_page(
            _STAGE,
            _chunk(
                {"in_use": _IN_USE},
                "out.push(document.getElementById('sn-models')"
                ".querySelector('.sn-models-note').textContent);",
            ),
        )

        assert (
            note == "Fields on “(inherit)” use these; a field can pick its own model."
        )

    def test_a_voice_less_default_says_it_speaks_in_its_default_voice(
        self, run_in_page
    ):
        sound = {"provider": "google_translate", "model": "", "own": False}

        assert _sound_chip(run_in_page, sound)[1:3] == [
            "google_translate",
            "default voice",
        ]

    def test_no_label_or_subtitle_ends_in_a_separator(self, run_in_page):
        in_use = {
            "text": {"provider": "gemini", "model": "m", "mode": "", "own": True},
            "image": {"provider": "openai", "model": "", "mode": "gpu", "own": True},
            "sound": {"provider": "edge_tts", "auto": True, "langs": [], "own": False},
        }

        (chips,) = run_in_page(_STAGE, _chunk({"in_use": in_use}, _CHIPS))

        for chip in chips:
            for words in chip[:3]:
                assert words.strip() == words and not words.endswith("·"), chip

    def test_its_voices_link_opens_the_settings_on_sound(self, run_in_page):
        # Speech has no model of its own here: its voices are the Auto-detect map.
        (sent,) = run_in_page(
            _STAGE,
            _chunk(
                {"in_use": _IN_USE},
                "fire(document.getElementById('sn-models')"
                ".querySelector('.sn-models-voices'), 'click'); out.push(calls[0]);",
            ),
        )

        assert json.loads(sent) == {"op": "open_ai_settings", "data": {"tab": "sound"}}

    def test_without_the_models_in_use_there_is_no_hero(self, run_in_page):
        (hidden,) = run_in_page(
            _STAGE,
            _chunk({}, "out.push(document.getElementById('sn-models').hidden);"),
        )

        assert hidden is True


class TestTheScopeSentence:
    def test_the_three_controls_sit_inside_one_sentence(self, run_in_page):
        (parts,) = run_in_page(
            _STAGE,
            _chunk(
                {},
                "out.push(scope.children.map(function (c) {"
                " return c.id || c.textContent; }));",
            ),
        )

        assert parts == [
            "Fill",
            "sn-note-type",
            "notes from their",
            "sn-base-field",
            "field, in",
            "sn-decks-btn",
        ]

    def test_vietnamese_orders_it_its_own_way(self, run_in_page):
        i18n.set_language("vi")

        (parts,) = run_in_page(
            _STAGE,
            _chunk(
                {},
                "out.push(scope.children.map(function (c) {"
                " return c.id || c.textContent; }));",
            ),
        )

        assert parts == [
            "Điền các note",
            "sn-note-type",
            "từ field",
            "sn-base-field",
            "của chúng, trong",
            "sn-decks-btn",
        ]


class TestTheSaveBar:
    def test_it_says_nothing_until_something_changes(self, run_in_page):
        before, after = run_in_page(
            _STAGE,
            _chunk(
                {},
                "markSaved(); out.push(dirty.hidden);"
                "rows = [{field: 'IPA', prompt: 'Say it'}]; fire(document.body, 'input');"
                "out.push(dirty.hidden);",
            ),
        )

        assert (before, after) == (True, False)

    def test_a_save_or_an_undone_change_clears_it(self, run_in_page):
        saved, undone = run_in_page(
            _STAGE,
            _chunk(
                {},
                "markSaved(); rows = [{field: 'IPA', prompt: 'Say it'}];"
                "fire(document.body, 'input'); markSaved(); out.push(dirty.hidden);"
                "rows = [{field: 'IPA', prompt: 'x'}]; fire(document.body, 'change');"
                "rows = [{field: 'IPA', prompt: 'Say it'}]; fire(document.body, 'change');"
                "out.push(dirty.hidden);",
            ),
        )

        assert (saved, undone) == (True, True)

    def test_it_tells_the_settings_window_whether_anything_waits_to_be_saved(
        self, run_in_page
    ):
        # Asked before a language switch, which would draw the page anew over the edit.
        unloaded, loaded, edited = run_in_page(
            _STAGE,
            _chunk(
                {},
                "out.push(window.omniaUnsaved()); markSaved(); out.push(window.omniaUnsaved());"
                "rows = [{field: 'IPA', prompt: 'Say it'}]; out.push(window.omniaUnsaved());",
            ),
        )

        assert (unloaded, loaded, edited) == (False, False, True)

    def test_ctrl_s_saves(self, run_in_page):
        (count,) = run_in_page(
            _STAGE,
            _chunk(
                {},
                "fire(document.body, 'keydown', {key: 's', metaKey: true});"
                "out.push(saved);",
            ),
        )

        assert count == 1


#: Smart Notes' Model section as the dialog bakes it (``CATALOG.ai_models``).
_AI_MODELS = {
    "heading": "Model",
    "intro": "",
    "saved": "Saved",
    "labels": {
        "inherit": "Omnia’s default",
        "model_default": "(default)",
    },
    "needs": [
        {
            "kind": kind,
            "label": kind.title(),
            "purpose": "",
            "value": {"provider": "", "model": ""},
            "sources": {
                "providers": [
                    {"id": "openai", "label": "openai", "hint": "", "models": []}
                ],
                "inherit": {"label": "Omnia’s default"},
            },
        }
        for kind in ("text", "image")
    ],
}


class TestItsModelSection:
    """Smart Notes' own text and image model, chosen in its page under the chips (ADR-034)."""

    def _run(self, run_in_page, checks: str, answer: dict | None = None) -> list:
        return run_in_page(
            _STAGE,
            model_source()[1],
            feature_models()[1],
            MENU_STEPS,
            _chunk({"in_use": _IN_USE, "ai_models": _AI_MODELS}, checks, answer),
        )

    def test_change_opens_it_under_the_chips(self, run_in_page):
        (states,) = self._run(
            run_in_page,
            "const hero = document.getElementById('sn-models');"
            "const change = hero.querySelector('.sn-models-open');"
            "const section = hero.querySelector('.omnia-fm');"
            "const seen = [[change.textContent, section.hidden]];"
            "fire(change, 'click');"
            "seen.push([change.textContent, section.hidden,"
            " change.getAttribute('aria-expanded')]);"
            "out.push(seen);",
        )

        assert states == [["Change", True], ["Done", False, "true"]]

    def test_a_choice_is_saved_and_the_chips_follow_it(self, run_in_page):
        in_use = {
            **_IN_USE,
            "text": {"provider": "openai", "model": "gpt-x", "own": True},
        }
        (result,) = self._run(
            run_in_page,
            "const hero = document.getElementById('sn-models');"
            "const row = hero.querySelector('.omnia-fm-need[data-kind=\"text\"]');"
            # The row's menu: a provider that lists no model offers its own default.
            "menuPick(row, ['openai']);"
            "out.push({sent: JSON.parse(calls[calls.length - 1]),"
            " chip: hero.querySelectorAll('.sn-model-chip')[0].children"
            ".map(function (c) { return c.textContent; })});",
            answer={"in_use": in_use},
        )

        assert result["sent"] == {
            "op": "save_ai_choice",
            "data": {"kind": "text", "provider": "openai", "model": ""},
        }
        assert result["chip"] == ["Text · set for Smart Notes", "openai", "gpt-x"]

    def test_without_a_section_to_draw_there_is_no_change_button(self, run_in_page):
        (count,) = run_in_page(
            _STAGE,
            _chunk(
                {"in_use": _IN_USE},
                "out.push(document.getElementById('sn-models')"
                ".querySelectorAll('.sn-models-open').length);",
            ),
        )

        assert count == 1  # the voices link only
