/* ----- following the film ----- */
var list = $("mv-list"), drawn = [], count = null;
function lineAt(t) {
  var found = 0;
  lines.forEach(function (line, i) { if (line.start <= t + 0.05) found = i; });
  return found;
}
function follow(t) {
  if (!lines.length) return;
  var i = held >= 0 ? held : ASKING[mode] ? at : lineAt(t);
  if (i !== active) light(i);
  var line = lines[i], w = -1, into = t - line.start;
  if (into >= -0.05 && t <= line.end + 0.2) {
    for (var n = 0; n < line.at.length; n++) if (line.at[n] <= into + 0.05) w = n;
  }
  if (w === activeWord) return;
  say(i, activeWord, false);
  say(i, w, true);
  activeWord = w;
}
function say(i, w, on) {
  var word = drawn[i] && drawn[i].words[w];
  if (word) word.classList.toggle("mv-now", on);
}
/* Line i is the current one: lit, and in the middle of the list. */
function light(i) {
  var before = active;
  if (drawn[active]) {
    drawn[active].box.classList.remove("mv-on");
    say(active, activeWord, false);
  }
  active = i;
  activeWord = -1;
  drawCut(before);
  drawCut(i);
  if (!ASKING[mode]) at = i;
  if (count && lines.length) drawCount(count, i);
  if (!drawn[i]) return;
  drawn[i].box.classList.add("mv-on");
  centre();
  save();
}
function drawCount(box, i) {
  empty(box);
  el(box, "span", "mv-wide", "Line ");
  el(box, "b", "", String(i + 1));
  el(box, "span", "", " of " + lines.length);
}
var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
function centre() {
  if (!drawn[active] || Date.now() - touched < 2500) return;   /* the learner is scrolling */
  /* A panel stands at the top; a line in the middle, or from its beginning when it is taller. */
  var box = drawn[active].box, room = box.classList.contains("mv-panel") ? 16 : Math.max(0, list.clientHeight - box.offsetHeight);
  var top = box.offsetTop - room / 2;
  if (list.scrollTo) list.scrollTo({top: top, behavior: still ? "auto" : "smooth"});
  else list.scrollTop = top;
}
