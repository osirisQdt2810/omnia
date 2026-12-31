"""The Clippers page's script, run in node on the shared fake DOM.

It draws a panel per clipper from the payload, each with its five switches and what each needs
under it, sends the port typed, the switches and the save boxes, draws the page again from what
Python answers, and turns the install status Python pushes into the buttons' words.
"""

from __future__ import annotations

import copy
import json

from omnia.core.language import i18n
from omnia.gui.shell.clippers import document
from omnia.gui.shell.kit.assets import (
    deck_picker,
    popup_layer,
    read_asset,
    with_i18n,
    with_sender,
)

_ON = {
    "lookup": True,
    "add_note": True,
    "regenerate": True,
    "fix_phrase": True,
    "translate": True,
}


def _clipper(key: str, name: str, kind: str, **switches: bool) -> dict:
    return {
        "key": key,
        "name": name,
        "kind": kind,
        "about": "About it.",
        "autogen_label": "Auto-generate cards.",
        "autogen": False,
        "count": 2,
        "lookup": "Searches the whole collection · up to 5 notes, 8 fields each",
        "switches": {**_ON, **switches},
        "save": {"deck": "Omnia::Phrase Check", "note_type": "Omnia Phrase Check"},
    }


_PAYLOAD = {
    "service": {"port": 8766, "state": "running"},
    "clippers": [
        _clipper("web_clipper", "Omnia Web Clipper", "web"),
        _clipper("desktop_clipper", "Omnia Desktop Clipper", "desktop"),
    ],
    "running": {
        "smart_notes": False,
        "phrase_check": True,
        "translate": True,
        "smart_notes_regenerate": True,
    },
    "discard": True,
    "decks": ["Default", "Omnia::Phrase Check"],
    "note_types": ["Basic", "Omnia Phrase Check"],
}

_SHELL = """
// The 10 s safety net on the install buttons would keep node alive: no timers here.
function setTimeout() { return 0; }
const portBox = make(document.body, "input", {id: "cl-port"});
const apply = make(document.body, "button", {id: "cl-port-apply"});
const portMsg = make(document.body, "span", {id: "cl-port-msg"});
const state = make(document.body, "span", {id: "cl-service-state"});
const list = make(document.body, "div", {id: "cl-clippers"});
const discard = make(document.body, "input", {id: "cl-discard"});
make(document.body, "datalist", {id: "cl-note-types"});
function panelOf(key) { return list.querySelector('section[data-key="' + key + '"]'); }
function rowOf(key, name) {
  return panelOf(key).querySelector('li[data-feature="' + name + '"]');
}
function switchOf(key, name) { return rowOf(key, name).querySelector("input"); }
"""


def _script(payload: dict = _PAYLOAD) -> str:
    page = read_asset(document.__file__, "web", "page.js")
    return f"window.__CLIPPERS = {json.dumps(payload)};\n" + with_i18n(
        with_sender("\n".join([popup_layer(), deck_picker()[1], page]))
    )


def _answering(payload: dict, *, saved: bool = True) -> str:
    """Python answers every op with ``payload`` as stored."""
    answer = json.dumps({"saved": saved, "payload": payload})
    return f"pycmd = function (msg, cb) {{ calls.push(msg); if (cb) cb({answer}); }};"


def _ops(calls: list[str]) -> list[dict]:
    return [json.loads(call.removeprefix("omnia:")) for call in calls]


