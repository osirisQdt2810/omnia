/* ----- the modes, and the buttons under the lines ----- */
function drawModes() {
  var box = $("mv-modes");
  empty(box);
  $("mv-task").textContent = TASKS[mode] || "";
  var asks = !!ASKING[mode] || mode === "quiz";
  root.classList.toggle("mv-asking", asks);
  $("mv-bar").classList.toggle("mv-hide", asks);   /* the panel has its own */
  if (BACK) return;
  MODES.forEach(function (m) {
    var b = button(box, "mv-mode", m[1], function () { open(m[0]); });
    icon(b, m[0], true);
    var far = howFar(m[0]);
    if (far) el(b, "small", "", far);
    b.setAttribute("data-mode", m[0]);
    b.setAttribute("aria-pressed", String(m[0] === mode));
    if (m[0] === mode) box.scrollLeft = (b.offsetLeft || 0) - (box.clientWidth - b.offsetWidth) / 2;
  });
}
/* Beside a mode's name: the lines answered so far, then what they came to. */
function howFar(name) {
  var r = name === "quiz" ? quizResult() : ASKING[name] ? result(name) : null;
  if (!r || !r.done && !Object.keys(state.marks[name] || {}).length) return "";
  if (!r.finished) return (name === "quiz" ? r.done : Object.keys(state.marks[name]).length) + "/" + (name === "quiz" ? r.of : places(name).length);
  return !r.all ? "\u2713" : name === "quiz" ? r.right + "/" + r.all : Math.round(r.share * 100) + "%";
}
function open(name) {
  settle();
  hushMine();
  leaveChat();
  leave();
  clip.halt();
  held = -1;
  mode = name;
  if (mode !== "chat") remember("mode", mode);   /* a new card is seen before it is talked about */
  asked = places(mode);
  typed = [];
  told = false;
  skip = -1;
  var i = at;
  if (ASKING[mode] && left().length) while (place(i) < 0 || mark(i)) i = (i + 1) % lines.length;
  at = i;
  begin();
  drawModes();
  letGo();
  drawList();
  if (mode === "quiz") { openQuiz(); return; }
  if (mode === "chat") { openChat(); return; }
  go(at);
}
function step(by) {
  touched = 0;
  go(Math.max(0, Math.min(lines.length - 1, active + by)));
}
/* R: the line again; held down, over and over until it is let go. */
function repeat() {
  var i = Math.max(0, active);
  touched = 0;
  go(i);
  clip.hold(document.hasFocus && document.hasFocus() ? lines[i] : null);
}
function toggle() {
  if (clip.on()) clip.halt();
  else if (opening) opened();
  else if (phase === "over") { leave(); playFrom(0); }
  else if (ASKING[mode] && !clip.ending()) go(at);
  else start();
}
function viButton(parent) {
  if (!lines.some(function (l) { return l.vi; })) return;
  var vi = button(parent, "mv-tool mv-viet", "VI", function () {
    showVi = !showVi;
    remember("vi", showVi ? "1" : "0");
    var typing = steps.typing();
    vi.setAttribute("aria-pressed", String(showVi));
    lines.forEach(function (_, i) { drawRow(i); });
    if (typing) focus();
    centre();
  }, "Vietnamese");
  vi.setAttribute("aria-pressed", String(showVi));
}
function drawBar() {
  var box = $("mv-bar");
  empty(box);
  icon(button(box, "mv-ctl", "", function () { step(-1); }, "Previous line"), "prev");
  playButton(box, "mv-ctl mv-round");
  icon(button(box, "mv-ctl", "", function () { step(1); }, "Next line"), "next");
  loopButton(box);
  count = el(box, "span", "mv-count");
  rateButton(box);
  viButton(box);
}
