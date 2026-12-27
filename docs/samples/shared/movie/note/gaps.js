/* ----- the missing words of Fill in ----- */
var SKIP = " that this these those with from have what when where which would could should there their they them then than your yours about into just like been were will because really very some much many here ";
var EDGE = /^([^A-Za-z0-9\u00c0-\u024f]*)(.*?)([^A-Za-z0-9\u00c0-\u024f]*)$/;
function chance(seed) {
  var h = 2166136261;
  for (var i = 0; i < seed.length; i++) { h ^= seed.charCodeAt(i); h = Math.imul(h, 16777619); }
  return (h >>> 0) / 4294967296;
}
/* The places of the words line i misses, the same each time for a note: one in a short line, two
   or three in a longer one, never two side by side. None: a line too short to miss one. */
function gapsOf(line, i) {
  if (line.words.length < 2) return [];
  var telling = [];
  line.words.forEach(function (w, n) {
    var bare = w.toLowerCase().replace(/\u2019/g, "'").replace(/[^a-z'\u00c0-\u024f]/g, "");
    if (bare.length < 4 || bare.indexOf("'") >= 0 || SKIP.indexOf(" " + bare + " ") >= 0) return;
    telling.push({at: n, key: chance(note.id + i + ":" + n + bare)});
  });
  var many = setting("player", "gaps", CFG.GAPS) === "one" || line.words.length < 6 ? 1 : line.words.length < 10 ? 2 : 3;
  return telling.sort(function (a, b) { return a.key - b.key; }).reduce(function (chosen, word) {
    var beside = chosen.some(function (n) { return Math.abs(n - word.at) < 2; });
    return chosen.length < many && !beside ? chosen.concat(word.at) : chosen;
  }, []).sort(function (a, b) { return a - b; });
}
/* The word at n without its marks. */
function bareWord(line, n) { return EDGE.exec(line.words[n])[2]; }
