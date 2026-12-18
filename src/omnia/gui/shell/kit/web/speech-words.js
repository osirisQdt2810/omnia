/**
 * @fileoverview A speech model's words, drawn by how sure it was of each.
 *
 * Shared by the speech-recognition playground (AI settings) and Voice Answer's Pronunciation
 * check (the reviewer), so a word looks and reads the same in both. ES5 and self-contained: the
 * reviewer evaluates it inside a snippet of its own. Every word on screen comes from Python
 * (`core/intelligence/speech/pronunciation/payload.py`): the rows, their tooltips and the `labels`; nothing here is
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
 * The legend, folded into the kit's ⓘ (the settings rows' size and colour): hover or focus shows
 * one sample chip per band, worded with its marking. The host places it (a block's top-right
 * corner, or the end of a line).
 * @param {!Array<!Object>} legend Entries of {band, label}.
 * @param {!Object} labels The fixed words (`legend`, the heading).
 * @return {!Element}
 */
function omniaSpeechLegend(legend, labels) {
  var box = document.createElement("span");
  box.className = "omnia-sw-legend";
  box.tabIndex = 0;
  // Not a button: focus (or hover) opens it, there is nothing to press.
  box.setAttribute("role", "note");
  box.setAttribute("aria-label", labels.legend || "");
  var icon = document.createElement("span");
  icon.className = "omnia-sw-legend-icon";
  icon.textContent = "ⓘ";
  box.appendChild(icon);
  var tip = document.createElement("span");
  tip.className = "omnia-sw-legend-tip";
  tip.setAttribute("role", "tooltip");
  var head = document.createElement("span");
  head.className = "omnia-sw-legend-head";
  head.textContent = labels.legend || "";
  tip.appendChild(head);
  (legend || []).forEach(function (item) {
    var chip = document.createElement("span");
    chip.className = "omnia-sw-word omnia-sw--" + item.band;
    chip.textContent = item.label;
    tip.appendChild(chip);
  });
  box.appendChild(tip);
  return box;
}

/**
 * The expected words over what was heard, one chip per step of the alignment, in a grid whose
 * columns line up (every chip as tall as the tallest of its row).
 * @param {!Array<!Object>} rows Entries of {op, expected, heard, band, tip, percent}.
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
    cell.setAttribute(
      "aria-label",
      labels.expected + ": " + (row.expected || "—") + ", " + labels.heard + ": " +
        (row.heard || "—") + (row.tip ? " (" + row.tip + ")" : "")
    );
    // The answer's word on top; under it, the word the model heard instead, "not heard", or,
    // for a word said beyond the answer, that word (a line in every chip, so a row lines up).
    // The word's line: the word, and its 🔊 beside it when it went differently.
    var head = document.createElement("div");
    head.className = "omnia-sw-top";
    cell.appendChild(head);
    var top = document.createElement("span");
    top.className = "omnia-sw-exp";
    var extra = row.op === "extra";
    top.textContent = extra ? labels.extra || "+" : row.expected;
    top.title = top.textContent;
    head.appendChild(top);
    // Under a word heard right: how sure the model was of it ("97%").
    var under = row.op === "match" && row.percent !== null && row.percent !== undefined ?
      row.percent + "%" : "";
    if (row.op === "sub") {
      under = (labels.heard_as || "{word}").replace("{word}", function () {
        return row.heard || "";
      });
    } else if (row.op === "miss") {
      under = labels.missing || "—";
    } else if (row.op === "extra") {
      under = row.heard || "";
    }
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
      head.appendChild(say);
    }
    var bottom = document.createElement("span");
    bottom.className = "omnia-sw-heard omnia-sw--" + row.band;
    bottom.textContent = under;
    bottom.title = row.tip || under;
    cell.appendChild(bottom);
    box.appendChild(cell);
  });
  return box;
}
