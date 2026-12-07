"""The Tailscale row's buttons, in the shipped page script, on the shared fake DOM.

The script is the real ``page.js`` wrapped the way the page builder wraps it, so a press here
sends exactly what a press in Anki sends.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import read_asset, with_i18n
from omnia.gui.shell.sync import document as sync_html

_ROW = """
const row = make(document.body, "div", {id: "sync-mesh"});
const install = make(row, "button", {"data-mesh": "install"}, "Install Tailscale");
const again = make(row, "button", {"data-mesh": "check"}, "Check again");
"""


def _script() -> str:
    return with_i18n(read_asset(sync_html.__file__, "web", "page.js"))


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


#: The fake DOM parses no markup, so ``outerHTML`` is given just enough to stand in for the
#: browser here: the element is replaced by a fresh row holding one enabled *Check again*.
_OUTER_HTML = """
Object.defineProperty(Node.prototype, "outerHTML", {
  set: function (markup) {
    const fresh = document.createElement("div");
    fresh.id = "sync-mesh";
    fresh._markup = markup;
    make(fresh, "button", {"data-mesh": "check"}, "Check again");
    this.parentNode.insertBefore(fresh, this);
    this.parentNode.removeChild(this);
  },
});
"""


class TestTheRowPushedInPlace:
    def test_a_pushed_row_replaces_the_old_one_and_its_buttons_work(self, run_in_page):
        stale, fresh, sent = run_in_page(
            _ROW,
            _OUTER_HTML,
            _script(),
            'fire(again, "click");',  # disabled, reading "Checking…"
            'window.omniaSyncMesh("<div id=\\"sync-mesh\\">…</div>");',
            "calls.length = 0;",
            'const button = document.querySelector("[data-mesh]");',
            'fire(button, "click");',
            "out.push(document.getElementById('sync-mesh') === row, "
            "!!button.disabled, calls);",
        )

        assert stale is False  # the old row is gone
        assert fresh is True  # the new button was bound: pressing it disabled it
        assert _sent(sent) == [{"plugin": "sync", "op": "mesh-check", "data": {}}]

    def test_a_push_without_a_row_on_the_page_does_nothing(self, run_in_page):
        (calls,) = run_in_page(
            _script(), 'window.omniaSyncMesh("<div></div>");', "out.push(calls);"
        )

        assert calls == []
