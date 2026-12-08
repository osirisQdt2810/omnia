"""The popup layer (gui/shell/kit/web/popup-layer.js), run in node on the fake DOM: a popup's
levels on ``<body>``, one popup open at a time, a click outside closing it."""

from __future__ import annotations

from omnia.gui.shell.kit.assets import model_source

_PAGE = """
const closed = [];
function popup(name) {
  const owner = make(document.body, 'div', {});
  const button = make(owner, 'button', {});
  const layer = new OmniaPopupLayer('omnia-test-layer', owner, button, function () {
    closed.push(name + ':outside');
  });
  return {owner: owner, button: button, layer: layer,
    open: function () { layer.show(function () { closed.push(name); layer.hide(); }); }};
}
function onBody() {
  return document.body.children.filter(function (n) {
    return n.classList.contains('omnia-test-layer');
  }).length;
}
"""


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, model_source()[1], *steps)


class TestTheLayer:
    def test_it_is_on_body_while_shown_and_gone_after(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const a = popup('a'); a.open();"
            "const shown = [onBody(), a.layer.isShown()];"
            "a.layer.hide();"
            "out.push({shown: shown, after: [onBody(), a.layer.isShown()]});",
        )
        assert state == {"shown": [1, True], "after": [0, False]}

    def test_one_popup_is_open_at_a_time(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const a = popup('a'); const b = popup('b');"
            "a.open(); b.open();"
            "out.push({closed: closed, onBody: onBody(), shown: OmniaPopupLayer.shown === b.layer});",
        )
        assert state == {"closed": ["a"], "onBody": 1, "shown": True}

    def test_a_click_outside_closes_but_one_on_its_owner_does_not(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const a = popup('a'); a.open();"
            "fire(a.button, 'mousedown');"
            "const inside = closed.slice();"
            "fire(document.body, 'mousedown');"
            "out.push({inside: inside, outside: closed});",
        )
        assert state == {"inside": [], "outside": ["a:outside"]}

    def test_a_level_is_placed_in_the_window(self, run_in_page):
        (placed,) = _run(
            run_in_page,
            "const a = popup('a'); a.open();"
            "const box = make(a.layer.element, 'div', {}); box._from = null;"
            "a.layer.place(box);"
            "out.push([box.style.left !== undefined, box.style.top !== undefined]);",
        )
        assert placed == [True, True]
