/* ----- how it went: shown on the back, or here when there is no back to turn to ----- */
/* An exercise's share right, by words: a line not answered is missed; one that was said with nobody
   to judge it is left out. */
function result(name) {
  var kept = state.marks[name] || {}, done = 0, right = 0, all = 0, of = 0;
  places(name).forEach(function (i) {
    var m = kept[i];
    if (m && !m.ok) return;
    of += 1;
    if (m) done += 1;
    (m ? m.ok : name === "fill" ? lines[i].gaps.map(function () { return false; }) : SampleWords.compare(lines[i].words, "").ok).forEach(function (ok) {
      if (ok !== null) all += 1;
      if (ok) right += 1;
    });
  });
  var finished = places(name).every(function (i) { return kept[i]; });
  return {name: name, title: MODES.filter(function (m) { return m[0] === name; })[0][1], finished: finished, done: done, of: of,
    right: right, all: all, share: all ? right / all : 0};
}
/* What the suggestion follows: the weakest exercise finished, or with none the weakest one started.
   Shadowing has its text on screen, so it counts only when there is no other. */
function weakest(results) {
  var some = results.filter(function (r) { return r.finished; });
  if (!some.length) some = results;
  var hidden = some.filter(function (r) { return r.name !== "shadow"; });
  return (hidden.length ? hidden : some).slice().sort(function (a, b) { return a.share - b.share; })[0];
}
/* From which share right each button is suggested, where Idea by Idea's settings say. */
var shares = {};
/* The share the learner set, 0 too. */
function shareFrom(name, own) { return typeof shares[name] === "number" ? shares[name] : own; }
function drawScore() {
  var box = $("mv-score"), results = ["shadow", "dict", "fill"].map(result).concat(QUIZ.length && MODES.some(function (m) { return m[0] === "quiz"; }) ? [quizResult()] : []), done = results.filter(function (r) { return r.done; });
  empty(box);
  el(box, "h2", "", "How it went");
  if (!done.length) {
    el(box, "p", "mv-none", "No line was checked: grade how well you followed the " + (TALK ? "part." : "scene."));
    return;
  }
  var low = weakest(done.filter(function (r) { return !r.shown; })), good = shareFrom("good", CFG.GOOD_FROM), hard = shareFrom("hard", CFG.HARD_FROM);
  var advice = el(box, "p", "mv-advice", "Suggested button: ");
  if (!low) {
    advice.textContent = "Your questions are shown only: grade how well you followed the " + (TALK ? "part." : "scene.");
    low = {share: 1};
  } else el(advice, "b", "", low.share >= good ? "Good" : low.share >= hard ? "Hard" : "Again");
  if (low.title) el(advice, "span", "", ", from " + low.title + (done.length > 1 ? ", your weakest exercise" : "") + ". You press the button.");
  var table = el(box, "div", "mv-results");
  results.forEach(function (r) { drawResult(table, r, r === low && low.share < good); });
}
function drawResult(table, r, weak) {
  var missed = r.of - r.done, row = el(table, "div", "mv-result" + (r.done ? "" : " mv-none") + (weak ? " mv-low" : ""));
  el(row, "span", "mv-name", r.title);
  el(el(row, "span", "mv-meter"), "i").style.width = (r.done ? Math.round(r.share * 100) : 0) + "%";
  var told = el(row, "span", "mv-told");
  if (!r.done) { told.textContent = "not done"; return; }
  el(told, "b", "", Math.round(r.share * 100) + "%");
  var unit = r.name === "quiz" ? " question" : " word";
  el(told, "span", "", r.right + " of " + r.all + unit + (r.all === 1 ? "" : "s") + (r.name === "quiz" ? r.shown ? ", shown only" : "" : missed ? ", " + missed + (missed > 1 ? " lines" : " line") + " not answered" : ""));
}
