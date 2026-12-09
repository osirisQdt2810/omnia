"""The Clippers page's script, run in node on the shared fake DOM.

It draws a card per clipper from the payload, says what each can use, sends the port typed and
the toggles, and turns the install status Python pushes into the buttons' words.
"""

from __future__ import annotations

import json

from omnia.gui.shell.clippers import document
from omnia.gui.shell.kit.assets import read_asset, with_i18n, with_sender

_PAYLOAD = {
    "service": {"port": 8766, "state": "running"},
    "clippers": [
        {
            "key": "web_clipper",
            "name": "Omnia Web Clipper",
            "kind": "web",
            "about": "A Chrome extension, for any web page.",
            "autogen_label": "Auto-generate cards.",
            "autogen": False,
            "count": 2,
            "lookup": "Searches the whole collection · up to 5 notes, 8 fields each",
        }
    ],
    "features": {"smart_notes": False, "phrase_check": True, "regenerate": True},
    "discard": True,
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
"""


def _script(payload: dict = _PAYLOAD) -> str:
    page = read_asset(document.__file__, "web", "page.js")
    return f"window.__CLIPPERS = {json.dumps(payload)};\n" + with_i18n(
        with_sender(page)
    )


def _ops(calls: list[str]) -> list[dict]:
    return [json.loads(call.removeprefix("omnia:")) for call in calls]


class TestItDraws:
    def test_the_service_and_a_card_per_clipper(self, run_in_page):
        text, tone, port, cards = run_in_page(
            _SHELL,
            _script(),
            "out.push(state.textContent, state.getAttribute('data-tone'), portBox.value,"
            " list.querySelectorAll('section').length);",
        )

        assert (text, tone, port, cards) == ("Running on port 8766", "ok", "8766", 1)

    def test_a_feature_that_is_off_links_to_its_pane(self, run_in_page):
        (words,) = run_in_page(_SHELL, _script(), "out.push(list.textContent);")

        assert "Smart Notes is off" in words and "Open Smart Notes" in words
        assert "Needs Smart Notes" in words
        # Phrase Check is on: ready, and no link to it.
        assert "Open Phrase Check" not in words

    def test_it_asks_for_the_install_status_once(self, run_in_page):
        (calls,) = run_in_page(_SHELL, _script(), "out.push(calls);")

        assert [op["op"] for op in _ops(calls)] == ["refresh_install_status"]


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

    def test_a_clippers_toggle(self, run_in_page):
        (calls,) = run_in_page(
            _SHELL,
            _script(),
            "const box = list.querySelector('input');"
            'box.checked = true; fire(box, "change");',
            "out.push(calls);",
        )

        assert _ops(calls)[-1]["op"] == "set_autogen"
        assert _ops(calls)[-1]["data"] == {"key": "web_clipper", "on": True}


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
