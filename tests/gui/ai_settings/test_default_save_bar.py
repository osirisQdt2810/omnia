"""Omnia's default provider and model are saved together, from a Save bar (UI_DESIGN §4.2).

A model belongs to the provider it was picked for, so picking one and then the other must not
write a half-made pair in between. The shipped page script is run whole, on the shared fake DOM
(``tests/fake_dom.js``), over the elements it looks up; what it sends is read back.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.ai_settings.html import build_ai_settings_html

#: The elements the page script reads, as ``web/page.html`` lays them out.
_PAGE = """
const _create = document.createElement;
document.createElement = function (tag) {
  const node = _create(tag);
  node.style.setProperty = function (k, v) { node.style[k] = v; };
  return node;
};
document.createTextNode = function (text) {
  const node = _create("#text");
  node.textContent = text;
  return node;
};
// Clearing a node by its markup clears its children, as a browser does.
Object.defineProperty(Node.prototype, "innerHTML", {
  get: function () { return ""; },
  set: function () { this.children = []; this._text = ""; },
});
Node.prototype.focus = function () {};
const IDS = ["sn-acct-autovoices", "sn-acct-credit", "sn-acct-default", "sn-acct-input",
  "sn-acct-kind", "sn-acct-msg", "sn-acct-out", "sn-acct-run", "sn-acct-test",
  "sn-acct-usage-box", "sn-acct-usage", "sn-autovoices-close", "sn-autovoices-done",
  "sn-autovoices-list", "sn-autovoices-modal", "sn-features-list", "sn-features-msg",
  "sn-features", "sn-keys", "sn-lightbox-img", "sn-lightbox", "sn-native-list", "sn-runtimes",
  "sn-omnia-infer", "sn-oinf-log-modal", "sn-oinf-log-text", "sn-oinf-log-close",
  "sn-stt-test", "sn-stt-record", "sn-stt-pick", "sn-stt-play", "sn-stt-take", "sn-stt-run",
  "sn-stt-msg", "sn-stt-out", "sn-stt-compare-row", "sn-stt-engine", "sn-stt-compare-engine",
  "sn-stt-compare", "sn-stt-compare-msg", "sn-stt-columns", "sn-stt-expected",
  "sn-stt-check"];
