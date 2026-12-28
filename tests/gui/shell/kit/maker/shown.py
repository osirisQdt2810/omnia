"""Stand-ins for the tests of the maker windows: a dialog with no Qt, and a page's prelude."""

from __future__ import annotations

import json
from types import SimpleNamespace

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.core.system import anki_compat  # isort: skip
from omnia.gui.shell.kit.maker import window as maker_window  # isort: skip
from omnia.gui.shell.kit.web_dialog import WebDialog  # isort: skip

#: What a page expects of a browser that the shared fake page leaves out.
BROWSER = """
Node.prototype.focus = function () { document.activeElement = this; };
Node.prototype.setPointerCapture = function () {};
document.activeElement = null;
window.setTimeout = function (run, ms) { window.waits = {run: run, ms: ms}; return 1; };
window.clearTimeout = function () {};
["mk-body", "mk-foot", "mk-live"].forEach(function (id) { make(document.body, "div", {id: id}); });
// The shared page knows compound selectors; one inside another ("ol .mk-now") is told here.
const $$ = (selector) => selector.split(" ").reduce((found, part) => {
  const inside = [].concat(...found.map((node) => node.querySelectorAll(part)));
  return inside.filter((node, number) => inside.indexOf(node) === number);
}, [document]);
const $ = (selector) => $$(selector)[0] || null;
const sent = () => calls.splice(0).map((call) => {
  const said = JSON.parse(call.slice("omnia:".length));
  return [said.op, said.data];
});
const words = (selector) => $$(selector).map((node) => node.textContent);
"""


def headless(monkeypatch) -> SimpleNamespace:
    """Have a maker window open with no Qt: what its page is told lands in ``told``, and what is
    put off (``later``) runs at once unless ``hold`` is set."""
    seen = SimpleNamespace(told=[], questions=[], answer=True, ended=[], drops=[])

    def opened(self, parent=None, **options) -> None:
        self._web = SimpleNamespace(page=lambda: None)
        self.options = options

    def said(js: str) -> None:
        name, _, rest = js.removeprefix("omniaMaker.").partition("(")
        seen.told.append((name, *json.loads(f"[{rest[:-1]}]")))

    monkeypatch.setattr(WebDialog, "__init__", opened)
    monkeypatch.setattr(WebDialog, "eval_js", lambda _self, js: said(js))
    monkeypatch.setattr(WebDialog, "_cleanup_web", lambda _self: None)
    monkeypatch.setattr(
        WebDialog,
        "done",
        lambda _self, result: seen.ended.append(result),
        raising=False,
    )
    monkeypatch.setattr(WebDialog, "reject", lambda self: self.done(0))
    monkeypatch.setattr(WebDialog, "accept", lambda self: self.done(1), raising=False)
    monkeypatch.setattr(
        maker_window, "FileDrop", lambda _view, over, drop: seen.drops.append(drop)
    )
    monkeypatch.setattr(anki_compat, "single_shot", lambda _ms, run: run())

    def ask(question: str, **_options) -> bool:
        seen.questions.append(question)
        return seen.answer

    import aqt

    monkeypatch.setattr(aqt, "utils", SimpleNamespace(askUser=ask), raising=False)
    monkeypatch.setitem(__import__("sys").modules, "aqt.utils", aqt.utils)
    seen.state = lambda: next(
        what[1] for what in reversed(seen.told) if what[0] == "show"
    )
    seen.topic = lambda name: [w[2] for w in seen.told if w[:2] == ("tell", name)]
    return seen


def ask(window, op: str, **data):
    """What the page asks for, as the bridge hands it over."""
    return window.options["handlers"][op](data)
