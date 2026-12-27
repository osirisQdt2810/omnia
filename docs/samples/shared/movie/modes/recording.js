/* ----- Shadowing with Omnia: a line recorded, and how it went ----- */
/* Voice Answer's microphone, through the feature Shadowing (omnia:scene_shadowing). A line may be
   said again until it is left: the last take counts, and the others are gone. */
var RECORDS = !BACK && LIVE && !!facts && !!setting("shadow", "records", false);
var LOOK_RESULT = 4000;   /* how long a result stays when Omnia goes on by itself, in ms */
var WELL = Number(setting("shadow", "well", 0.85)) || 0.85;
/* rec: "", "opening", "listening", "recording", "measuring"; mine: the line whose take can be played. */
var rec = "", failure = "", mine = -1, lights = [];
if (RECORDS && setting("shadow", "measures", true)) TASKS.shadow = "Hear a line, say it, see how close you were.";
function toShadowing(op, data, reply) { steps.to("scene_shadowing", op, data || {}, reply); }
/* The line as it was heard, for its pace: its words' times only where they were measured. */
function asLine(line) {
  return {words: line.words, starts: line.timed ? line.at : [], start: 0, end: line.end - line.start, speed: clip.rate()};
}
function askLine() {
  if (!RECORDS || mode !== "shadow") return;
  if (mine !== at) mine = -1;
  toShadowing("line", {index: place(at), line: asLine(lines[at])});
}
function pressRecord() {
  if (rec === "listening" || rec === "recording") { toShadowing("stop"); return; }
  if (rec || place(at) < 0) return;
  hold();
  leave();
  clip.halt();
  rec = "opening";
  failure = "";
  tell("away", {index: place(at)});
  toShadowing("record", {index: place(at), line: asLine(lines[at])}, function (r) {
    if (rec && (!r || !r.ok)) recordingOver("Voice Answer is off: turn it on in Tools, Omnia.");
  });
  drawAgain();
}
function dropRecording() {
  if (!rec) return;
  if (rec !== "measuring") toShadowing("drop");
  rec = "";
}
function recordingOver(says) {
  rec = "";
  failure = says;
  phase = mark(at) ? "shown" : "ask";
  drawAgain();
  if (phase === "ask" && steps.auto) ask();
}
/* What Omnia says of the take. */
function heardTake(d) {
  if (mode !== "shadow" || d.index !== place(at)) return;
  var m = mark(at);
  if (d.state === "listening" || d.state === "recording") rec = d.state;
  else if (d.state === "measuring") {
    /* Said while Voice Answer listened: its mark is there already, and the measure joins it. */
    if (rec || !m) rec = "measuring";
    else m.waits = true;
    mine = at;
  } else if (d.state === "nothing") { recordingOver("Nothing was heard. Say it again, closer to the microphone."); return; }
  else if (d.state === "failed") {
    recordingOver("Not measured: " + d.error);
    if (m && m.waits) { m.waits = false; if (m.onward) goOn(); }
    return;
  }
  else if (d.state === "kept") { mine = at; keepTake({text: "", ok: null, right: null, how: {}}); return; }
  else if (d.state === "result") {
    var how = d.result, told = m && m.said && !m.own;
    how.rate = clip.rate();
    how.pending = !!d.pending;
    how.noSounds = d.no_sounds || "";
    keepTake({text: how.heard, ok: how.ok, right: told ? m.right : !!d.right, how: how});
    return;
  }
  drawAgain();
}
/* The take's result is the line's, until another take or the next line. */
function keepTake(m) {
  var before = mark(at), first = !!rec, onward = !!before && before.onward;
  m.said = true;
  m.own = !before || !!before.own;
  m.sent = !!before && before.sent !== false;
  state.marks.shadow[at] = m;
  save();
  rec = failure = "";
  drawRow(at);
  if (onward) { since = Date.now(); goOn(); }
  if (!first) return;
  phase = "shown";
  since = Date.now();
  centre();
  if (steps.auto) { sendTake(); show(); }
}
/* Told to Omnia once: when the line is left, or at once while Auto goes on by itself. */
function sendTake() {
  var m = state.marks.shadow[at];
  if (!m || m.sent !== false) return;
  m.sent = true;
  tell("answer", {index: place(at), text: m.text, option: null, right: m.right === true, elapsed_ms: 0, expired: false});
}
/* The line is left: its take stands. */
function settle() {
  dropRecording();
  failure = "";
  var m = mode === "shadow" && state.marks.shadow[at];
  if (!m || !m.how) return;
  sendTake();
  m.done = true;
  save();
}
function weak(m) { return m.how.overall !== undefined && m.how.overall < WELL; }
/* Record, or Stop; the first thing on the panel until the line is said. */
function drawRecord(box) {
  var bar = el(box, "div", "mv-rec"), live = rec === "listening" || rec === "recording", busy = rec === "measuring" || rec === "opening";
  var middle = el(bar, "div", "mv-rec-mid");
  main = button(middle, "mv-mike" + (live ? " mv-live" : busy ? " mv-busy" : ""), "", pressRecord, live ? "Stop" : "Record");
  main.disabled = busy;
  icon(main, live ? "stop" : "mic");
  status = el(middle, "div", "mv-say");
  status.setAttribute("aria-live", "polite");
  if (!live && !busy) icon(button(el(bar, "div", "mv-rec-end"), "mv-link", left().length > 1 || mark(at) ? "Next" : "See result", next), "go");
}
function recordSays() {
  if (rec === "listening") return "Listening: say the line";
  if (rec === "recording") return "Press to stop";
  if (rec) return rec === "measuring" ? "Checking your line\u2026" : "One moment\u2026";
  return failure || (phase === "ask" ? "Your turn: press and say it" : "Record");
}
/* ----- the result ----- */
function drawTake(row, i, m) {
  var box = row.box, how = m.how, two = el(box, "div", "mv-went"), numbers = el(two, "div"), text = el(two, "div");
  if (how.completeness) drawParts(numbers, how);
  else two.classList.add("mv-alone");
  drawSaid({box: text, words: row.words}, i, m);
  drawVi(text, lines[i]);
  if (failure) el(box, "p", "mv-note", failure);
  drawLanes(box, i, how);
  var acts = el(box, "div", "mv-acts"), low = weak(m);
  if (m.done) el(acts, "span", "mv-note mv-wide", "This line is done.");
  else {
    var again = button(acts, "mv-go mv-wide" + (low ? "" : " mv-quiet"), "Record again", pressRecord);
    icon(again, "again", true);
    if (low) main = again;
  }
  var on = drawNext(acts, low && !m.done);
  on.classList.add("mv-wide");
}
function drawOverall(tools, m) {
  if (m.how.overall === undefined) return false;
  var all = el(tools, "span", "mv-all");
  el(el(all, "strong", "", String(Math.round(m.how.overall * 100))), "small", "", "%");
  el(all, "span", "", weak(m) ? "Not there yet" : "Said well");
  return true;
}
function drawParts(box, how) {
  var table = el(box, "div", "mv-parts"), c = how.completeness, s = how.sounds, p = how.pace;
  function part(name, id, share, said) {
    var cls = how.part === id ? " mv-low" : "";
    el(table, "span", "mv-part" + cls, name);
    var meter = el(table, "span", "mv-meter" + cls);
    if (share !== null) el(meter, "i").style.width = Math.round(share * 100) + "%";
    el(table, "span", "mv-part-says", said);
  }
  part("Completeness", "completeness", c.share, c.got + " of " + c.of + (c.of === 1 ? " word" : " words"));
  if (s) part("Sounds", "sounds", s.share, "~" + s.got + " of " + s.of);
  else if (how.pending) part("Sounds", "", null, "checking\u2026");
  else if (how.noSounds) part("Sounds", "", null, "no answer");
  if (p) part("Pace", "pace", p.share, p.pauses.length
    ? p.pauses.length + (p.pauses.length === 1 ? " extra pause" : " extra pauses") : p.mine.toFixed(1) + " s for " + p.theirs.toFixed(1) + " s");
  var fix = el(box, "p", "mv-fix" + (how.part ? "" : " mv-fine"));
  el(fix, "b", "", how.part ? "Improve this first." : "Well said.");
  fix.appendChild(document.createTextNode(" " + how.advice));
}
