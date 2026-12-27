/* ----- Shadowing: the line, how it is said, and the learner's turn ----- */
var showIpa = setting("shadow", "ipa", CFG.IPA) !== false, turnBar = null;
function drawSaying(row, i, m) {
  var box = row.box, line = lines[i];
  drawSaid(row, i, m);
  drawVi(box, line);
  status = el(box, "div", "mv-say");
  status.setAttribute("aria-live", "polite");
  if (m && m.right === false) el(box, "div", "mv-given", givenText(m));
  var turn = el(box, "div", "mv-turn");
  turnBar = el(turn, "div", "mv-turn-on");
  drawNext(el(box, "div", "mv-acts mv-end"));
  tellState();
  turn.classList.toggle("mv-hide", !own);
}
/* The line in large letters, how each word is said under it. */
function drawSaid(row, i, m) {
  var line = lines[i], large = el(row.box, "div", "mv-said-line");
  line.words.forEach(function (word, n) {
    var one = el(large, "span", "mv-word"), ok = okAt(line, m, "shadow", n);
    if (typeof ok === "boolean") one.classList.add(ok ? "mv-right" : "mv-wrong");
    el(one, "b", "", word);
    if (showIpa && line.ipa) el(one, "i", "", line.ipa[n] || "\u00a0");
    row.words.push(one);
  });
}
