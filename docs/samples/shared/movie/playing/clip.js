/* ----- the clip ----- */
var media = $("mv-media") && $("mv-media").querySelector("video, audio");
/* A podcast has nothing to watch: a wave stands for the picture, filled as far as it was heard. */
var TALK = !!media && media.getAttribute("data-kind") === "podcast", heard = TALK ? wave() : null;
function wave() {
  var d = "", seed = chance(note.id) * 9;
  for (var i = 0; i < 60; i++) {
    var half = 4 + Math.round(24 * Math.abs(Math.sin(i * 1.9 + seed) * Math.sin(i * 0.37 + seed * 3)));
    d += "M" + (5 + i * 10) + " " + (32 - half) + "v" + 2 * half;
  }
  var svg = '<svg viewBox="0 0 600 64" preserveAspectRatio="none" aria-hidden="true"><path d="' + d + '"></path></svg>';
  var box = el($("mv-media"), "div", "mv-wave"), over = el(box, "div", "mv-heard");
  el(box, "div").innerHTML = over.innerHTML = svg;
  box.addEventListener("click", function () { toggle(); });
  return over;
}
if (TALK) TASKS.subs = "Listen and read along.";
/* The film's own speed, on this card: the next one opens as it is set. */
var clip = SampleStretch(media, {tail: CFG.LINE_TAIL_MS / 1000, repeating: drawRepeating,
  blocked: function () { root.classList.add("mv-tap"); }});
clip.rate(Number(setting("player", "speed", CFG.SPEED)) || 1);
var showVi = recall("vi") !== "0", held = -1, frame = 0, active = -1, activeWord = -1, touched = 0, opening = 0;
function trouble(text) {
  $("mv-problem").textContent = text;
  $("mv-problem").classList.toggle("mv-hide", !text);
}
/* The scene waits a moment as the card opens, so its title and situation can be read first. */
function opened() {
  clearTimeout(opening);
  opening = 0;
  if (ASKING[mode]) go(at);
  else if (mode === "quiz") openQuiz();
  else playFrom(0);
}
function hold() {
  if (!opening) return false;
  clearTimeout(opening);
  opening = 0;
  return true;
}
function start() {
  hold();
  clip.start();
}
function playFrom(t) {
  hold();
  held = -1;
  clip.play(t);
}
/* One line, as often as Repeat asks; then done(). It stays the current line after its end. */
function playLine(i, done) {
  hold();
  held = i;
  clip.stretch(lines[i].start, lines[i].end, done);
}
function tick() {
  if (!live) return;
  if (heard && media.duration > 0) heard.style.clipPath = "inset(0 " + (100 - clip.now() / media.duration * 100) + "% 0 0)";
  clip.beat();
  if (!phase && !BACK && !ASKING[mode] && mode !== "chat" && lines.length && media && media.ended) { if (mode === "quiz") sceneWatched(); else sceneOver(); }
  follow(clip.now());
  passed(clip.now());
  var on = clip.on();
  if (on !== shownPlaying) drawPlaying(on);
  if (on && window.requestAnimationFrame) {
    window.cancelAnimationFrame(frame);
    frame = window.requestAnimationFrame(tick);
  }
}
/* Every play button shows what pressing it does now. */
var shownPlaying = null;
function drawPlaying(on) {
  shownPlaying = on;
  root.classList.toggle("mv-playing", on);
  if (on) root.classList.remove("mv-tap");
  Array.prototype.forEach.call(root.querySelectorAll(".mv-play"), playLook);
}
function playLook(b) {
  empty(b);
  icon(b, shownPlaying ? "pause" : "play");
  b.setAttribute("aria-label", shownPlaying ? "Pause" : "Play");
}
function playButton(parent, cls) {
  var b = button(parent, "mv-play " + cls, "", toggle);
  playLook(b);
  return b;
}

/* ----- repeat, and speed ----- */
function drawRepeating(times) {
  Array.prototype.forEach.call(root.querySelectorAll(".mv-loop"), function (b) {
    b.setAttribute("aria-pressed", String(times !== 0));
  });
}
/* The Repeat button: the line several times over; pressed again, it stops after this one. */
function pressRepeat() {
  if (!lines.length) return;
  if (clip.repeats()) { clip.repeat(0); return; }
  var i = Math.max(0, active), many = Number(setting("player", "repeat", CFG.REPEAT));
  touched = 0;
  if (ASKING[mode] && !phase) { again(i, many); return; }
  clip.repeat(many);
  playLine(i, function () { /* it stays on the line */ });
}
/* A line that has not been answered yet starts over, and asks once the last time has played. */
function again(i, many) {
  go(i);
  clip.repeat(many);
}
function setRate(value) {
  clip.rate(value);
  Array.prototype.forEach.call(root.querySelectorAll(".mv-rate"), function (b) { b.textContent = value + "\u00d7"; });
}
function rateButton(parent) {
  var b = button(parent, "mv-tool mv-rate", clip.rate() + "\u00d7", function () {
    if ($("mv-menu")) { closeMenu(); return; }
    var menu = el(root, "div", "mv-menu");
    menu.id = "mv-menu";
    RATES.forEach(function (r) {
      var one = button(menu, "", r + "\u00d7", function () { closeMenu(); setRate(r); });
      one.setAttribute("aria-pressed", String(r === clip.rate()));
    });
    beside(menu, b);
  }, "Speed of the film");
  return b;
}
function closeMenu() {
  var menu = $("mv-menu");
  if (menu) menu.parentNode.removeChild(menu);
}
/* Put a small box under ``b``, or over it where there is no room, inside the card. */
function beside(box, b) {
  if (!b.getBoundingClientRect || !root.getBoundingClientRect) return;
  var all = root.getBoundingClientRect(), r = b.getBoundingClientRect(), below = r.bottom - all.top + 6;
  box.style.left = Math.max(8, Math.min(all.width - box.offsetWidth - 8, r.left - all.left)) + "px";
  box.style.top = Math.max(6, below + box.offsetHeight < all.height - 6 ? below : r.top - all.top - box.offsetHeight - 6) + "px";
}
function loopButton(parent, many) {
  var times = Number(setting("player", "repeat", CFG.REPEAT));
  var b = button(parent, "mv-tool mv-loop", many && times > 0 ? times + "\u00d7" : "", pressRepeat, "Repeat the line");
  icon(b, "loop", true);
  b.setAttribute("aria-pressed", String(clip.repeats() !== 0));
  return b;
}
