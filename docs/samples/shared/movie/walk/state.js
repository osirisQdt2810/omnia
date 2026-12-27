/* ----- state: goes from the front to the back ----- */
var note = readNote(), lines = note.lines, BACK = !!$("mv-back"), LIVE = typeof pycmd === "function";
lines.forEach(function (line, i) { line.gaps = gapsOf(line, i); });
var facts = window.omniaCard;
/* A mode that is a feature of its own: there where the card is alone, and with Omnia where it is on. */
function featureOn(part) { return !(LIVE && facts) || !!given[part]; }
if (featureOn("quiz")) MODES.push(["quiz", "Quiz"]);
if (featureOn("chat")) MODES.push(["chat", "Chat"]);
function saved() {
  var s = window.__mvLast;
  if (!s || s.id !== note.id) {
    try { s = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { s = null; }
  }
  return s && s.id === note.id && s.marks ? s : null;
}
/* A new scene is listened to first; one met before opens on what was used last. */
function firstMode() {
  var known = MODES.map(function (m) { return m[0]; }), used = recall("mode");
  var wanted = setting("player", "opens_on", CFG.START_MODE);
  if (known.indexOf(wanted) >= 0) return wanted;
  var met = facts && facts.reps > 0 || recall("met." + note.id);
  return met && known.indexOf(used) >= 0 ? used : "listen";
}
/* marks: what each line came to, by exercise: {text, ok (word by word), right, said, shown}. */
var state = BACK && saved() || {id: note.id, mode: firstMode(), line: 0, read: {}, marks: {shadow: {}, dict: {}, fill: {}}};
var mode = BACK ? "back" : state.mode, at = Math.max(0, Math.min(state.line, lines.length - 1));
function save() {
  if (BACK) return;
  state.mode = mode;
  state.line = at;
  window.__mvLast = state;
  try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
}
/* Whether anybody says a word: not a mark or a note. */
function said(word) { return SampleWords.forms(word).length > 0; }
function mark(i) { return ASKING[mode] ? state.marks[mode][i] : undefined; }
/* The lines this mode asks, in order: a line's place there is its index for Omnia. */
function places(name) {
  if (!ASKING[name]) return [];
  return lines.map(function (_, i) { return i; }).filter(function (i) {
    return name === "fill" ? lines[i].gaps.length : lines[i].words.some(said);
  });
}
var asked = places(mode);
function place(i) { return asked.indexOf(i); }
function left() { return asked.filter(function (i) { return !mark(i); }); }
/* The words line i misses in Fill in, without their marks. */
function missing(line) { return line.gaps.map(function (n) { return bareWord(line, n); }); }