class TestItDraws:
    def test_the_service_and_two_panels(self, run_in_page):
        text, tone, port, keys = run_in_page(
            _SHELL,
            _script(),
            "out.push(state.textContent, state.getAttribute('data-tone'), portBox.value,"
            " list.querySelectorAll('section').map(function (s) {"
            " return s.getAttribute('data-key'); }));",
        )

        assert (text, tone, port) == ("Running on port 8766", "ok", "8766")
        assert keys == ["web_clipper", "desktop_clipper"]

    def test_each_panel_has_the_same_five_switches_in_order(self, run_in_page):
        (rows,) = run_in_page(
            _SHELL,
            _script(),
            "out.push(list.querySelectorAll('section').map(function (s) {"
            " return s.querySelectorAll('li').map(function (li) {"
            " return li.getAttribute('data-feature'); }); }));",
        )

        assert (
            rows
            == [["lookup", "add_note", "regenerate", "fix_phrase", "translate"]] * 2
        )

    def test_what_each_switch_needs_sits_under_it_while_on(self, run_in_page):
        lookup, notes, fix, decks = run_in_page(
            _SHELL,
            _script(),
            "out.push(rowOf('web_clipper', 'lookup').textContent,"
            " rowOf('web_clipper', 'add_note').textContent,"
            " rowOf('web_clipper', 'fix_phrase').querySelectorAll('input')"
            ".map(function (i) { return i.value; }),"
            " rowOf('web_clipper', 'fix_phrase').querySelector('.omnia-mm-value')"
            ".textContent);",
        )

        assert (
            "Lookup settings…" in lookup and "Searches the whole collection" in lookup
        )
        # Smart Notes is off: said, with the way to it, and the toggle still under it.
        assert "Smart Notes is off" in notes and "Open Smart Notes" in notes
        assert "Auto-generate cards." in notes
        # The switch, then the note type box; the deck is picked, never typed.
        assert fix[-1] == "Omnia Phrase Check"
        assert decks == "Omnia::Phrase Check"

    def test_a_switch_that_is_off_hides_what_it_needs(self, run_in_page):
        payload = copy.deepcopy(_PAYLOAD)
        payload["clippers"][1]["switches"]["fix_phrase"] = False

        fix, checked = run_in_page(
            _SHELL,
            _script(payload),
            "out.push(rowOf('desktop_clipper', 'fix_phrase').textContent,"
            " switchOf('desktop_clipper', 'fix_phrase').checked);",
        )

        assert "Deck" not in fix and checked is False

    def test_phrase_check_off_links_to_its_pane(self, run_in_page):
        payload = copy.deepcopy(_PAYLOAD)
        payload["running"]["phrase_check"] = False

        (fix,) = run_in_page(
            _SHELL,
            _script(payload),
            "out.push(rowOf('web_clipper', 'fix_phrase').textContent);",
        )

        assert "Phrase Check is off" in fix and "Open Phrase Check" in fix

    def test_translate_off_links_to_its_pane(self, run_in_page):
        payload = copy.deepcopy(_PAYLOAD)
        row = "out.push(rowOf('web_clipper', 'translate').textContent);"

        (on,) = run_in_page(_SHELL, _script(payload), row)
        payload["running"]["translate"] = False
        (off,) = run_in_page(_SHELL, _script(payload), row)

        assert "Translate a selection" in on and "Translate is off" not in on
        assert "Translate is off" in off and "Open Translate" in off

    def test_in_vietnamese(self, run_in_page):
        i18n.set_language("vi")

        names, lookup = run_in_page(
            _SHELL,
            _script(),
            "out.push(list.querySelectorAll('.cl-feature-name')"
            ".map(function (n) { return n.textContent; }),"
            " rowOf('web_clipper', 'lookup').textContent);",
        )

        assert names[:5] == [
            "🔍 Tra từ",
            "(+) Note mới với Smart Notes",
            "↻ Tạo lại từ khung tra cứu",
            "🪄 Sửa một câu",
            "🌐 Dịch phần đã chọn",
        ]
        assert names[5:] == names[:5]
        assert "Thiết lập tra cứu…" in lookup

    def test_it_asks_for_the_install_status_once(self, run_in_page):
        (calls,) = run_in_page(_SHELL, _script(), "out.push(calls);")

        assert [op["op"] for op in _ops(calls)] == ["refresh_install_status"]


class TestRegenerateNeedsBoth:
    """Regenerate can only be on with Look words up AND New notes on."""

    def test_it_is_on_and_free_with_both_on(self, run_in_page):
        disabled, title = run_in_page(
            _SHELL,
            _script(),
            "out.push(switchOf('web_clipper', 'regenerate').disabled,"
            " rowOf('web_clipper', 'regenerate').querySelector('.cl-feature-head')"
            ".getAttribute('title'));",
        )

        assert disabled is False and title is None

    def test_it_is_disabled_with_a_reason_when_one_is_off(self, run_in_page):
        payload = copy.deepcopy(_PAYLOAD)
        payload["clippers"][0]["switches"].update(add_note=False, regenerate=False)

        disabled, title, desktop = run_in_page(
            _SHELL,
            _script(payload),
            "out.push(switchOf('web_clipper', 'regenerate').disabled,"
            " rowOf('web_clipper', 'regenerate').querySelector('.cl-feature-head')"
            ".getAttribute('title'),"
            " switchOf('desktop_clipper', 'regenerate').disabled);",
        )

        assert disabled is True
        assert "Look words up and New notes with Smart Notes" in title
        assert desktop is False  # the other clipper's is its own

    def test_turning_one_off_redraws_it_off_from_the_answer(self, run_in_page):
        stored = copy.deepcopy(_PAYLOAD)
        stored["clippers"][0]["switches"].update(lookup=False, regenerate=False)

        calls, checked, disabled = run_in_page(
            _SHELL,
            _script(),
            _answering(stored),
            "const box = switchOf('web_clipper', 'lookup');"
            'box.checked = false; fire(box, "change");',
            "out.push(calls, switchOf('web_clipper', 'regenerate').checked,"
            " switchOf('web_clipper', 'regenerate').disabled);",
        )

        assert _ops(calls)[-1] == {
            "plugin": "clippers",
            "op": "set_switch",
            "data": {"key": "web_clipper", "name": "lookup", "on": False},
        }
        assert (checked, disabled) == (False, True)


