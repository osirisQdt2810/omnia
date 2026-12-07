"""Smart Notes' Cancel, in the shipped page script (``web/05-handlers.js``), run in node.

Cancel names the note type on screen, so its pane draws the page again, as saved, on that note
type instead of the collection's first. The Cancel wiring is cut out of the script as it ships
and run on the shared fake DOM with the page's note type picker stood in for.
"""

from __future__ import annotations

import omnia.gui.intelligence.smart_notes.document as html_module
from omnia.gui.shell.kit.assets import read_asset

_START = 'document.getElementById("sn-cancel")'


def _cancel_wiring() -> str:
    script = read_asset(html_module.__file__, "web", "05-handlers.js")
    start = script.index(_START)
    return script[start : script.index("});", start) + len("});")]


def test_cancel_sends_the_note_type_on_screen(run_in_page):
    (sent,) = run_in_page(
        "const cancel = make(document.body, 'button', {id: 'sn-cancel'});"
        "const noteTypeSel = {value: 'Verbs'};"
        "function send(op, data, cb) { calls.push({op: op, data: data}); }",
        _cancel_wiring(),
        "fire(cancel, 'click'); out.push(calls);",
    )

    assert sent == [{"op": "cancel", "data": {"note_type": "Verbs"}}]
