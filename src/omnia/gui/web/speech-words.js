/**
 * @fileoverview A speech model's words, drawn by how sure it was of each.
 *
 * Shared by the speech-recognition playground (AI settings) and Voice Answer's Pronunciation
 * check (the reviewer), so a word looks and reads the same in both. ES5 and self-contained: the
 * reviewer evaluates it inside a snippet of its own. Every word on screen comes from Python
 * (`core/pronunciation/payload.py`): the rows, their tooltips and the `labels`; nothing here is
 * worded. Text is written with `textContent` only: a transcript is whatever was said.
 *
 * A band is never colour alone: unsure words have a dotted underline, doubtful ones a wavy
 * underline and a "?"; a differing word carries a "≠"; the tooltip says the percentage.
 */

/**
 * The words as a line of chips.
 * @param {!Array<!Object>} rows Entries of {text, band, tip, diff}.
 * @param {!Object} labels The fixed words (`nothing` when the line is empty).
 * @return {!Element}
 */
function omniaSpeechWords(rows, labels) {
  var box = document.createElement("span");
  box.className = "omnia-sw";
  if (!rows || !rows.length) {
    box.className += " omnia-sw-empty";
    box.textContent = labels.nothing || "";
    return box;
  }
  rows.forEach(function (row) {
    var chip = document.createElement("span");
    chip.className = "omnia-sw-word omnia-sw--" + row.band + (row.diff ? " omnia-sw--diff" : "");
    chip.textContent = row.text;
    chip.title = row.tip || "";
    chip.setAttribute("aria-label", row.tip || row.text);
    box.appendChild(chip);
  });
  return box;
}

/**
 * The legend: one sample chip per band, worded with its marking.
 * @param {!Array<!Object>} legend Entries of {band, label}.
 * @param {!Object} labels The fixed words (`legend`, the heading).
 * @return {!Element}
 */
function omniaSpeechLegend(legend, labels) {
  var box = document.createElement("div");
  box.className = "omnia-sw-legend";
  var head = document.createElement("span");
  head.textContent = labels.legend || "";
  box.appendChild(head);
  (legend || []).forEach(function (item) {
    var chip = document.createElement("span");
    chip.className = "omnia-sw-word omnia-sw--" + item.band;
    chip.textContent = item.label;
    box.appendChild(chip);
  });
  return box;
}

/**
 * The expected words over what was heard, one cell per step of the alignment.
 * @param {!Array<!Object>} rows Entries of {op, expected, heard, band, tip}.
 * @param {!Object} labels The fixed words (`expected`, `heard`).
 * @param {?function(string)} onSay Called with an expected word to hear; null: no buttons.
 * @param {string} sayLabel The 🔊 button's tooltip.
 * @return {!Element}
 */
function omniaSpeechAlignment(rows, labels, onSay, sayLabel) {
  var box = document.createElement("div");
  box.className = "omnia-sw-align";
  (rows || []).forEach(function (row) {
    var cell = document.createElement("div");
    cell.className = "omnia-sw-cell omnia-sw-op--" + row.op;
    cell.title = row.tip || "";
    cell.setAttribute(
      "aria-label",
      labels.expected + ": " + (row.expected || "—") + ", " + labels.heard + ": " +
        (row.heard || "—") + (row.tip ? " (" + row.tip + ")" : "")
    );
    var top = document.createElement("span");
    top.className = "omnia-sw-exp";
    top.textContent = row.expected || "+";
    var bottom = document.createElement("span");
    bottom.className = "omnia-sw-heard omnia-sw--" + row.band;
    bottom.textContent = row.heard || "—";
    cell.appendChild(top);
    cell.appendChild(bottom);
    if (onSay && row.expected && row.op !== "match") {
      var say = document.createElement("button");
      say.type = "button";
      say.className = "omnia-sw-say";
      say.textContent = "🔊";
      say.title = sayLabel || "";
      say.setAttribute("aria-label", (sayLabel || "") + ": " + row.expected);
      say.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        onSay(row.expected);
      });
      cell.appendChild(say);
    }
    box.appendChild(cell);
  });
  return box;
}