IDS.forEach(function (id) { make(document.body, "div", {id: id}); });
["text", "image", "sound", "stt", "features", "keys", "runtimes"].forEach(function (tab) {
  const button = make(document.body, "button", {class: "sn-subtab"});
  button.dataset = {subtab: tab};
});
let reply = null;
pycmd = function (msg, cb) { calls.push(msg); if (cb) { cb(reply); } };
const box = () => document.getElementById("sn-acct-default");
// The shared two-source control's provider and model selects, after its Source.
const selects = () => box().querySelectorAll("select").slice(1);
const source = () => box().querySelectorAll("select")[0];
const bar = () => box().querySelector(".sn-savebar");
function pick(index, value) {
  const sel = selects()[index];
  sel.value = value;
  fire(sel, "change");
}
function tab(name) {
  fire(document.querySelectorAll(".sn-subtab")
    .filter(function (b) { return b.dataset.subtab === name; })[0], "click");
}
function sent(op) {
  return calls.map(function (m) { return JSON.parse(m.slice("omnia:".length)); })
    .filter(function (e) { return e.op === op; });
}
"""

_DEFAULTS = {
    "text": {"provider": "gemini", "model": "gemini-2.5-flash"},
    "image": {"provider": "gemini", "model": ""},
    "sound": {"provider": "edge_tts", "model": ""},
    "stt": {"provider": "faster_whisper", "model": "small"},
}


@pytest.fixture(scope="module")
def script() -> str:
    catalog = {
        "llm_providers": ["gemini", "openai"],
        "image_providers": ["gemini", "openai"],
        "tts_providers": ["edge_tts"],
        "text_models": {"gemini": ["gemini-2.5-flash"], "openai": ["gpt-4o-mini"]},
        "image_models": {},
        "voices": {},
    }
    account = {"models": {"text": [], "image": [], "sound": []}, "defaults": _DEFAULTS}
    page = build_ai_settings_html(
        dark=False, catalog=catalog, tab="text", account=account
    )
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


def _run(run_in_page, script: str, *checks: str) -> list:
    return run_in_page(_PAGE, script, *checks)


class TestTheDefaultModelsSaveBar:
    def test_nothing_waits_until_something_is_picked(self, run_in_page, script):
        (shown,) = _run(run_in_page, script, "out.push(!!bar());")

        assert shown is False

    def test_a_provider_and_its_model_are_picked_without_writing_anything(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "pick(0, 'openai'); pick(1, 'gpt-4o-mini');"
            "out.push({sent: sent('set_default_model').length, bar: !!bar()});",
        )

        assert state == {"sent": 0, "bar": True}

    def test_it_tells_the_settings_window_whether_a_pick_waits_to_be_saved(
        self, run_in_page, script
    ):
        # Asked before a language switch, which would draw the page anew over the pick.
        clean, picked, reverted = _run(
            run_in_page,
            script,
            "out.push(window.omniaUnsaved()); pick(0, 'openai'); out.push(window.omniaUnsaved());"
            "fire(bar().querySelector('.sn-savebar-revert'), 'click');"
            "out.push(window.omniaUnsaved());",
        )

        assert (clean, picked, reverted) == (False, True, False)

    def test_save_writes_the_pair_as_one_change(self, run_in_page, script):
        (envelopes,) = _run(
            run_in_page,
            script,
            "pick(0, 'openai'); pick(1, 'gpt-4o-mini');"
            f"reply = {{defaults: Object.assign({json.dumps(_DEFAULTS)},"
            " {text: {provider: 'openai', model: 'gpt-4o-mini'}})};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push({sent: sent('set_default_model').map(function (e) { return e.data; }),"
            " bar: !!bar()});",
        )

        assert envelopes == {
            "sent": [{"kind": "text", "provider": "openai", "model": "gpt-4o-mini"}],
            "bar": False,
        }

    def test_revert_puts_back_what_is_saved_and_writes_nothing(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "pick(0, 'openai');"
            "fire(bar().querySelector('.sn-savebar-revert'), 'click');"
            "const shown = selects()[0].querySelectorAll('option')"
            ".filter(function (o) { return o.selected; }).map(function (o) { return o.value; });"
            "out.push({sent: sent('set_default_model').length, bar: !!bar(), shown: shown});",
        )

        assert state == {"sent": 0, "bar": False, "shown": ["gemini"]}

    def test_picking_back_what_is_saved_leaves_nothing_to_save(
        self, run_in_page, script
    ):
        (shown,) = _run(
            run_in_page,
            script,
            "pick(0, 'openai'); pick(0, 'gemini'); pick(1, 'gemini-2.5-flash');"
            "out.push(!!bar());",
        )

        assert shown is False

    def test_a_save_that_also_saved_the_other_kinds_pick_leaves_it_nothing_to_save(
        self, run_in_page, script
    ):
        # Text and image share one LLM provider: saving it for one saves it for both.
        (shown,) = _run(
            run_in_page,
            script,
            "tab('image'); pick(0, 'openai'); tab('text'); pick(0, 'openai');"
            f"reply = {{defaults: Object.assign({json.dumps(_DEFAULTS)},"
            " {text: {provider: 'openai', model: ''},"
            " image: {provider: 'openai', model: ''}})};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "tab('image'); out.push(!!bar());",
        )

        assert shown is False

    def test_a_refused_save_keeps_the_pick_and_says_why(self, run_in_page, script):
        (state,) = _run(
            run_in_page,
            script,
            "pick(0, 'openai');"
            "reply = {error: 'No key for openai.'};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push({bar: !!bar(),"
            " msg: document.getElementById('sn-acct-msg').textContent});",
        )

        assert state == {"bar": True, "msg": "No key for openai."}

    def test_ctrl_s_saves_what_waits(self, run_in_page, script):
        (count,) = _run(
            run_in_page,
            script,
            "pick(0, 'openai');"
            "fire(document.body, 'keydown', {key: 's', ctrlKey: true});"
            "out.push(sent('set_default_model').length);",
        )

        assert count == 1

    def test_a_provider_just_picked_keeps_its_own_model_and_says_so(
        self, run_in_page, script
    ):
        (shown,) = _run(
            run_in_page,
            script,
            "pick(0, 'openai');"
            "out.push(selects()[1].querySelectorAll('option')"
            ".filter(function (o) { return o.selected; })"
            ".map(function (o) { return [o.value, o.textContent]; }));",
        )

        # Saved as "" — the model configured for that provider — and shown as that.
        assert shown == [["", "(default)"]]
