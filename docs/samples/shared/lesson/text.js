/* The words of a lesson: reading them from a note's fields, and comparing what was answered.
   Written in docs/samples/shared/lesson/text.js and copied into the templates by
   scripts/dev/sample_blocks.py: edit it there, never here. LessonCard has all of it.
   parse(node, keys) reads a field of idea blocks; pieces(text, needles) finds the words to hide;
   compare(key, said) says which words of an answer were said again; tone(mark), what one came to.
   Never write a field reference inside a script: Anki fills it in, even inside a comment. */
window.LessonText = (function () {
  var C = {}, LETTER = /[0-9A-Za-z\u00c0-\u024f]/;

  /* What mark m comes to: "g" right, "h" nearly, "a" missed, "o" not graded; "" not answered. */
  C.tone = function (m) {
    if (!m) return "";
    if (m.grade) return m.grade === "Again" ? "a" : m.grade === "Hard" ? "h" : "g";
    if (!m.free) return m.right ? "g" : "a";
    var ticks = m.ticks || [], share = ticks.filter(Boolean).length / ticks.length;
    return !ticks.length ? "o" : share >= 0.8 ? "g" : share >= 0.5 ? "h" : "a";
  };
  C.clean = function (text) { return String(text || "").replace(/\s+/g, " ").trim(); };
  /* A text of its own lines: the spaces of each tidied, one empty line at most between two. */
  C.tidy = function (text) {
    return String(text || "").split(/\r?\n/).map(C.clean).join("\n").replace(/\n{3,}/g, "\n\n").trim();
  };
  /* Text as answers are compared: case, quotes and spacing aside; loose: punctuation too. */
  C.fold = function (text, loose) {
    var s = C.clean(text).replace(/[\u2018\u2019\u02bc]/g, "'").replace(/[\u201c\u201d]/g, '"')
      .toLowerCase();
    return loose ? C.clean(s.replace(/'/g, "").replace(/[^0-9a-z\u00c0-\u024f ]+/g, " ")) : s;
  };
  /* A || list's parts. */
  C.parts = function (text) {
    return String(text || "").split("||").map(function (s) { return s.trim(); }).filter(Boolean);
  };
  /* A field's lines as text: one per <br>, <div>, <p> or <li>. */
  C.rows = function (node) {
    if (!node) return [];
    var box = document.createElement("div");
    box.innerHTML = String(node.innerHTML || "")
      .replace(/<\/(div|p|li)>|<br[^>]*>|<(div|p|li)[^>]*>/gi, "\n");
    return String(box.textContent).replace(/\u00a0/g, " ").split("\n")
      .map(C.clean).filter(Boolean);
  };
  /* The idea blocks of a field: {before: [line], values, ideas: [{label, rest, lines, values}]}.
     "## label | rest" opens an idea; "key: value" (key in keys, lower case) goes to values[key],
     a list; every other line is {sign, text}, sign "~" (between ideas), "*" (the sentence that
     counts) or "". What stands above the first idea is the lesson's own. */
  C.parse = function (node, keys) {
    var found = {before: [], values: {}, ideas: []}, now = null;
    C.rows(node).forEach(function (row) {
      var head = /^##\s*([^|]*)(?:\|\s*(.*))?$/.exec(row), pair = /^([a-z]+):\s*(.*)$/.exec(row);
      if (head) {
        now = {label: head[1].trim(), rest: (head[2] || "").trim(), lines: [], values: {}};
        found.ideas.push(now);
      } else if (pair && keys.indexOf(pair[1]) >= 0) {
        var values = (now || found).values;
        (values[pair[1]] = values[pair[1]] || []).push(pair[2]);
      } else {
        var sign = /^[~*]/.test(row) ? row.charAt(0) : "";
        (now ? now.lines : found.before).push({sign: sign, text: row.slice(sign.length).trim()});
      }
    });
    return found;
  };
  /* text cut into [{text, key}]: key where it says an answer. [[...]] marks such words; so does
     every needle found as whole words, a longer form of it (Saturdays), and a needle's word
     spelt out (M, A, R, L, O, W, E). */
  C.pieces = function (text, needles) {
    var plain = "", spans = [], words = {};
    String(text).split(/\[\[(.*?)\]\]/).forEach(function (part, i) {
      if (i % 2) spans.push([plain.length, plain.length + part.length]);
      plain += part;
    });
    var low = plain.replace(/[\u2018\u2019\u02bc]/g, "'").toLowerCase();
    needles.map(function (n) { return C.fold(n); }).filter(Boolean).forEach(function (needle) {
      needle.split(" ").concat(needle.replace(/ /g, "")).forEach(function (w) { words[w] = 1; });
      for (var at = low.indexOf(needle); at >= 0; at = low.indexOf(needle, at + 1)) {
        var end = at + needle.length;
        if (at && LETTER.test(low.charAt(at - 1)) && LETTER.test(needle.charAt(0))) continue;
        if (needle.length > 3) while (LETTER.test(low.charAt(end))) end++;
        else if (LETTER.test(low.charAt(end))) continue;
        spans.push([at, end]);
      }
    });
    var letters = /(^|[^0-9a-z'])([a-z](?:[\s,.\-\u2013]+[a-z](?![0-9a-z'])){2,})/g;
    low.replace(letters, function (all, lead, run, start) {
      var at = [];
      run.replace(/[a-z]/g, function (letter, place) { at.push(start + lead.length + place); });
      var spelt = run.replace(/[^a-z]/g, "");
      Object.keys(words).forEach(function (word) {
        var from = word.length > 2 ? spelt.indexOf(word) : -1;
        if (from >= 0) spans.push([at[from], at[from + word.length - 1] + 1]);
      });
      return all;
    });
    spans.sort(function (a, b) { return a[0] - b[0]; });
    var out = [], from = 0;
    spans.forEach(function (span) {
      if (span[1] <= from) return;
      var start = Math.max(span[0], from);
      if (start > from) out.push({text: plain.slice(from, start), key: false});
      out.push({text: plain.slice(start, span[1]), key: true});
      from = span[1];
    });
    if (from < plain.length) out.push({text: plain.slice(from), key: false});
    return out;
  };
  C.plain = function (text) { return String(text).replace(/\[\[|\]\]/g, ""); };
  /* said against key, word by word (case, punctuation and hyphens aside): {words: [{text, got}]
     of the key, a hyphen kept on the word before it, got, of}; of counts the words of the longer
     one, so extra words cost too. */
  C.compare = function (key, said) {
    function split(text) {
      return C.clean(text).replace(/-/g, "- ").split(" ").filter(function (w) {
        return C.fold(w, true);
      });
    }
    function folded(list) { return list.map(function (w) { return C.fold(w, true); }); }
    var words = split(key), a = folded(words), b = folded(split(said)), t = [], i, j;
    for (i = a.length; i >= 0; i--) {
      t[i] = [];
      for (j = b.length; j >= 0; j--) {
        t[i][j] = i === a.length || j === b.length ? 0 :
          a[i] === b[j] ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
      }
    }
    var out = words.map(function (w) { return {text: w, got: false}; });
    for (i = 0, j = 0; i < a.length && j < b.length;) {
      if (a[i] === b[j]) {
        out[i].got = true;
        i++;
        j++;
      } else if (t[i + 1][j] >= t[i][j + 1]) i++;
      else j++;
    }
    return {words: out, got: t[0][0], of: Math.max(a.length, b.length)};
  };
  /* A list in an order of its own for seed, the same each time it is asked for. */
  C.shuffled = function (list, seed) {
    var out = list.slice(), s = seed % 2147483646 + 1;
    for (var i = out.length - 1; i > 0; i--) {
      s = s * 16807 % 2147483647;
      var j = s % (i + 1), kept = out[i];
      out[i] = out[j];
      out[j] = kept;
    }
    return out;
  };
  return C;
})();
