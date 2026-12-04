"""The Tailscale row's buttons, in the shipped page script, on the shared fake DOM.

The script is the real ``sync.js`` wrapped the way the page builder wraps it, so a press here
sends exactly what a press in Anki sends.
"""

from __future__ import annotations

import json

from omnia.gui.assets import read_asset, with_i18n
from omnia.gui.sync import html as sync_html

_ROW = """
const row = make(document.body, "div", {id: "sync-mesh"});
const install = make(row, "button", {"data-mesh": "install"}, "Install Tailscale");
const again = make(row, "button", {"data-mesh": "check"}, "Check again");
"""


def _script() -> str:
    return with_i18n(read_asset(sync_html.__file__, "web", "sync.js"))


def _sent(calls: list[str]) -> list[dict]:
    return [json.loads(call.removeprefix("omnia:")) for call in calls]


class TestTheRowsButtons:
    def test_install_sends_its_op_once_and_is_disabled(self, run_in_page):
        calls, disabled = run_in_page(
            _ROW,
            _script(),
            'fire(install, "click");',
            "out.push(calls, install.disabled);",
        )

        assert _sent(calls) == [{"plugin": "sync", "op": "mesh-install", "data": {}}]
        assert disabled is True

    def test_check_again_says_it_is_checking(self, run_in_page):
        calls, text = run_in_page(
            _ROW,
            _script(),
            'fire(again, "click");',
            "out.push(calls, again.textContent);",
        )

        assert _sent(calls)[0]["op"] == "mesh-check"
        assert text == "Checking…"

    def test_a_page_without_the_row_loads(self, run_in_page):
        (calls,) = run_in_page(_script(), "out.push(calls);")

        assert calls == []
