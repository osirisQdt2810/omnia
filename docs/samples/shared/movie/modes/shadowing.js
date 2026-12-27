/* ----- Shadowing: the line, how it is said, and the learner's turn ----- */
var showIpa = setting("shadow", "ipa", CFG.IPA) !== false, turnBar = null;
function drawSaying(row, i, m) {
  var box = row.box, line = lines[i];
  if (m && m.how && !rec) { drawTake(row, i, m); return; }
  drawSaid(row, i, rec ? null : m);
  drawVi(box, line);
  if (RECORDS && (rec || !m)) { drawRecord(box); tellState(); return; }
  if (!m && !RECORDS) el(box, "p", "mv-note", LIVE && facts && given.shadow
    ? "To record your line, turn on Voice Answer in Omnia." : LIVE ? "" : "Say the line in the pause. Recording it needs Omnia, on a computer.");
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
    var slip = m && slipped(m.how, n);
    if (slip && ok !== false) { one.classList.remove("mv-right"); one.classList.add("mv-slip"); };
    if (showIpa && line.ipa) el(one, "i", "", slip ? slip[1] + " \u2192 " + (slip[2] || "not heard") : line.ipa[n] || "\u00a0");
    row.words.push(one);
  });
}
