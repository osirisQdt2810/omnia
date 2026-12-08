"""Steps for a page test that drives the cascading model menu (gui/shell/kit/web/model-menu.js) in node.

Every pane with a model row draws the same menu; a test of that pane picks through it the way a
learner does — open the button, click each level's entry by its words — and reads what the
button says. ``MENU_STEPS`` is JavaScript for ``tests/fake_dom.js``, put after the page's own
scripts:

* ``menuShown(node)``: what each menu button under ``node`` says, in order;
* ``menuPick(node, path)``: open the (first) menu under ``node`` and click ``path``'s entries;
* ``menuEntry(node, words)``: the open menu's entry named ``words``, or undefined (the open
  levels are drawn in a layer on ``<body>``, not under ``node``; one menu is open at a time).
"""

from __future__ import annotations

MENU_STEPS = """
function menuShown(node) {
  return node.querySelectorAll(".omnia-mm-value").map(function (v) { return v.textContent; });
}
function menuEntry(node, words) {
  const layer = document.body.children.filter(function (n) {
    return n.classList.contains("omnia-mm-layer");
  })[0];
  return (layer ? layer.querySelectorAll(".omnia-mm-item") : []).filter(function (item) {
    return item.querySelector(".omnia-mm-name").textContent === words;
  })[0];
}
function menuPick(node, path) {
  fire(node.querySelector(".omnia-mm-button"), "click");
  path.forEach(function (words) {
    const item = menuEntry(node, words);
    if (!item) { throw new Error("no menu entry: " + words); }
    fire(item, "click");
  });
}
"""
