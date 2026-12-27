/* ----- the note ----- */
/* A field's lines: the editor writes a line as <br>, <div> or <p>. */
function rowsOf(name) {
  var node = $("dn-d-" + name), box = document.createElement("div");
  box.innerHTML = String(node && node.innerHTML || "").replace(/<\/(div|p|li)>|<br[^>]*>|<(div|p|li)[^>]*>/gi, "\n");
  return String(box.textContent).replace(/\u00a0/g, " ").split("\n").map(function (s) { return s.trim(); }).filter(Boolean);
}
function seconds(stamp) {
  return stamp.split(":").reduce(function (sum, part) { return sum * 60 + parseFloat(part); }, 0);
}
/* 0:01.8 - 0:03.7 | The man is [[washing a boat]]. | the Vietnamese | the line's own name, if not A, B, C */
var ROW = /^((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*[-\u2013\u2014]\s*((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*\|\s*([^|]+?)\s*(?:\|\s*([^|]*?)\s*)?(?:\|\s*([^|]*?)\s*)?$/;
/* A line's words: {text, end: the marks after it, front: those before it, key: in a marked phrase}. */
function wordsOf(text) {
  var inside = false;
  return text.replace(/\[\[/g, " [[").replace(/\]\]/g, "]] ").split(/\s+/).reduce(function (words, piece) {
    if (piece.indexOf("[[") === 0) { inside = true; piece = piece.slice(2); }
    var key = inside, at = piece.indexOf("]]");
    if (at >= 0) { inside = false; piece = piece.slice(0, at); }
    var m = /^([^0-9A-Za-z\u00c0-\u024f]*)(.*?)([^0-9A-Za-z\u00c0-\u024f]*)$/.exec(piece);
    if (m[2]) words.push({text: m[2], front: m[1], end: m[3], key: key});
    else if (piece && words.length) words[words.length - 1].end += piece;   /* "]] ." */
    return words;
  }, []);
}
function readNote() {
  var lines = [], bad = [];
  rowsOf("lines").forEach(function (row) {
    var m = ROW.exec(row), words = m ? wordsOf(m[3]) : [];
    if (!words.length) { bad.push(row); return; }
    var line = {start: seconds(m[1]), end: seconds(m[2]), words: words, vi: m[4] || "", name: m[5] || "ABCDEFGHIJKLMNOPQRSTUVWXYZ".charAt(lines.length) || String(lines.length + 1)};
    if (!(line.end > line.start)) line.end = line.start + 1;
    line.text = words.map(function (w) { return w.front + w.text + w.end; }).join(" ");
    lines.push(line);
  });
  /* A part of the tape is a line with what stands before it: its letter, and a pause. */
  lines.forEach(function (line, i) { line.from = i ? (lines[i - 1].end + line.start) / 2 : 0; });
  var answer = (rowsOf("answer")[0] || "").toUpperCase();
  return {id: rowsOf("id")[0] || "", tape: rowsOf("tape")[0] || "", lines: lines, bad: bad,
    fits: lines.map(function (l) { return l.name.toUpperCase(); }).indexOf(answer)};
}
