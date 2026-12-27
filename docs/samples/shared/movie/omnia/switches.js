/* ----- Voice and Auto: Voice Answer and Auto Flip on this card ----- */
var buttons = {};
function drawSwitches() {
  var box = $("mv-switches");
  empty(box);
  [["voice", "Voice", "Voice Answer on this card"], ["auto", "Auto", "Auto Flip on this card"]].forEach(function (s) {
    buttons[s[0]] = button(box, "mv-switch", s[1], function () { steps.turn(s[0], turned); });
    buttons[s[0]].title = s[2];
  });
  buttons.left = el(buttons.auto, "span", "mv-left");
  steps.alone();
}
function drawSwitched() {
  if (!buttons.voice) return;
  buttons.voice.setAttribute("aria-pressed", String(steps.voice));
  buttons.auto.setAttribute("aria-pressed", String(steps.auto));
  buttons.voice.classList.toggle("mv-hide", !steps.omnia);
}
/* The seconds left, in the Auto switch; null: none are counted. */
function drawLeft(n) { if (buttons.left) buttons.left.textContent = n === null ? "" : n + " s"; }
/* A switch was pressed: the line on screen is timed, or heard, from now, or no more. */
function turned() {
  if (!steps.omnia) {
    if (phase === "over") timeOver();
    else if (phase) countDown(phase === "shown" ? CFG.ANSWER_SECONDS : CFG.ASK_SECONDS);
    return;
  }
  if (phase !== "ask") return;
  if (mode === "quiz") { askQuestion(); return; }
  if (!steps.voice && !steps.auto) { ownTurn(); return; }
  timers.forEach(clearTimeout);   /* theirs now: the page's own pause ends */
  own = false;
  if (turnBar) turnBar.parentNode.classList.add("mv-hide");
  tellState();
}
/* With no Omnia the page counts for itself: a line's answer, then the next line. */
function countDown(n) {
  steps.left(null);
  if (mode === "shadow") return;
  steps.count(n, function () {
    if (phase === "over") finish();
    else if (mode === "quiz") hearQuiz({type: phase === "ask" ? "expire" : "next", index: qi});
    else if (phase === "ask") answer(written(), true);
    else if (phase) next();
  });
}
