"""This computer's Port line, in the shipped page script, on the shared fake DOM."""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import read_asset, with_i18n
from omnia.gui.shell.sync import document as sync_html

_LINE = """
const box = make(document.body, "input", {id: "sync-port"});
box.value = "9123";
const use = make(document.body, "button", {id: "sync-port-use"}, "Use this port");
"""


def _script() -> str:
    return with_i18n(read_asset(sync_html.__file__, "web", "page.js"))


class TestThePortLine:
    def test_use_sends_the_port_typed_once(self, run_in_page):
        calls, disabled = run_in_page(
            _LINE, _script(), 'fire(use, "click");', "out.push(calls, use.disabled);"
        )

        assert [json.loads(call.removeprefix("omnia:")) for call in calls] == [
            {"plugin": "sync", "op": "port", "data": {"port": "9123"}}
        ]
        assert disabled is True

    def test_enter_in_the_box_uses_it_too(self, run_in_page):
        (calls,) = run_in_page(
            _LINE,
            _script(),
            'fire(box, "keydown", {key: "Enter"});',
            "out.push(calls);",
        )

        assert len(calls) == 1
