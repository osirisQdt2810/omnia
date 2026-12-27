/* ----- state: goes from the front to the back ----- */
var STORE = "dictation.last";
var note = readNote(), lines = note.lines, BACK = !!$("dn-back"), LIVE = typeof pycmd === "function";
function saved() {
  var s = window.__dnLast;
  if (!s || s.id !== note.id) {
    try { s = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { s = null; }
  }
  return s && s.id === note.id && s.marks && s.marks.length === lines.length && s.marks.every(fitting) ? s : null;
}
/* The note may have been edited since: a row of marks is of use only while its line has as many words. */
function fitting(row, i) { return row.length === lines[i].words.length; }
/* A new showing. ``every``: every word is written, as the learner set it, or because the card's last
   answer was Good; else the marked phrases, and a line with none asks all of its words.
   marks: what each word came to: {given: it stands there already, ok: true | false (shown) | null,
   tries: how often it was wrong, hint: how much of it was given away, text: what stands in its box}. */
function fresh() {
  var every = SET.write === "every" || !!setting("known", false);
  return {id: note.id, every: every, at: 0, done: [], plays: [], skipped: [], picked: null, grade: "", marks: lines.map(function (line) {
    var phrases = !every && line.words.some(function (w) { return w.key; });
    return line.words.map(function (w) {
      var shown = phrases && !w.key || !SampleWords.forms(w.text).length;
      return {given: shown, ok: shown ? true : null, tries: 0, hint: 0, text: "", bad: false};
    });
  })};
}
var state = BACK && saved() || fresh();
function save() {
  if (BACK) return;
  window.__dnLast = state;
  try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
}
var at = state.at, spot = -1;   /* the line at work, and the word being written in it */
function mark(i, n) { return state.marks[i][n]; }
function waits(m) { return m.ok === null; }
function firstWaiting(i) { return state.marks[i].map(waits).indexOf(true); }
/* The boxes of a line: its words that are written, by their places. */
function boxes(i) {
  return state.marks[i].map(function (m, n) { return m.given ? -1 : n; }).filter(function (n) { return n >= 0; });
}
/* A word is the learner's own: no hint, and right within the tries that count. */
function own(m) { return m.ok === true && !m.hint && m.tries < SET.tries; }
/* How many of the words of line i, or of all, are the learner's own. */
function tally(i) {
  var marks = i === undefined ? [].concat.apply([], state.marks) : state.marks[i];
  var asked = marks.filter(function (m) { return !m.given; }), good = asked.filter(own).length;
  return {own: good, all: asked.length, share: asked.length ? good / asked.length : 1};
}
function open() { return lines.map(function (_, i) { return i; }).filter(function (i) { return !state.done[i]; }); }
function over() { return lines.length > 0 && !open().length; }
/* The lines are done, and the learner is to say which one fits the picture. */
function asking() { return !BACK && over() && SET.fit === "ask" && note.fits >= 0 && state.picked === null; }
