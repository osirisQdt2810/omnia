/* ----- what Omnia says ----- */
/* Something is read over the card, or no more: the film waits meanwhile. */
var waited = false, unread = false, waiting = false;
function wait(on) {
  if (on === waiting) return;
  waiting = on;
  if (on) { unread = hold(); waited = clip.on(); clip.halt(); return; }
  if (unread) opened();
  else if (waited) start();
  waited = unread = false;
}
/* Omnia goes on, once the learner has had a look: at a line said, at how it went. */
function goOn() {
  var m = mark(at);
  if (m.waits) { m.onward = true; return; }   /* being measured: heardTake goes on with it */
  later(Math.max(0, phase === "shown" ? (m.how ? LOOK_RESULT : LOOK) - (Date.now() - since) : 0), next);
}
steps.hear(function (d) {
  var here = ASKING[mode] && d.index === place(at);
  if (BACK) return;
  if (mode === "quiz" && /^(mark|expire|next)$/.test(d.type)) { hearQuiz(d); return; }
  if (d.type === "listening" || d.type === "again") {
    if (here && !phase) { clip.halt(); clip.drop(); phase = "ask"; since = Date.now(); }
    hearing = here && d.type === "listening";
    saidAgain = here && d.type === "again";
    tellState();
  } else if (d.type === "deaf") {
    if (here) hearing = saidAgain = false;
    tellState();
  } else if (d.type === "mark" && d.exercise && d.exercise !== mode) {
    return;   /* of a mode just left: Omnia keeps it, and says it again there */
  } else if (d.type === "mark" && asked[d.index] !== undefined && !mark(asked[d.index])) {
    take(asked[d.index], d.heard, !!d.right, true);
    if (here) { leave(); clip.halt(); }
    drawRow(asked[d.index]);
    if (here) { centre(); show(); }
  } else if (d.type === "tick") {
    drawLeft(phase && d.seconds > 0 ? d.seconds : null);
  } else if (d.type === "expire") {
    if (phase === "over" && d.index === null) finish();
    else if (here && !mark(at)) answer(written(), true);
  } else if (d.type === "next") {
    if (here && mark(at)) goOn();
  } else if (d.type === "pause") {
    wait(!!d.on);
  } else if (d.type === "enter") press();
});
