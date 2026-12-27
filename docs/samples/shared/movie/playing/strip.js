/* ----- the scene cut into its lines, under the film ----- */
var cuts = [], head = null, clockAt = null, clockEnd = null;
function stamp(s) {
  var m = Math.floor(s / 60), r = Math.floor(s % 60);
  return (m < 10 ? "0" : "") + m + ":" + (r < 10 ? "0" : "") + r;
}
/* How long the scene is: the clip says it once it is loaded. */
function whole() {
  var last = lines.length ? lines[lines.length - 1].end + 0.5 : 1;
  return media && media.duration > 0 && isFinite(media.duration) ? Math.max(media.duration, last) : last;
}
function drawStrip() {
  var box = $("mv-strip");
  empty(box);
  cuts = [];
  if (!lines.length) return;
  clockAt = el(box, "span", "mv-clock", stamp(clip.now()));
  var track = el(box, "div", "mv-cuts");
  lines.forEach(function (_, i) {
    var b = button(track, "mv-cut", "", function () { touched = 0; go(i); }, "Line " + (i + 1));
    cuts.push(b);
  });
  head = el(track, "div", "mv-head-at");
  clockEnd = el(box, "span", "mv-clock", "");
  measureStrip();
  lines.forEach(function (_, i) { drawCut(i); });
}
function measureStrip() {
  if (!cuts.length) return;
  var all = whole();
  lines.forEach(function (line, i) {
    cuts[i].style.left = line.start / all * 100 + "%";
    cuts[i].style.width = (line.end - line.start) / all * 100 + "%";
  });
  clockEnd.textContent = stamp(all);
  passed(clip.now());
}
/* What line i came to in this mode, or on the back in the one it shows. */
function drawCut(i) {
  if (!cuts[i]) return;
  var m = BACK ? (state.marks[worked] || {})[i] : mark(i);
  cuts[i].className = "mv-cut tappable" + (i === active ? " mv-here" : "") + cameTo(m);
}
/* The colour of what a line came to. One that was measured: green said well, amber not there yet,
   red only when hardly half of it was said. */
function cameTo(m) {
  if (!m) return "";
  if (m.how && m.how.overall !== undefined) {
    return !weak(m) ? " mv-ok" : m.how.completeness.share < 0.5 ? " mv-no" : " mv-near";
  }
  return m.waits || typeof m.right !== "boolean" ? " mv-said" : m.right ? " mv-ok" : " mv-no";
}
function passed(t) {
  if (!head) return;
  head.style.left = Math.min(100, t / whole() * 100) + "%";
  if (clockAt.textContent !== stamp(t)) clockAt.textContent = stamp(t);
}
