/* ----- one line after another ----- */
/* waiting: the line at work has been heard and waits for its words, as Omnia knows it; finished: the
   result stands on the front, where nothing can turn the card; turn: what a timer was set for. */
var turn = 0, timers = [], hearing = "", waiting = false, finished = false, since = 0, ended = false;
function later(ms, run) {
  var mine = turn;
  timers.push(setTimeout(function () { if (live && mine === turn) run(); }, ms));
}
/* Nothing is timed, heard or waited for any more. */
function quiet() {
  turn += 1;
  timers.forEach(clearTimeout);
  timers = [];
  steps.left(null);
  hearing = "";
  wroteAt = 0;
  if (waiting) tell("away", {index: at});
  waiting = false;
}
/* The next line that is open, after line i and then from the top. */
function after(i) {
  var rest = open();
  return rest.filter(function (n) { return n > i; })[0] !== undefined ? rest.filter(function (n) { return n > i; })[0] : rest[0];
}
function go(i, silent) {
  if (!lines[i]) return;
  stopPlaying();
  quiet();
  if (spot >= 0 && SET.check === "line") mark(at, spot).text = field.value.trim();
  at = state.at = i;
  message = "";
  wrong = viet = sure = whole = false;
  spot = state.done[i] ? -1 : firstWaiting(i);
  field.value = spot >= 0 ? mark(i, spot).text : "";
  save();
  tell("away", {index: i});
  drawAll();
  if (!silent) playLine();
  focusBox();
}
/* A part of the tape, a letter or a loudspeaker. */
function pressLine(i) {
  if (BACK || finished) {
    at = i;
    drawStrip();
    drawFoot();
    playLine();
  } else if (i === at) playLine();
  else go(i);
  focusBox();
}
function step(by) { if (lines[at + by]) pressLine(at + by); }
/* The line has played to its end. */
function heard() {
  beat();
  if (BACK || finished) return;
  if (state.done[at]) {   /* heard once more: on as before */
    if (SET.next && open().length && !(steps.omnia && (steps.voice || steps.auto))) later(CFG.NEXT_MS, next);
    return;
  }
  waiting = true;
  since = since || Date.now();
  if (!wroteAt) asked();
}
/* Whoever is on goes on: Voice hears the line, Auto counts, or the learner writes in their own time. */
function asked() {
  if (steps.omnia) tell("ask", {index: at, typed: !!(field.value || state.marks[at].some(function (m) { return !m.given && (m.ok || m.text); }))});
  else steps.count(CFG.ASK_SECONDS, function () { reveal(at, true); });
}
/* Line i is over, however it was. */
function finish(i, expired) {
  var count = tally(i), ms = since ? Date.now() - since : 0;
  timers.forEach(clearTimeout);
  timers = [];
  turn += 1;
  steps.left(null);
  state.done[i] = true;
  spot = -1;
  since = wroteAt = 0;
  waiting = false;
  message = hearing = "";
  wrong = viet = false;
  field.value = "";
  save();
  stopPlaying();
  tell("answer", {index: i, text: written(i), option: null, right: count.share === 1, got: count.own, elapsed_ms: ms, expired: !!expired});
  shown(i);
}
/* What the learner made of line i, for whoever helps them with it. */
function written(i) {
  return lines[i].words.map(function (w, n) { return mark(i, n).ok ? w.text : "\u2026"; }).join(" ");
}
/* A line is done and on screen: Omnia goes on in its own time, else the page does. */
function shown(i) {
  drawAll(i);
  tell("shown", {index: i});
  if (steps.omnia && (steps.voice || steps.auto)) return;
  if (!steps.omnia && steps.auto) { steps.count(CFG.ANSWER_SECONDS, next); return; }
  if (SET.next && open().length) later(CFG.NEXT_MS, next);
}
/* On to the next open line; after the last one the card turns over, unless something is asked. */
function next() {
  if (open().length) go(after(at));
  else if (!asking()) theEnd();
}
function pick(i) {
  state.picked = i;
  save();
  theEnd();
}
/* The big button at the bottom. */
function pressMain() {
  if (BACK || finished) { nextCard(); return; }
  if (over()) { theEnd(); return; }
  if (!sure) { sure = true; drawFoot(); return; }
  lines.forEach(function (_, i) {
    if (state.done[i]) return;
    state.marks[i].forEach(function (m) { if (waits(m)) m.ok = false; });
    state.done[i] = true;
    var count = tally(i);
    tell("answer", {index: i, text: written(i), option: null, right: count.share === 1, got: count.own, elapsed_ms: 0, expired: false});
  });
  sure = false;
  theEnd();
}
/* The tape is over: to the back; on a phone the result stands here, and the learner turns the card. */
function theEnd() {
  if (ended) return;
  stopPlaying();
  quiet();
  save();
  if (!LIVE) {
    finished = true;
    drawAll();
    set.scrollTop = root.querySelector(".dn-scroll").scrollTop = 0;
    return;
  }
  ended = true;
  if (!steps.omnia) { pycmd("ans"); return; }
  tell("finish", {}, function (r) {
    state.grade = r && r.card && r.card.grade || "";
    save();
    if (live) pycmd("ans");
  });
}
function drawAll(just) {
  lines.forEach(function (_, i) { drawRow(i, i === just); });
  drawStrip();
  drawKeys();
  drawScore();
  drawNotes();
  drawFoot();
  drawPlant();
  place();
  follow();
}
/* Voice or Auto was pressed: the line is timed or heard from now, or no more. */
function switched() {
  if (BACK || finished) return;
  if (state.done[at]) shown(at);
  else if (steps.voice || steps.auto) {
    if (waiting && !steps.omnia) asked();
    else if (!waiting && !clip.on()) playLine();
  }
}