class TestItSends:
    def test_the_port_typed(self, run_in_page):
        (calls,) = run_in_page(
            _SHELL,
            _script(),
            'portBox.value = "9100"; fire(apply, "click");',
            "out.push(calls);",
        )

        assert _ops(calls)[-1] == {
            "plugin": "clippers",
            "op": "apply_port",
            "data": {"port": "9100"},
        }

    def test_a_switch_not_saved_is_put_back(self, run_in_page):
        checked, disabled = run_in_page(
            _SHELL,
            _script(),
            "const box = switchOf('desktop_clipper', 'fix_phrase');"
            'box.checked = false; fire(box, "change");',
            "out.push(box.checked, box.disabled);",
        )

        assert (checked, disabled) == (True, False)

    def test_a_clippers_autogen_toggle(self, run_in_page):
        (calls,) = run_in_page(
            _SHELL,
            _script(),
            "const box = panelOf('web_clipper').querySelector('input.cl-autogen');"
            'box.checked = true; fire(box, "change");',
            "out.push(calls);",
        )

        assert _ops(calls)[-1]["op"] == "set_autogen"
        assert _ops(calls)[-1]["data"] == {"key": "web_clipper", "on": True}

    def test_the_deck_a_clipper_saves_to(self, run_in_page):
        stored = copy.deepcopy(_PAYLOAD)
        stored["clippers"][1]["save"]["deck"] = "Reading::Fixes"

        calls, shown = run_in_page(
            _SHELL,
            _script(),
            _answering(stored),
            "fire(rowOf('desktop_clipper', 'fix_phrase').querySelector('.omnia-mm-button'),"
            " 'click');"
            "fire(document.querySelectorAll('.omnia-mm-item')[0], 'click');",
            "out.push(calls, rowOf('desktop_clipper', 'fix_phrase')"
            ".querySelector('.omnia-mm-value').textContent);",
        )

        assert _ops(calls)[-1]["data"] == {
            "key": "desktop_clipper",
            "field": "deck",
            "value": "Default",
        }
        assert shown == "Reading::Fixes"

    def test_add_deck_asks_python_to_create_it(self, run_in_page):
        (calls,) = run_in_page(
            _SHELL,
            _script(),
            "pycmd = function (msg, cb) { calls.push(msg);"
            " if (cb) cb({name: 'Reading::Fixes'}); };",
            "const row = rowOf('web_clipper', 'fix_phrase');"
            "fire(row.querySelector('.omnia-mm-button'), 'click');"
            "const items = document.querySelectorAll('.omnia-mm-item');"
            "fire(items[items.length - 1], 'click');"
            "row.querySelector('.omnia-dp-input').value = 'Reading::Fixes';"
            "fire(row.querySelector('.omnia-dp-confirm'), 'click');"
            "out.push(calls);",
        )

        sent = [op for op in _ops(calls) if op["op"] in ("create_deck", "set_save")]
        assert [op["op"] for op in sent] == ["create_deck", "set_save"]
        assert sent[0]["data"] == {"name": "Reading::Fixes"}
        assert sent[1]["data"]["value"] == "Reading::Fixes"


class TestTheInstallButtons:
    def test_the_status_python_pushes_names_them(self, run_in_page):
        before, after, launch = run_in_page(
            _SHELL,
            _script(),
            "const btn = document.getElementById('cl-install-web_clipper');"
            "out.push(btn.textContent);"
            "window.clippers.installStatus({web_clipper: {installed: true, upgrade: true}});"
            "out.push(btn.textContent,"
            " document.getElementById('cl-launch-web_clipper').disabled);",
        )

        assert (before, after, launch) == ("Checking…", "Upgrade", False)

    def test_a_redraw_keeps_what_the_status_said(self, run_in_page):
        (label,) = run_in_page(
            _SHELL,
            _script(),
            "window.clippers.installStatus({web_clipper: {installed: true}});"
            f"window.clippers.update({json.dumps(_PAYLOAD)});"
            "out.push(document.getElementById('cl-install-web_clipper').textContent);",
        )

        assert label == "Up to date"

    def test_no_answer_in_time_leaves_them_enabled_through_a_redraw(self, run_in_page):
        # The 10 s safety net, run by hand: no status came, and the cards are drawn again.
        shell = _SHELL.replace(
            "function setTimeout() { return 0; }",
            "const timers = []; function setTimeout(fn) { timers.push(fn); return 0; }",
        )
        label, disabled, late = run_in_page(
            shell,
            _script(),
            "timers.forEach(function (fn) { fn(); });"
            f"window.clippers.update({json.dumps(_PAYLOAD)});"
            "const btn = document.getElementById('cl-install-desktop_clipper');"
            "out.push(btn.textContent, btn.disabled);"
            "window.clippers.installStatus({desktop_clipper: {installed: true}});"
            "out.push(document.getElementById('cl-install-desktop_clipper').textContent);",
        )

        assert (label, disabled) == ("Install app", False)
        assert late == "Up to date"  # an answer that comes after all still names them
