/* ----- the guide: how to study with this card, its keys, and the way to its settings ----- */
var reading = null;
var STUDY = [["What it trains", ["Catching the words that carry the meaning, and the little ones beside them: a, on, has been, -s, -ed."]],
  ["How to do it", ["Look at the picture first, and name what you see in English.", "Hear the line once to its end, then write.", "After it, read the marked phrase aloud."]],
  ["If you miss a word", ["Play the line again, slower. Ask for a hint only then."]],
  ["Away from the card", ["Describe a photo on your phone in four sentences of this kind."]],
  ["Ready to go on", ["You write every line at 1\u00d7 after two plays."]]];
function study() {
  if (reading) return;
  var word = SET.check === "line";
  reading = el(root, "div", "dn-sheet");
  reading.addEventListener("click", function (ev) { if (ev.target === reading) closeStudy(); });
  var page = el(reading, "div", "dn-pop dn-guide"), close;
  page.setAttribute("role", "dialog");
  page.setAttribute("aria-label", "How to study this card");
  close = button(page, "dn-close", "", closeStudy, "Close");
  icon(close, "close");
  el(page, "h2", "", "How to study this card");
  STUDY.forEach(function (part) {
    el(page, "h3", "", part[0]);
    var list = el(page, "ul");
    part[1].forEach(function (text) { el(list, "li", "", text); });
  });
  el(page, "h3", "", "Keys");
  var keys = el(page, "dl");
  [["Space", word ? "next box; in an empty box, plays the line again" : "check the word; in an empty box, plays the line again"], ["\u2191", "play the line again"], ["\u2190", "back " + SET.back + " s, in an empty box"], ["\u2193", "skip the line"], ["?", "hint"],
    ["Enter", word ? "check the line; at the end, go on" : "check the word; at the end, go on"]].forEach(function (key) {
    el(el(keys, "dt"), "kbd", "", key[0]);
    el(keys, "dd", "", key[1]);
  });
  if (LIVE && window.omniaDictation) button(el(page, "div", "dn-two"), "dn-button", "Open the settings", function () {
    closeStudy();
    steps.to("tape_notebook", "settings", {});
  });
  tell("reading", {on: true});
  wait(true);
  if (LIVE && close.focus) close.focus();
}
function closeStudy() {
  if (!reading) return;
  root.removeChild(reading);
  reading = null;
  tell("reading", {on: false});
  wait(false);
  focusBox();
}
