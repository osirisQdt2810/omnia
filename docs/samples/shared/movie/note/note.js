/* ----- the note ----- */
/* A field's lines: the editor writes a line as <br>, <div> or <p>. */
function rows(name) {
  var node = $("mv-d-" + name);
  if (!node) return [];
  var box = document.createElement("div");
  box.innerHTML = String(node.innerHTML || "").replace(/<\/(div|p|li)>|<br[^>]*>|<(div|p|li)[^>]*>/gi, "\n");
  return String(box.textContent).replace(/\u00a0/g, " ").split("\n")
    .map(function (s) { return s.trim(); }).filter(Boolean);
}
function parts(row) { return row.split("|").map(function (s) { return s.trim(); }); }
function seconds(stamp) {
  return stamp.split(":").reduce(function (sum, part) { return sum * 60 + parseFloat(part); }, 0);
}
/* A field's rows "start = items", by the start in seconds: a line written 0:12 finds its 0:12.0. */
function byStart(name) {
  var found = {};
  rows(name).forEach(function (row) {
    var at = row.indexOf("=");
    if (at > 0) found[seconds(row.slice(0, at).trim())] = row.slice(at + 1).trim().split(/\s+/);
  });
  return found;
}
var LINE = /^((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*[-–—]\s*((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*\|\s*([^|]*?)\s*(?:\|\s*(.*))?$/;
function readNote() {
  var times = byStart("words"), sound = byStart("ipa"), checks = {}, lines = [], bad = [];
  rows("check").forEach(function (row) {
    var m = /^(\d+)\s*:\s*(.+)$/.exec(row);
    if (m) checks[m[1]] = m[2];
  });
  rows("lines").forEach(function (row, index) {
    var m = LINE.exec(row);
    if (!m || !m[3]) { bad.push(row); return; }
    var line = {start: seconds(m[1]), end: seconds(m[2]), en: m[3], vi: m[4] || "", check: checks[index + 1] || ""};
    if (!(line.end > line.start)) line.end = line.start + 1;
    line.words = line.en.split(/\s+/);
    var own = (times[line.start] || []).map(Number), ipa = sound[line.start] || [];
    line.timed = own.length === line.words.length && own.every(function (n) { return n >= 0; });
    line.at = line.timed ? own.map(function (n) { return n / 100; }) : spread(line);
    /* Words were added or taken away since: how the line is said is not known any more. */
    line.ipa = ipa.length === line.words.length ? ipa.map(function (s) { return s === "-" ? "" : s; }) : null;
    lines.push(line);
  });
  return {id: ($("mv-d-id") ? $("mv-d-id").textContent : "").trim(), lines: lines, bad: bad};
}
/* No word times: the line's time shared out by the words' length (drawn as an estimate). */
function spread(line) {
  var sizes = line.words.map(function (w) { return w.length + 1; });
  var all = sizes.reduce(function (a, b) { return a + b; }, 0), sum = 0;
  return sizes.map(function (n) { var at = sum / all * (line.end - line.start); sum += n; return at; });
}
