/**
 * @fileoverview The icon buttons of a note type's row: Edit, On/Off, Copy to and ✕, each named
 * by Omnia's own tooltip (a browser `title=` is banned). Shared by the settings window's Note
 * types popover (shell/settings/web/06-note-types.js) and the note type list of a page that keeps
 * its own (note-type-list.js, Memory Stages), so a row reads and acts the same in both.
 *
 * A tip is drawn over the page where its button is (fixed to the window), so a scrolling box
 * cannot clip it. It is placed once, when its button is pointed at or focused: a scroll under a
 * still pointer would leave it behind, so any scroll on the page hides every tip until a button
 * is pointed at or focused again. ES5 and worded by the page: nothing here is English.
 */

/** The buttons' icons: TRUSTED path data in a 24x24 box, drawn in the text colour. */
var OMNIA_ROW_ICONS = {
  edit: "M12 20h9 M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z",
  power: "M12 2v10 M18.36 6.64a9 9 0 1 1-12.73 0",
  copy: "M9 9h11v11H9z M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1",
  remove: "M18 6 6 18 M6 6l12 12",
  list: "M8 6h13 M8 12h13 M8 18h13 M3 6h.01 M3 12h.01 M3 18h.01",
  rename: "M5 7V5h14v2 M12 5v14 M9 19h6",
  back: "M19 12H5 M12 19l-7-7 7-7",
  info: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z M12 16v-5 M12 8h.01",
};

/**
 * One icon button of a row, its name said by its tooltip.
 * @param {string} kind Its classes after `omnia-nt-act`: `omnia-nt-edit`, `-switch`, `-copy`,
 *     `-remove` or `-info` (and any of the page's own).
 * @param {string} path Its icon (`OMNIA_ROW_ICONS`).
 * @param {string} name What it does: its tooltip, and its aria-label unless the caller names it
 *     otherwise (a toggle keeps one name and says its state with aria-pressed).
 * @param {function(!Element)} act What a press does, handed the button. The press goes no
 *     further: a click on the row around it (which opens the row) is not one.
 * @return {!Element}
 */
function omniaRowAction(kind, path, name, act) {
  var button = document.createElement("button");
  button.className = "omnia-nt-act " + kind;
  button.type = "button";
  button.setAttribute("aria-label", name);
  var icon = document.createElement("span");
  icon.className = "omnia-glyph";
  icon.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + path +
    '"></path></svg>';
  button.appendChild(icon);
  var tip = document.createElement("span");
  tip.className = "omnia-nt-tip";
  tip.textContent = name;
  tip.setAttribute("aria-hidden", "true");
  button.appendChild(tip);
  var place = function () {
    var box = button.getBoundingClientRect();
    tip.style.top = Math.round((box.top || 0) + (box.height || 0) + 6) + "px";
    tip.style.right = Math.max(8, Math.round(window.innerWidth - (box.right || 0))) + "px";
    tip.style.visibility = "";
  };
  button.addEventListener("mouseenter", place);
  button.addEventListener("focus", place);
  button.addEventListener("click", function (ev) {
    ev.stopPropagation();
    act(button);
  });
  return button;
}

// Any scroll, of the page or of a box in it (seen while it is captured: a scroll does not
// bubble), leaves a placed tip where its button was: every tip goes until placed again.
document.addEventListener("scroll", function () {
  Array.prototype.forEach.call(document.querySelectorAll(".omnia-nt-tip"), function (tip) {
    tip.style.visibility = "hidden";
  });
}, true);
