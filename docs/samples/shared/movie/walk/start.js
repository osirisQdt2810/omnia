/* ----- wiring ----- */
/* The keys: true when the card took it. */
function key(ev) {
  var target = ev.target, tag = target && target.tagName || "", name = ev.key;
  if (reading) {
    if (name === "Escape") closeStudy();
    return name === "Escape" || /^(Arrow|r$)/i.test(name);
  }
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(tag)) {
    if (fields.indexOf(target) < 0) return false;
    if (name === "Enter") enter(target);
    else if (name === "Escape") target.blur();
    else if (name === "ArrowUp" || name === "ArrowLeft" && !target.value) step(-1);
    else if (name === "ArrowDown" || name === "ArrowRight" && !target.value) step(1);
    else return false;
    return true;
  }
  if (name === "ArrowLeft" || name === "ArrowUp") step(-1);
  else if (name === "ArrowRight" || name === "ArrowDown") step(1);
  else if (name === "r" || name === "R") { if (!ev.repeat) repeat(); }
  else if ((name === "Enter" || name === " ") && ASKING[mode] && !(tag === "BUTTON" && root.contains(target))) press();
  else return false;
  return true;
}
var undo = [];
function listen(node, name, run, capture) {
  node.addEventListener(name, run, !!capture);
  undo.push(function () { if (node.removeEventListener) node.removeEventListener(name, run, !!capture); });
}
window.__mvStop = function () {
  closeStudy();
  leave();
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
listen(document, "keyup", function (ev) { if (/^r$/i.test(ev.key || "")) clip.hold(null); }, true);
listen(window, "blur", function () { clip.hold(null); });
root.addEventListener("click", closeMenu);
/* Anki's R: Omnia calls this; Anki alone has no sound of its own to play again. */
window.omniaReplay = function () { if (lines.length) repeat(); };
["wheel", "touchmove"].forEach(function (kind) { list.addEventListener(kind, function () { touched = Date.now(); }, {passive: true}); });

/* The Scene field: "3 / 24", and when the scene was named "3 / 24 | title | what is going on". */
var named = parts($("mv-scene").textContent), numbered = /^(\d+)\s*\/\s*(\d+)$/.exec(named[0]);
if (numbered) named[0] = (TALK ? "Part " : "Scene ") + numbered[1] + " of " + numbered[2];
$("mv-scene").textContent = named[1] || named[0];
if (named[1]) $("mv-film").textContent += ", " + named[0].toLowerCase();
$("mv-about").textContent = named[2] || "";
if (!BACK) icon(button($("mv-title"), "mv-i", "", study, "How to study this"), "info");
drawBar();
drawModes();
drawStrip();
if (!BACK) { drawSwitches(); remember("met." + note.id, 1); }
drawList();
if (media) {
  root.classList.toggle("mv-sound", String(media.tagName).toUpperCase() === "AUDIO");
  root.classList.toggle("mv-talk", TALK);
  media.removeAttribute("controls");
  media.setAttribute("playsinline", "");
  media.preload = "auto";
  ["play", "pause", "seeked", "timeupdate", "loadedmetadata", "ended"].forEach(function (kind) { media.addEventListener(kind, tick); });
  ["loadedmetadata", "durationchange"].forEach(function (kind) { media.addEventListener(kind, measureStrip); });
  media.addEventListener("error", function () { trouble(NO_CLIP); });
  if (media.error) trouble(NO_CLIP);
  media.addEventListener("click", toggle);
  if (!TALK) icon(el($("mv-media"), "div", "mv-big"), "play");
}
if (BACK) {
  drawScore();
  steps.post("begin", {grade: "learner", exercise: state.mode, ideas: []}, function (r) {
    if (!r || !r.ok || !r.tuning || !live) return;
    shares = r.tuning;
    drawScore();
  });
  if (media && lines[at]) media.currentTime = lines[at].start;
} else {
  save();
  begin();
  if (CFG.AUTOPLAY && lines.length) opening = setTimeout(function () { if (live) opened(); }, CFG.READ_SECONDS * 1000);
}
tick();
