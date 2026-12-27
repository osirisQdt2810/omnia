/* ----- the modes, and the buttons under the lines ----- */
function drawModes() {
  var box = $("mv-modes");
  empty(box);
  $("mv-task").textContent = TASKS[mode] || "";
  root.classList.toggle("mv-asking", !!ASKING[mode]);
  $("mv-bar").classList.toggle("mv-hide", !!ASKING[mode]);   /* the panel has its own */
  if (BACK) return;
  MODES.forEach(function (m) {
    var b = button(box, "mv-mode", m[1], function () { open(m[0]); });
    icon(b, m[0], true);
    b.setAttribute("data-mode", m[0]);
    b.setAttribute("aria-pressed", String(m[0] === mode));
    if (m[0] === mode) box.scrollLeft = (b.offsetLeft || 0) - (box.clientWidth - b.offsetWidth) / 2;
  });
}
function open(name) {
  settle();
  hushMine();
  leave();
  clip.halt();
  held = -1;
  mode = name;
  remember("mode", mode);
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
