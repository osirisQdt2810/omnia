/* ----- Omnia: a line is a step (steps.js), and this is what a line is asked as ----- */
var steps = SampleSteps({auto: "movie.auto",
  switched: drawSwitched, left: drawLeft, begun: begun,
  idle: function () { return !!reading; }});
function tell(op, data, reply) { if (!BACK) steps.tell(op, data, reply); }
/* Its words, or the ones it misses, with the rest of it around them. */
function idea(i) {
  var line = lines[i], fill = mode === "fill";
  return {label: "Line " + (i + 1), answer: fill ? missing(line).join(" ") : line.en, loose: true,
    context: fill ? line.words.map(function (w, n) { return line.gaps.indexOf(n) >= 0 ? "___" : w; }).join(" ") : ""};
}
/* What this mode asks, told again at each change of mode; nothing while it only plays. */
function begin() {
  if (BACK) return;
  var here = mode;
  steps.begin({grade: "learner", exercise: mode, ideas: mode === "quiz" ? quizIdeas() : asked.map(idea)}, function (r) {
    if (here !== mode) return false;
    if (mode === "quiz") return true;
    (r.marks || []).forEach(function (m) {   /* drawn again in the same showing */
      var i = asked[m.index];
      if (i !== undefined && !mark(i)) { take(i, m.heard, m.right, true); drawRow(i); }
    });
    return true;
  });
}
function begun() {
  if (mode === "quiz") {
    if (phase === "ask") askQuestion();
    return;
  }
  if (phase === "ask" || phase === "over") ask();
  else if (phase) tell("shown", {index: place(at)});
  else if (place(at) >= 0) tell("away", {index: place(at)});
}
