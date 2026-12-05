"""The Smart Notes window around its table: the models hero, the scope sentence, the Save bar.

``web/12-window.js`` is run on the shared fake DOM (``tests/fake_dom.js``) inside an IIFE, as the
page runs it, with the names it borrows from the page's other pieces (the three scope controls,
the baked catalog, ``send``, the collectors and the Save path) stood in for.
"""

from __future__ import annotations

import json

import omnia.gui.smart_notes.html as html_module
from omnia.core import i18n
from omnia.gui.assets import read_asset, with_i18n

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


def _chunk(catalog: dict, checks: str) -> str:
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
        "function send(op, data, cb) { calls.push(JSON.stringify({op: op, data: data})); }\n"
    )
    script = read_asset(html_module.__file__, "web", "12-window.js")
    return with_i18n(
        "(function () {\n" + stand_ins + script + "\n" + checks + "\n})();"
    )


_IN_USE = {
    "text": {"provider": "gemini", "model": "gemini-2.5-flash", "own": False},
    "image": {"provider": "openai", "model": "", "own": True},
    "sound": {
        "voices": [{"lang": "en", "provider": "edge_tts", "voice": "en-GB-RyanNeural"}],
        "own": False,
    },
}

#: Reads each chip as ``[kind, provider, model, own]``.
_CHIPS = (
    "out.push(document.getElementById('sn-models').querySelectorAll("
    "'.sn-model-chip').map(function (c) { return [c.children[0].textContent,"
    " c.children[1].textContent, c.children[2].textContent,"
    " c.getAttribute('data-own')]; }));"
)


def _speech_chip(run_in_page, voices: list) -> list:
    (chips,) = run_in_page(
        _STAGE,
        _chunk(
            {"in_use": {**_IN_USE, "sound": {"voices": voices, "own": False}}}, _CHIPS
        ),
    )
    return chips[1][1:3]


class TestTheModelsHero:
    def test_it_shows_each_kind_of_work_with_its_provider_and_model(self, run_in_page):
        (chips,) = run_in_page(_STAGE, _chunk({"in_use": _IN_USE}, _CHIPS))

        assert chips == [
            ["Text", "gemini", "gemini-2.5-flash", "false"],
            ["Speech", "edge_tts", "en-GB-RyanNeural · en", "false"],
            ["Image", "openai", "its default model", "true"],
        ]

    def test_speech_with_a_voice_per_language_names_the_languages(self, run_in_page):
        voices = [
            {"lang": "en", "provider": "edge_tts", "voice": "en-GB-RyanNeural"},
            {"lang": "vi", "provider": "piper", "voice": "vi_VN-vais1000-medium"},
        ]

        assert _speech_chip(run_in_page, voices) == ["Auto-detect voices", "en, vi"]

    def test_speech_with_no_auto_detect_voice_says_it_is_not_set(self, run_in_page):
        assert _speech_chip(run_in_page, []) == [
            "(not set)",
            "no Auto-detect voice yet",
        ]

    def test_a_language_only_voice_names_its_language(self, run_in_page):
        voices = [{"lang": "ja", "provider": "google_translate", "voice": ""}]

        assert _speech_chip(run_in_page, voices) == ["google_translate", "ja"]

    def test_its_link_opens_the_settings_window(self, run_in_page):
        (sent,) = run_in_page(
            _STAGE,
            _chunk(
                {"in_use": _IN_USE},
                "fire(document.getElementById('sn-models')"
                ".querySelector('.sn-models-open'), 'click'); out.push(calls[0]);",
            ),
        )

        assert json.loads(sent) == {"op": "open_ai_settings", "data": {"tab": "text"}}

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
