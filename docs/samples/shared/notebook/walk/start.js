/* ----- wiring ----- */
function pressEnter() {
  if (asking()) return;
  if (BACK) return;   /* Anki's own: it grades the card */
  if (over()) theEnd();
  else if (spot >= 0) check(false);
  else next();
}
/* The keys: true when the card took it. */
function key(ev) {
  var name = ev.key, target = ev.target, mine = target === field, tag = target && target.tagName || "";
  if (reading) {
    if (name === "Escape") closeStudy();
    return name === "Escape";
  }
  if (name === "Escape" && sure) { sure = false; drawFoot(); return true; }
  if (BACK || finished || !mine && /^(INPUT|TEXTAREA|SELECT)$/.test(tag)) return false;
  if (asking()) {
    var chosen = lines.map(function (l) { return l.name.toLowerCase(); }).indexOf(String(name).toLowerCase());
    if (chosen >= 0) pick(chosen);
    return chosen >= 0;
  }
  if (name === "Enter") {
    if (tag === "BUTTON" && root.contains(target)) return false;
    pressEnter();
  } else if (name === "ArrowUp") playLine();
  else if (name === "ArrowDown") pressSkip();
  else if (name === "?") pressHint();
  else if (name === "ArrowLeft" && !field.value) pressBack();
  else if (name === "Backspace" && !field.value && SET.check === "line") along(-1);
  else if (name === "Tab" && mine && SET.check === "line") {
    if (spot >= 0) mark(at, spot).text = field.value.trim();
    along(ev.shiftKey ? -1 : 1);
  } else return false;
  return true;
}
/* Narrow: the picture, then the player that stays, then the notebook. */
function measure() {
  var width = root.offsetWidth || window.innerWidth || 1200;
  /* what the room gets of it (look/room.css): less without a picture */
  var room = width * (root.classList.contains("dn-bare") ? 0.42 : 0.54), phone = room < 475;
  root.classList.toggle("dn-phone", phone);
  root.classList.toggle("dn-tight", phone || room < 648);
  drawNeedle();
  place();
}
window.__dnStop = function () {
  if (window.omniaReplay === replay) window.omniaReplay = undefined;
  closeStudy();
  quiet();
  live = false;
  steps.stop();
  clip.halt();
  if (window.cancelAnimationFrame) window.cancelAnimationFrame(frame);
  undo.forEach(function (run) { run(); });
};
listen(document, "keydown", function (ev) {
  if (!lines.length || ev.ctrlKey || ev.metaKey || ev.altKey || ev.isComposing || !key(ev)) return;
  ev.preventDefault();
  ev.stopPropagation();
}, true);
/* Anki's R: Omnia calls this; Anki alone has no sound of its own to play again. */
function replay() { if (lines.length) playLine(); }
window.omniaReplay = replay;

var photo = $("dn-photo").querySelector("img");
root.classList.toggle("dn-bare", !photo);
root.classList.toggle("dn-day", SET.look === "day");
if (photo) {
  var ratio = function () {
    var r = photo.naturalWidth > 0 && photo.naturalHeight > 0 ? photo.naturalWidth / photo.naturalHeight : 1.5;
    set.style.setProperty("--dn-ratio", String(Math.max(0.5, Math.min(2.4, r))));
  };
  photo.addEventListener("load", ratio);
  ratio();
}
if (!$("dn-title").textContent.trim()) $("dn-title").textContent = note.tape || "Dictation";
if ($("dn-task").textContent.trim()) $("dn-task").setAttribute("data-own", "1");
drawHead();
drawPlayer();
makeBox();
drawRows();
if (lines.length) {
  if (!BACK && at >= lines.length) at = 0;
  spot = BACK || state.done[at] ? -1 : firstWaiting(at);
  measure();
  drawAll();
}
listen(window, "resize", measure);
if (document.fonts && document.fonts.ready && document.fonts.ready.then) document.fonts.ready.then(function () { if (live) place(); });
if (media) {
  media.removeAttribute("controls");
  media.preload = "auto";
  ["play", "pause", "seeked", "timeupdate", "loadedmetadata", "ended"].forEach(function (kind) { media.addEventListener(kind, beat); });
  media.addEventListener("error", function () { message = NO_SOUND; wrong = true; drawTools(); });
}
if (lines.length && BACK) {
  steps.post("begin", {ideas: []}, function (r) {
    if (!live || !r || !r.ok || !r.card) return;
    state.grade = r.card.grade || "";
    drawNotes();
  });
} else if (lines.length) {
  steps.alone();
  save();
  begin();
  if (over()) shown(at);
  else later(CFG.READ_MS, function () { if (SET.opens === "whole" && !state.plays.length) playWhole(0, playLine); else playLine(); });
  focusBox();
}
