/* ----- elements, and what the learner set ----- */
function $(id) { return document.getElementById(id); }
function el(parent, tag, cls, text) {
  var node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text) node.textContent = text;
  if (parent) parent.appendChild(node);
  return node;
}
/* A button of the card ("tappable": AnkiDroid leaves a tap on it to the card). A press leaves the
   keyboard where it is: in the box. */
function button(parent, cls, text, run, label) {
  var b = el(parent, "button", cls + " tappable", text);
  b.type = "button";
  if (label) {
    b.setAttribute("aria-label", label);
    b.title = label;
  }
  b.addEventListener("mousedown", function (ev) { if (ev && ev.preventDefault) ev.preventDefault(); });
  b.addEventListener("click", function (ev) {
    if (ev && ev.stopPropagation) ev.stopPropagation();
    run(ev);
  });
  return b;
}
var DRAWN = {check: "M4 13l5 5L20 6", hear: "M4 9.5v5h3.5L12 18V6L7.5 9.5zM15.5 9.5q2 2.5 0 5M18.5 7q3.5 5 0 10",
  play: "M6 4l14 8-14 8z", pause: "M6 4h4v16H6zM14 4h4v16h-4z", left: "M20 12H4M10 6l-6 6 6 6", right: "M9 5l7 7-7 7", down: "M6 9l6 6 6-6",
  picture: "M3 5h18v14H3zM4 17l5-6 4 4 3-3 5 5", mic: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3",
  close: "M6 6l12 12M18 6L6 18"};
/* The picture ``name`` in ``parent``, before what it holds already when ``first``. */
function icon(parent, name, first) {
  var box = document.createElement("span");
  box.className = "dn-icon dn-icon-" + name;
  box.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + DRAWN[name] + '"></path></svg>';
  if (first && parent.firstChild) parent.insertBefore(box, parent.firstChild);
  else parent.appendChild(box);
  return box;
}
function empty(node) { while (node.firstChild) node.removeChild(node.firstChild); }
/* What the learner set in Omnia for this card, else what this template has. */
var given = window.omniaDictation || {};
function setting(name, fallback) { return given[name] === undefined || given[name] === null ? fallback : given[name]; }
var SET = {write: setting("write", CFG.WRITE), check: setting("check", CFG.CHECK), tries: Number(setting("tries", CFG.TRIES)),
  blanks: setting("blanks", CFG.BLANKS), hint: Number(setting("hint", CFG.HINT_AFTER)), opens: setting("opens", CFG.OPENS), next: setting("next", CFG.NEXT_LINE),
  back: Number(setting("back", CFG.BACK_SECONDS)), key: setting("key", CFG.KEY_PHRASE), vi: setting("vi", CFG.VIETNAMESE), fit: setting("fit", CFG.PICTURE_ANSWER),
  look: setting("look", CFG.DARK_LOOK)};
/* What this card listens to outside itself, let go of when the next one is drawn. */
var undo = [];
function listen(node, name, run, capture) {
  node.addEventListener(name, run, !!capture);
  undo.push(function () { if (node.removeEventListener) node.removeEventListener(name, run, !!capture); });
}
