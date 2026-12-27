/* ----- Omnia: a line is a step (steps.js), and this is what a line is asked as ----- */
var steps = SampleSteps({auto: "dictation.auto", switched: drawSwitched, left: drawLeft, begun: begunOmnia,
  idle: function () { return !!reading || !!wroteAt && Date.now() - wroteAt < CFG.WRITING_MS; }});
function tell(op, data, reply) { if (!BACK) steps.tell(op, data, reply); }
/* The whole line is said; the words that stand there already do not count. */
function idea(i) {
  var line = lines[i];
  return {label: line.name, answer: line.words.map(function (w) { return w.text; }).join(" "), words: true, loose: true, of: boxes(i).length,
    context: line.words.map(function (w, n) { return mark(i, n).given ? w.text : "___"; }).join(" ")};
}
function begin() {
  if (!lines.length) return;
  steps.begin({ideas: lines.map(function (_, i) { return idea(i); })}, function (r) {
    if (BACK) return false;
    var again = (r.marks || []).filter(function (m) { return lines[m.index] && !state.done[m.index]; });
    again.forEach(function (m) { said(m.index, m.heard); });   /* drawn again in the same showing */
    if (again.length && state.done[at] && open().length) go(after(at), true);
    else if (again.length) drawAll();
    return true;
  });
}
function begunOmnia() {
  if (waiting) asked();
  else if (lines[at] && !state.done[at]) tell("away", {index: at});
  /* A line written before Omnia answered; one it knows already is refused. */
  lines.forEach(function (_, i) {
    if (state.done[i]) tell("answer", {index: i, text: written(i), option: null, right: tally(i).share === 1, got: tally(i).own, elapsed_ms: 0, expired: false});
  });
}
/* Line i was said: the words heard are written in, the others are missed. */
function said(i, text) {
  var ok = SampleWords.compare(lines[i].words.map(function (w) { return w.text; }), text || "").ok;
  state.marks[i].forEach(function (m, n) { if (waits(m)) m.ok = !!ok[n]; });
  state.done[i] = true;
  save();
}
/* Something is read over the card, or no more: the tape waits meanwhile. */
var held = false, wasPlaying = false;
function wait(on) {
  if (on === held) return;
  held = on;
  if (on) {
    wasPlaying = clip.on();
    clip.halt();
  } else if (wasPlaying) clip.start();
  beat();
}
steps.hear(function (d) {
  if (BACK || finished) return;
  var here = d.index === at && !state.done[at];
  if (/^(listening|again|deaf|speaking|checking)$/.test(d.type)) {
    if (!here) return;
    if (d.type === "listening" || d.type === "again") stopPlaying();
    hearing = d.type === "deaf" ? "" : d.type === "again" ? "again" : d.type === "checking" ? "check" : "hear";
    drawTools();
  } else if (d.type === "mark") {
    if (!lines[d.index] || state.done[d.index]) return;
    said(d.index, d.heard);
    tell("count", {index: d.index, got: tally(d.index).own});
    if (d.index !== at) { drawAll(); return; }
    waiting = false;
    spot = -1;
    since = wroteAt = 0;
    message = hearing = field.value = "";
    shown(d.index);
  } else if (d.type === "tick") drawLeft(d.seconds > 0 ? d.seconds : null);
  else if (d.type === "expire") { if (here) reveal(at, true); }
  else if (d.type === "next") { if (d.index === at && state.done[at]) next(); }
  else if (d.type === "pause") wait(!!d.on);
  else if (d.type === "enter") pressEnter();
});
