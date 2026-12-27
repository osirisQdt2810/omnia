/* ----- one line after another ----- */
/* phase: "" while a line plays, "ask" once it waits for its answer, "shown" with its answer, "over"
   once a scene that asked nothing has played to its end. */
var phase = "", turn = 0, timers = [], since = 0, hearing = false, saidAgain = false, pressed = 0, own = false, ended = false, closing = false;
function later(ms, run) {
  var mine = turn;
  timers.push(setTimeout(function () { if (live && mine === turn) run(); }, ms));
}
/* Off the line on screen: its clocks, and Omnia's microphone and timer. */
function leave() {
  hold();
  closeMenu();
  closeLook();
  if (phase === "over") {
    tell("away");
    if (!LIVE) empty($("mv-score"));
  }
  closing = false;
  turn += 1;
  timers.forEach(clearTimeout);
  timers = [];
  steps.left(null);
  clip.drop();
  clip.repeat(0);
  clip.hold(null);
  hearing = saidAgain = own = false;
  phase = "";
}
/* Go to line i and play it: the film goes on from there, or stops for the line's answer. */
function go(i) {
  if (!lines[i]) return;
  var before = at;
  if (i !== at) settle();
  else dropRecording();
  hushMine();
  leave();
  if (BACK || !ASKING[mode]) {
    playFrom(lines[i].start);
    light(i);
    return;
  }
  if (i !== at) { typed = []; told = false; skip = -1; }
  at = i;
  if (before !== i) drawRow(before);
  drawRow(i);
  if (active === i) centre();
  else light(i);
  if (place(i) >= 0) tell("away", {index: place(i)});
  askLine();
  playLine(i, played);
  focus();
}
function played() {
  if (place(at) < 0) {   /* nothing to ask in it: the film goes on */
    if (left().length) next();
    else if (closing) toTheEnd();
  } else if (mark(at)) show();
  else {
    phase = "ask";
    since = Date.now();
    tellState();
    focus();
    if (steps.omnia) ask();
    else { countDown(CFG.ASK_SECONDS); ownTurn(); }
  }
}
function ask() {
  tell("ask", phase === "over" ? {} : {index: place(at)}, function (r) {
    if (live && phase === "ask" && (!r || !r.by)) ownTurn();
  });
}
/* Listen first or Subtitles has played to its end: with Auto on the card turns over in time. */
function sceneOver() {
  phase = "over";
  if (steps.omnia) ask();
  else timeOver();
}
/* Auto by the page itself; a phone's page cannot turn the card, so it says how to grade it. */
function timeOver() {
  if (LIVE) countDown(CFG.ASK_SECONDS);
  else if (steps.auto) drawScore();
}
function show() {
  phase = "shown";
  since = Date.now();
  tellState();
  tell("shown", {index: place(at)});
  if (!steps.omnia) countDown(CFG.ANSWER_SECONDS);
}
/* Shadowing with nobody listening or counting: a pause as long as the line asks for. */
function ownTurn() {
  if (mode !== "shadow" || own || phase !== "ask" || RECORDS) return;
  var line = lines[at], ms = Math.max(CFG.REPEAT_LEAST_MS, (line.end - line.start) * CFG.REPEAT_SHARE * 1000);
  own = true;
  tellState();
  if (turnBar) {
    turnBar.parentNode.classList.remove("mv-hide");
    turnBar.style.transition = "none";
    turnBar.style.width = "0";
    void turnBar.offsetWidth;
    turnBar.style.transition = "width " + ms + "ms linear";
    turnBar.style.width = "100%";
  }
  later(ms, pass);
}
/* A line said with nobody to judge it: done, neither right nor wrong. */
function pass() {
  state.marks.shadow[at] = {text: "", ok: null, right: null, said: false};
  save();
  if (left().length) next();
  else { leave(); drawRow(at); }
}
/* The next line that waits, in film order, then those skipped; after the last one, the result. */
function next() {
  var rest = left(), i = at + 1;
  if (!rest.length) { toTheEnd(); return; }
  while (i < lines.length && place(i) >= 0 && mark(i)) i++;
  go(i < lines.length ? i : rest[0]);
}
/* Every line is answered: what is left of the scene still plays, then the card turns over. */
function toTheEnd() {
  var i = at + 1;
  if (i >= lines.length || lines.some(function (_, n) { return n >= i && place(n) >= 0; })) { finish(); return; }
  go(i);
  closing = true;
}
function finish() {
  settle();
  leave();
  clip.halt();
  save();
  if (ended && LIVE) return;
  ended = true;
  if (LIVE) pycmd("ans");
  else drawScore();
}
