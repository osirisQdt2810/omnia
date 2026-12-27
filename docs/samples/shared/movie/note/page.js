/* ----- elements, and what this device remembers ----- */
function $(id) { return document.getElementById(id); }
function el(parent, tag, cls, text) {
  var node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text) node.textContent = text;
  if (parent) parent.appendChild(node);
  return node;
}
/* A button of the card ("tappable": AnkiDroid leaves a tap on it to the card). */
function button(parent, cls, text, run, label) {
  var b = el(parent, "button", cls + " tappable", text);
  b.type = "button";
  if (label) {
    b.setAttribute("aria-label", label);
    b.title = label;
  }
  b.addEventListener("click", function (ev) {
    if (ev && ev.stopPropagation) ev.stopPropagation();
    run(ev);
  });
  return b;
}
var FILLED = {prev: "M6 5h2.5v14H6zM20 5v14L9.5 12z", play: "M7 4.5v15l13-7.5z", pause: "M6 5h4v14H6zM14 5h4v14h-4z",
  next: "M15.5 5H18v14h-2.5zM4 5v14l10.5-7z", stop: "M7 7h10v10H7z"};
var DRAWN = {loop: "M17 3l3 3-3 3M20 6H8a4 4 0 0 0-4 4v1M7 21l-3-3 3-3M4 18h12a4 4 0 0 0 4-4v-1",
  mic: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21",
  eye: "M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9a3 3 0 1 1 0 6 3 3 0 0 1 0-6z",
  listen: "M7 9a5 5 0 1 1 9.6 2c-1 2.3-3.1 2.7-3.6 5-.4 2-1.5 3.5-3.4 3.5S6.5 18 6.5 16.5M10 9.5a2.2 2.2 0 1 1 3 2",
  subs: "M3.5 6h17v12h-17zM10.5 10.5a2 2 0 1 0 0 3M16.5 10.5a2 2 0 1 0 0 3",
  dict: "M4 20l1-4.5L16.5 4 20 7.5 8.5 19zM14 6.5l3.5 3.5", fill: "M3 9v6M7 15h10M21 9v6M3 15h1.5M19.5 15H21",
  quiz: "M9 9a3 3 0 1 1 4.5 2.6c-1 .6-1.5 1.2-1.5 2.4M12 17.5v.1M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18z",
  chat: "M4 5h16v11H11l-4.5 3.5V16H4z",
  bulb: "M9 17h6M10 20.5h4M8.5 14.5a5.5 5.5 0 1 1 7 0c-.6.5-.5 1.2-.5 2.5H9c0-1.3.1-2-.5-2.5z",
  close: "M6 6l12 12M18 6L6 18", info: "M12 11v5.5M12 7.5v.1M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18z",
  go: "M5 12h14M13 6l6 6-6 6", again: "M4 5v5h5M4.5 10a8 8 0 1 1-.4 4",
  say: "M4 9.5v5h3.5L12 19V5L7.5 9.5zM15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11"};
DRAWN.shadow = DRAWN.mic;
/* The picture ``name`` in ``parent``, before what it holds already when ``first``. */
function icon(parent, name, first) {
  var line = DRAWN[name], box = document.createElement("span");
  box.className = "mv-icon";
  box.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path ' + (line
    ? 'fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"'
    : 'fill="currentColor"') + ' d="' + (line || FILLED[name]) + '"></path></svg>';
  if (first && parent.firstChild) parent.insertBefore(box, parent.firstChild);
  else parent.appendChild(box);
  return box;
}
function empty(node) { while (node.firstChild) node.removeChild(node.firstChild); }
function recall(name) {
  try { return window.localStorage.getItem("movie." + name); } catch (e) { return null; }
}
function remember(name, value) {
  try { window.localStorage.setItem("movie." + name, String(value)); } catch (e) { /* this card only */ }
}
/* What the learner set in Omnia for this card, else what this template has. */
var given = window.omniaMovie || {};
function setting(part, name, fallback) {
  var here = given[part];
  return here && here[name] !== undefined && here[name] !== null ? here[name] : fallback;
}
/* What this card listens to outside itself, let go of when the next one is drawn. */
var undo = [];
function listen(node, name, run, capture) {
  node.addEventListener(name, run, !!capture);
  undo.push(function () { if (node.removeEventListener) node.removeEventListener(name, run, !!capture); });
}
