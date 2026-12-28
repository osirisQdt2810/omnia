/* ----- Quiz: what the scene means, one question at a time ----- */
/* A question is a step for Omnia, as a line is: Voice Answer hears "B", Auto Flip times it. Shown on
   the back, and counted there only when the learner wants it to be. */
var LETTERS = "ABCD", QUIZ = readQuiz(), done = false;
state.quiz = state.quiz || QUIZ.map(function () { return {}; });
TASKS.quiz = QUIZ.length ? "Watch the scene, then answer." : "";
var qi = Math.max(0, QUIZ.findIndex(function (_, n) { return !state.quiz[n].checked; }));
/* The Quiz field: "0:04.6 | question | right | wrong | wrong | wrong | why" a row, the right answer
   first; the card mixes them, the same way each time. An answer is in a line: no lines, no questions. */
function readQuiz() {
  if (!lines.length) return [];
  return rows("quiz").map(parts).filter(function (p) {
    return p.length >= 6 && p.slice(0, 6).every(Boolean) && p.slice(2, 6).filter(function (a, n, all) { return all.indexOf(a) === n; }).length === 4;
  }).slice(0, Number(setting("quiz", "count", CFG.QUIZ)) || CFG.QUIZ).map(function (p) {
    var at_ = seconds(p[0]), order = p.slice(2, 6).map(function (a) { return {text: a, key: chance(note.id + p[1] + a)}; });
    return {line: Math.max(0, lines.findIndex(function (l) { return Math.abs(l.start - at_) < 0.06; })), asks: p[1], right: p[2], why: p.slice(6).join(" "),
      options: order.sort(function (a, b) { return a.key - b.key; }).map(function (o) { return o.text; })};
  });
}
function quizIdeas() {
  return QUIZ.map(function (q, n) { return {label: "Question " + (n + 1), answer: q.right, options: q.options, context: q.asks}; });
}
/* The Quiz is opened: the scene plays once in a showing, then its question is asked. */
function openQuiz() {
  done = QUIZ.length > 0 && state.quiz.every(function (q) { return q.checked; });
  light(at);
  if (!QUIZ.length || done) return;
  if (state.quiz[qi].checked) { phase = "shown"; return; }
  if (state.watched) askQuestion();
  else playFrom(0);
}
function sceneWatched() {
  state.watched = true;
  if (!phase && !done && QUIZ.length) askQuestion();
}
function askQuestion() {
  phase = "ask";
  since = Date.now();
  if (steps.omnia) tell("ask", {index: qi});
  else countDown(CFG.ASK_SECONDS);
}
function pickAnswer(n) {
  var q = state.quiz[qi];
  if (done || q.checked) return;
  q.pick = n;
  if (!phase) { clip.halt(); state.watched = true; askQuestion(); }
  drawQuiz();
}
function hintQuestion() {
  state.quiz[qi].hint = true;
  drawQuiz();
  list.scrollTop = list.scrollHeight;
  playAnswer(QUIZ[qi].line);
}
/* The line that holds the answer; nobody listens over it. */
function playAnswer(i) {
  tell("away", {index: qi});
  playLine(i, function () { if (mode === "quiz" && phase === "ask") askQuestion(); });
  light(i);
}
/* ``told``: who heard it says what was picked and whether it was right. */
function checkQuestion(expired, told) {
  var q = state.quiz[qi], asks = QUIZ[qi], ms = phase === "ask" ? Date.now() - since : 0;
  if (done || q.checked) return;
  if (told) q.pick = told.option === null || told.option === undefined ? asks.options.indexOf(told.heard) : told.option;
  q.checked = true;
  q.right = asks.options[q.pick] === asks.right;
  save();
  if (!told) {
    var picked = asks.options[q.pick];
    tell("answer", {index: qi, text: picked || "", option: picked ? q.pick : null, right: q.right, elapsed_ms: ms, expired: !!expired});
  }
  leave();
  clip.halt();
  phase = "shown";
  since = Date.now();
  tell("shown", {index: qi});
  drawModes();
  drawQuiz();
  list.scrollTop = list.scrollHeight;   /* why, in sight on a phone */
  countDown(CFG.ANSWER_SECONDS);
}
function nextQuestion() {
  leave();
  clip.halt();
  if (qi + 1 < QUIZ.length) {
    qi += 1;
    drawQuiz();
    askQuestion();
    return;
  }
  done = true;
  drawQuiz();
  if (steps.auto) later(6000, finish);
}
/* Enter: Check once something is picked, then on. */
function pressQuiz() {
  if (done) finish();
  else if (state.quiz[qi] && state.quiz[qi].checked) nextQuestion();
  else if (state.quiz[qi] && state.quiz[qi].pick >= 0) checkQuestion(false);
}
function keyQuiz(name) {
  var n = "abcd1234".indexOf(String(name).toLowerCase());
  if (name.length !== 1 || n < 0 || !QUIZ.length) return false;
  pickAnswer(n % 4);
  return true;
}
/* What Omnia says while the Quiz is on. */
function hearQuiz(d) {
  if (d.index !== qi && d.index !== null) return;
  if (d.type === "mark") checkQuestion(false, d);
  else if (d.type === "expire") checkQuestion(true);
  else if (d.type === "next") later(Math.max(0, LOOK - (Date.now() - since)), nextQuestion);
}
/* ----- drawn ----- */
function drawQuiz() {
  empty(list);
  drawn = [];
  var box = el(list, "div", "mv-quiz");
  if (!QUIZ.length) {
    el(box, "h2", "", "No questions yet");
    el(box, "p", "", lines.length ? "Omnia writes them, on a computer: Samples, Movie Listening, Complete older scenes." : NO_LINES);
    return;
  }
  var bar = el(box, "div", "mv-steps"), now = state.quiz[qi], asks = QUIZ[qi];
  el(bar, "span", "", done ? "Finished" : "Question " + (qi + 1) + " of " + QUIZ.length);
  state.quiz.forEach(function (q, n) {
    el(bar, "i", q.checked ? q.right ? "mv-ok" : "mv-no" : n === qi && !done ? "mv-on" : "");
  });
  if (done) { drawQuizDone(box); return; }
  el(box, "h2", "", asks.asks);
  var options = el(box, "div", "mv-opts");
  asks.options.forEach(function (text, n) { drawOption(options, now, text, n, text === asks.right); });
  if (now.hint || now.checked) {
    var hint = el(box, "div", "mv-hint");
    el(hint, "small", "", now.checked ? "Why" : "The answer is in this line");
    el(hint, "div", "", now.checked ? asks.why : "\u201c" + lines[asks.line].en + "\u201d");
    icon(button(hint, "mv-link", "Play it, " + stamp(lines[asks.line].start), function () { playAnswer(asks.line); }), "play", true);
  }
  var acts = el(box, "div", "mv-acts");
  if (!now.checked && setting("quiz", "hint", true)) {
    var bulb = button(acts, "mv-go mv-quiet", "Hint", hintQuestion);
    bulb.disabled = !!now.hint;
    icon(bulb, "bulb", true);
  }
  main = button(acts, "mv-go mv-wide", now.checked ? qi + 1 < QUIZ.length ? "Next question" : "See result" : "Check", pressQuiz);
  if (now.checked) icon(main, "go");
  else main.disabled = !(now.pick >= 0);
}
function drawOption(box, now, text, n, right) {
  var mine = now.pick === n, cls = !now.checked ? "" : right ? " mv-ok" : mine ? " mv-no" : " mv-off";
  var b = button(box, "mv-opt" + cls, "", function () { pickAnswer(n); });
  el(b, "kbd", "", LETTERS[n]);
  el(b, "span", "", text);
  el(b, "em", "", !now.checked ? "" : right ? "Right" : mine ? "Your answer" : "");
  b.setAttribute("aria-pressed", String(!now.checked && mine));
  b.disabled = !!now.checked;
}
function drawQuizDone(box) {
  var r = quizResult(), helped = state.quiz.filter(function (q) { return q.right && q.hint; }).length;
  el(box, "h2", "", r.right + " of " + r.all + " right" + (helped ? ", " + helped + " with a hint" : ""));
  el(box, "p", "", r.right === r.all ? "You followed what they meant, not only what they said."
    : "Play the lines below again. The answer is in how they say it.");
  var all = el(box, "ol");
  QUIZ.forEach(function (q, n) {
    var one = el(all, "li");
    el(one, "b", "", q.asks);
    el(one, "span", "", (state.quiz[n].right ? "\u2713 " : "\u2717 ") + q.right);
    icon(button(one, "mv-link", stamp(lines[q.line].start), function () { playOnce(q.line); }, "Play the line"), "play", true);
  });
  var acts = el(box, "div", "mv-acts");
  if (featureOn("chat")) icon(button(acts, "mv-go mv-quiet", "Talk about it", function () { open("chat"); }), "chat", true);
  main = button(acts, "mv-go mv-wide", "See result", finish);
  icon(main, "go");
}
/* As an exercise's result, in questions. */
function quizResult() {
  var checked = state.quiz.filter(function (q) { return q.checked; }), right = checked.filter(function (q) { return q.right; }).length;
  return {name: "quiz", title: "Quiz", finished: checked.length === QUIZ.length, done: checked.length, of: QUIZ.length,
    right: right, all: QUIZ.length, share: QUIZ.length ? right / QUIZ.length : 0, shown: setting("quiz", "counts", "shown") !== "same"};
}
