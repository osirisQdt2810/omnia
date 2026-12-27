/* ----- the lines ----- */
function drawList() {
  closeLook();
  empty(list);
  drawTip();
  drawn = [];
  active = activeWord = -1;
  if (mode === "quiz") { drawQuiz(); return; }
  if (mode === "chat") drawChat();
  note.bad.forEach(function (row) { el(list, "div", "mv-badline", "This line cannot be read: " + row); });
  if (!lines.length) el(list, "div", "mv-badline", NO_LINES);
  lines.forEach(function (_, i) {
    var box = el(list, "div", "mv-line tappable");
    box.addEventListener("click", function () {
      if (box.classList.contains("mv-panel")) return;   /* its own buttons play it */
      if (mode === "listen" && !state.read[i]) { state.read[i] = true; drawRow(i); }
      touched = 0;
      go(i);
    });
    drawn.push({box: box, words: []});
    drawRow(i);
  });
  light(at);
}
/* Said once on this device: that words can be looked up. */
function drawTip() {
  if (mode !== "subs" || !TAP || recall("tip")) return;
  var tip = el(list, "div", "mv-tip");
  el(tip, "span", "", LIVE && facts ? "Click a word for its meaning. Drag over several for a phrase."
    : "Click a word to see how it is said, with the line in Vietnamese.");
  icon(button(tip, "mv-tool", "", function () { remember("tip", 1); list.removeChild(tip); }, "Close"), "close");
}
/* The exercise whose marks the lines show: this one, or on the back the one worked on last. */
var worked = !BACK ? "" : [state.mode, "dict", "fill", "shadow"].filter(function (name) {
  return Object.keys(state.marks[name] || {}).length;
})[0] || "";
if (worked) {   /* the back opens on the first line missed */
  at = Math.max(0, lines.findIndex(function (_, i) { return (state.marks[worked][i] || {}).right === false; }));
}
function drawRow(i) {
  var row = drawn[i], line = lines[i], m = BACK ? (state.marks[worked] || {})[i] : mark(i), box = row.box;
  var panel = !BACK && i === at && place(i) >= 0;
  var hidden = !panel && (mode === "listen" && !state.read[i] || (mode === "dict" || mode === "fill" && place(i) >= 0) && !m);
  if (i === at && ASKING[mode]) letGo();
  empty(box);
  row.words = [];
  box.className = "mv-line tappable" + (i === active ? " mv-on" : "") + (panel ? " mv-panel" : "") +
    (line.timed ? "" : " mv-guess") + cameTo(m);
  drawCut(i);
  if (panel) { drawPanel(row, i, m); return; }
  var time = button(box, "mv-time", stamp(line.start), function () { touched = 0; go(i); });
  var came = cameTo(m).trim(), signs = {"mv-ok": [" \u2713", "right"], "mv-no": [" \u2717", "missed"], "mv-near": [" \u007e", "not there yet"]};
  if (signs[came]) el(time, "span", "mv-sign", signs[came][0]).setAttribute("aria-label", signs[came][1]);
  var body = el(box, "div", "mv-text");
  if (hidden) {   /* as long as what it hides, so nothing jumps when it shows */
    var bars = el(body, "div", "mv-bars"), n = line.en.length;
    bars.setAttribute("aria-label", "Hidden until you get there");
    el(bars, "i").style.width = Math.min(92, 18 + n * 1.5) + "%";
    if (n > 50) el(bars, "i").style.width = Math.min(80, n - 40) + "%";
    return;
  }
  drawWords(el(body, "div", "mv-en"), row, i, m, BACK ? worked : mode);
  if (m && m.right === false && BACK) el(body, "div", "mv-given", givenText(m));
  drawVi(body, line);
  if (line.check && (mode === "subs" || BACK)) el(body, "div", "mv-check", "\u26a0 Check this line: " + line.check);
}
/* The line's words in ``en``, coloured by what it came to in exercise ``name``. */
function drawWords(en, row, i, m, name) {
  lines[i].words.forEach(function (word, n) {
    if (n) en.appendChild(document.createTextNode(" "));
    var span = el(en, "span", "mv-w", word), ok = okAt(lines[i], m, name, n);
    if (typeof ok === "boolean") span.classList.add(ok ? "mv-right" : "mv-wrong");
    if (lookable()) takesTaps(span, i, n);
    row.words.push(span);
  });
}
/* Whether word n was right: null when nobody asked it. */
function okAt(line, m, name, n) {
  if (!m || !m.ok) return null;
  var k = name === "fill" ? line.gaps.indexOf(n) : n;
  return k < 0 ? null : m.ok[k];
}
function givenText(m) {
  return m.shown ? "You asked to see it" : m.text ? (m.said ? "You said: " : "You wrote: ") + m.text : "No answer";
}
function drawVi(body, line) {
  if (!line.vi || !showVi) return;
  el(body, "div", "mv-vi", line.vi).setAttribute("lang", "vi");
}
