"""The one sender every page uses: it waits for Anki's bridge, for a bounded time, and says so."""

from __future__ import annotations

from omnia.gui.shell.kit.assets import with_sender

_CLOCK = """
const timers = [];
window.setTimeout = function (fn) { timers.push(fn); };
const warnings = [];
console.warn = function (text) { warnings.push(text); };
function tick() { const due = timers.splice(0); due.forEach(function (fn) { fn(); }); }
"""


class TestOmniaSend:
    def test_a_connected_bridge_gets_the_envelope_at_once(self, run_in_page):
        (sent,) = run_in_page(
            _CLOCK,
            with_sender(""),
            "omniaSend('settings', 'open-pane', {id: 'x'}, null); out.push(calls);",
        )

        assert sent == [
            'omnia:{"plugin":"settings","op":"open-pane","data":{"id":"x"}}'
        ]

    def test_a_send_before_the_bridge_waits_and_goes_out_once_it_connects(
        self, run_in_page
    ):
        early, late = run_in_page(
            _CLOCK,
            "const realPycmd = pycmd; pycmd = undefined;",
            with_sender(""),
            "let answer = null;"
            "omniaSend('ai_settings', 'account_data', {}, function (r) { answer = 'cb'; });"
            "tick(); out.push(calls.length);"
            "pycmd = realPycmd; tick(); out.push([calls.length, answer]);",
        )

        assert early == 0
        assert late == [1, "cb"]

    def test_a_bridge_that_never_connects_is_said_in_the_console(self, run_in_page):
        warnings, waits = run_in_page(
            _CLOCK,
            "pycmd = undefined;",
            with_sender(""),
            "omniaSend('cultivation', 'refresh', {}, null);"
            "let n = 0; while (timers.length && n < 500) { tick(); n += 1; }"
            "out.push(warnings); out.push(n);",
        )

        assert warnings == [
            "cultivation: the Anki bridge never connected; dropped op refresh"
        ]
        assert waits == 200

    def test_every_page_sends_through_it(self):
        from pathlib import Path

        import omnia.gui

        gui = Path(omnia.gui.__file__).parent
        for page in (
            "shell/settings/web/01-page.js",
            "intelligence/settings/web/01-bridge.js",
            "progress/cultivation/web/page.js",
            "intelligence/smart_notes/web/01-bridge.js",
        ):
            source = (gui / page).read_text(encoding="utf-8")

            assert "omniaSend(" in source, page
            assert 'pycmd("omnia:"' not in source, page
