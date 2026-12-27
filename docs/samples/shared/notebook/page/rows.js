/* ----- the notebook: a row for each line ----- */
/* The four widths of a blank: about how long its word is, never how many letters it has. */
function wide(word) {
  var n = SET.blanks === "same" ? 5 : word.length;
  return n <= 3 ? 48 : n <= 6 ? 78 : n <= 9 ? 108 : 146;
}
function drawRows() {
  var box = root.querySelector(".dn-rows");
  empty(box);
  note.bad.forEach(function (row) { el(box, "div", "dn-badline", "This line cannot be read: " + row); });
  if (!lines.length) el(box, "div", "dn-badline", NO_LINES);
  lines.forEach(function (line, i) {
    var row = el(box, "div", "dn-line"), side = el(row, "div", "dn-side-mark");
    button(side, "dn-letter dn-big", line.name, function () { pressLine(i); }, "Line " + line.name);
    icon(button(side, "dn-hear", "", function () { pressLine(i); }, "Play line " + line.name), "hear");
    el(row, "div", "dn-write");
    row.addEventListener("click", function () { if (!BACK && !state.done[i]) { if (i !== at) go(i); else focusBox(true); } });
  });
  lines.forEach(function (_, i) { drawRow(i); });
}
function drawRow(i, just) {
  var row = root.querySelectorAll(".dn-line")[i], done = !!state.done[i], here = i === at && !BACK && !finished;
  if (!row) return;
  row.className = "dn-line" + (done ? " dn-done" : "") + (done && tally(i).share < 1 ? " dn-some" : "") + (here ? " dn-now" : "") + (just ? " dn-new" : "");
  var write = row.querySelector(".dn-write");
  empty(write);
  if (done) { drawSentence(write, i); return; }
  var words = el(write, "div", "dn-boxes");
  lines[i].words.forEach(function (_, n) { drawWord(words, i, n); });
  if (here) {
    var tools = el(write, "div", "dn-tools");
    tools.setAttribute("aria-live", "polite");
    if (viet && root.classList.contains("dn-phone")) drawKeyboardNote(write);
    drawTools();
  }
}
function drawWord(parent, i, n) {
  var word = lines[i].words[n], m = mark(i, n), here = i === at && n === spot && waits(m), box;
  if (m.given) { el(parent, "span", "dn-given dn-hand", word.front + word.text + word.end); return; }
  box = el(parent, "span", "dn-blank dn-hand" + (here ? " dn-here" : "") + (m.bad && waits(m) ? " dn-bad" : "") + (m.ok === false ? " dn-missed" : "") + (i === at && n === fresher ? " dn-new" : ""));
  box.style.setProperty("--dn-b", wide(word.text) + "px");
  box.style.setProperty("--dn-tilt", ((n * 7 + i * 3) % 5 - 2) * 0.4 + "deg");
  if (!waits(m)) el(box, "span", "dn-ink", word.text);
  else if (here) el(box, "span", "dn-fit", field.value);
  else if (SET.check === "line" && m.text) el(box, "span", "dn-ink", m.text);
  else if (SET.blanks === "first") el(box, "span", "dn-ghost", word.text.charAt(0));
  if (SET.check === "line" && waits(m)) box.addEventListener("click", function (ev) {
    if (i !== at || state.done[i]) return;
    if (ev.stopPropagation) ev.stopPropagation();
    toBox(n);
    focusBox(true);
  });
}
/* A finished line: its stamp, the sentence with its phrase marked, the Vietnamese. */
function drawSentence(parent, i) {
  var line = lines[i], count = tally(i), right = count.share === 1, into = null, words;
  var stamp = el(parent, "span", "dn-stamp dn-big" + (right ? "" : " dn-some"), right ? "Correct" : count.own + " of " + count.all + (count.all === 1 ? " word" : " words"));
  if (right) icon(stamp, "check", true);
  if ((BACK || finished) && SET.fit !== "none" && i === note.fits) icon(el(parent, "span", "dn-fits", "fits the picture"), "picture", true);
  words = el(parent, "p", "dn-said dn-hand");
  line.words.forEach(function (word, n) {
    var m = mark(i, n), marked = SET.key && word.key, on = marked && n && line.words[n - 1].key && !/[,;:.!?]/.test(line.words[n - 1].end);
    if (n) (on ? into : words).appendChild(document.createTextNode(" "));
    into = marked ? on ? into : el(words, "mark") : words;
    if (word.front) into.appendChild(document.createTextNode(word.front));
    if (m.given || own(m)) into.appendChild(document.createTextNode(word.text));
    else el(into, "u", "", word.text);
    if (word.end) words.appendChild(document.createTextNode(word.end));
  });
  if (line.vi && (SET.vi === "line" || SET.vi === "back" && (BACK || finished))) el(parent, "p", "dn-vi", line.vi).setAttribute("lang", "vi");
}
/* Under the boxes: what was said of the last word, and the hint. */
function drawTools() {
  var box = root.querySelector(".dn-tools"), started = lines.length && state.marks[at].some(function (m) { return !m.given && !waits(m); });
  [].forEach.call(root.querySelectorAll(".dn-hear"), function (b, i) { b.classList.toggle("dn-on", clip.on() && !whole && i === at); });
  if (!box) return;
  empty(box);
  if (hearing) {
    icon(box, "mic");
    el(box, "span", "dn-told", hearing === "check" ? "Checking what you said." : hearing === "again" ? "Not all of it. Say the line again." : "Listening. Say the line.");
    return;
  }
  el(box, "span", "dn-told" + (wrong ? " dn-wrong" : ""), message || (started || state.plays[at] || field.value ? "" : "Press play, or write what you hear."));
  if (spot < 0 || SET.hint < 0) return;
  var more = SET.hint - (state.plays[at] || 0), m = mark(at, spot);
  if (more <= 0) button(box, "dn-link", m.hint ? "Show the word" : "Hint", pressHint);
  else if (state.plays[at]) el(box, "span", "dn-soon", "Hint after " + more + " more play" + (more > 1 ? "s" : ""));
}
/* The line at work stays in view: under the player on a phone, inside the page elsewhere. */
function follow() {
  var row = root.querySelectorAll(".dn-line")[at], view = root.classList.contains("dn-phone") ? set : root.querySelector(".dn-scroll");
  if (BACK || !row || !row.getBoundingClientRect || !view.getBoundingClientRect) return;
  var a = row.getBoundingClientRect(), b = view.getBoundingClientRect(), phone = view === set;
  var from = b.top + (phone ? root.querySelector(".dn-deck").offsetHeight || 0 : 4), to = b.bottom - (phone ? root.querySelector(".dn-foot").offsetHeight || 0 : 6);
  if (a.bottom > to) view.scrollTop += a.bottom - to + 4;
  if (a.top < from && (at || !phone)) view.scrollTop -= from - a.top;
}
