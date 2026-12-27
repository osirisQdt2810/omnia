/* ----- writing: a word is checked when it is finished, or the whole line at Enter ----- */
var message = "", wrong = false, viet = false, sure = false, wroteAt = 0;
function toBox(n) {
  spot = n;
  field.value = n >= 0 ? mark(at, n).text : "";
  drawRow(at);
  place();
  drawFoot();
}
/* Something was typed: a space ends the word, except the one inside "he is" where "he's" is asked. */
function typed() {
  var value = field.value, words = value.trim().split(/\s+/), ends = /\s$/.test(value);
  if (spot < 0) { field.value = ""; return; }
  var word = lines[at].words[spot].text, m = mark(at, spot);
  writes();
  wrong = m.bad = false;
  if (/^\s+$/.test(value)) {
    field.value = "";
    playLine();
    return;
  }
  if (ends && !(words.length === 1 && begun(word, words[0]))) {
    field.value = value.trim();
    check(true);
    return;
  }
  if (ends) message = "Go on: this box holds two words in one.";
  else if (value.length === 1) message = "";
  drawTools();
  if (SET.check === "line") m.text = value.trim();
  grow();
}
/* The learner writes: Omnia's timer and microphone wait until ten seconds after the last letter. */
function writes() {
  var first = !wroteAt;
  wroteAt = Date.now();
  if (hearing) { hearing = ""; drawTools(); }
  if (first && waiting) tell("away", {index: at});
  if (first) rested();
}
function rested() {
  var left = CFG.WRITING_MS - (Date.now() - wroteAt);
  later(Math.max(50, left), function () {
    if (!wroteAt || state.done[at]) return;
    if (Date.now() - wroteAt < CFG.WRITING_MS) { rested(); return; }
    wroteAt = 0;
    if (waiting) asked();
  });
}
/* Space, or Enter, in the box. */
function check(space) {
  var text = field.value.trim(), words = lines[at].words, m = mark(at, spot), next = spot + 1 < words.length && !mark(at, spot + 1).given && waits(mark(at, spot + 1));
  if (SET.check === "line") {
    m.text = text;
    if (space) along(1);
    else checkLine();
    return;
  }
  if (!text) { playLine(); return; }
  if (isVietnamese(words[spot].text, text)) { foreign(); return; }
  viet = false;
  var two = next && !SampleWords.same(words[spot].text, text) && SampleWords.compare([words[spot].text, words[spot + 1].text], text);
  if (two && two.ok[0] && two.ok[1] && !two.extra) right([spot, spot + 1]);
  else if (fits(words[spot].text, text)) right([spot]);
  else {
    m.tries += 1;
    m.bad = wrong = true;
    message = advice(words[spot].text, text, words.slice(spot + 1).filter(function (_, k) { return waits(mark(at, spot + 1 + k)); }).map(function (w) { return w.text; }));
    save();
    m.text = text;
    drawAll();
    m.text = "";
    select();
  }
}
/* The word itself, in any of its forms, and nothing beside it. */
function fits(word, text) {
  var found = SampleWords.compare([word], text);
  return SampleWords.same(word, text) || found.ok[0] && !found.extra;
}
function number(n) { return boxes(at).indexOf(n) + 1; }
function right(places) {
  places.forEach(function (n) { mark(at, n).ok = true; });
  wrong = false;
  message = places.length > 1 ? "Boxes " + number(places[0]) + " and " + number(places[1]) + " are right." : "Box " + number(places[0]) + " is right.";
  fresher = places[0];
  onward();
  fresher = -1;
}
/* To the next blank of the line, with what already stands in it, or the line is done. */
function onward() {
  save();
  var n = firstWaiting(at);
  field.value = n < 0 ? "" : mark(at, n).text;
  if (n < 0) { finish(at); return; }
  spot = n;
  drawAll();
}
/* The keyboard is on Vietnamese: said once, and the word is no try. */
function foreign() {
  viet = true;
  message = "";
  mark(at, spot).text = field.value;
  drawAll();
  if (SET.check !== "line") mark(at, spot).text = "";
  select();
}
/* ----- the whole line at once ----- */
function along(step) {
  if (spot < 0) return;   /* the line is done: no box to leave */
  var n = spot, marks = state.marks[at];
  do n += step; while (marks[n] && !waits(marks[n]));
  if (marks[n]) toBox(n);
  else {
    field.value = mark(at, spot).text;
    if (step > 0) message = "Press Enter to check the line.";
    drawTools();
    grow();
  }
  focusBox();
}
function checkLine() {
  var marks = state.marks[at], words = lines[at].words, first = -1;
  if (marks.every(function (m) { return !waits(m) || !m.text; })) { playLine(); return; }
  marks.forEach(function (m, n) { if (first < 0 && waits(m) && isVietnamese(words[n].text, m.text)) first = n; });
  if (first >= 0) { spot = first; field.value = marks[first].text; foreign(); return; }
  viet = false;
  /* An empty box was not tried yet: Enter may come before the line is full. */
  marks.forEach(function (m, n) {
    if (!waits(m) || !m.text) return;
    if (fits(words[n].text, m.text)) m.ok = true;
    else { m.tries += 1; m.bad = true; }
  });
  save();
  first = firstWaiting(at);
  if (first < 0) { finish(at); return; }
  wrong = marks.some(function (m) { return m.bad; });
  message = boxes(at).filter(function (n) { return marks[n].ok; }).length + " of " + boxes(at).length + " are right. " + (wrong ? "Correct the rest." : "Write the rest.");
  toBox(first);
  select();
}
/* ----- a hint, and giving a line up ----- */
/* First its first letter and how long it is; then the word, which is then not the learner's own. */
function pressHint() {
  if (spot < 0 || SET.hint < 0 || (state.plays[at] || 0) < SET.hint) return;
  var m = mark(at, spot), word = lines[at].words[spot].text;
  wrong = m.bad = false;
  if (!m.hint) {
    var letters = word.replace(/[^0-9A-Za-z\u00c0-\u024f]/g, "").length;
    m.hint = 1;
    m.text = field.value = "";   /* written anew, from its first letter on */
    message = "It starts with \u201c" + word.charAt(0).toLowerCase() + "\u201d and has " + letters + (letters === 1 ? " letter." : " letters.");
    save();
    drawAll();
    return;
  }
  m.ok = false;
  message = "Box " + number(spot) + " was \u201c" + word + "\u201d.";
  onward();
}
/* The line is shown: what was not written in it is missed. ``expired``: its time ran out. */
function reveal(i, expired) {
  state.marks[i].forEach(function (m) { if (waits(m)) m.ok = false; });
  finish(i, expired);
}
/* A line skipped comes back after the others; the second time it is shown. */
function pressSkip() {
  if (BACK || state.done[at]) return;
  var rest = open();
  if (state.skipped[at] || rest.length === 1) { reveal(at); return; }
  state.skipped[at] = true;
  save();
  go(after(at));
}
