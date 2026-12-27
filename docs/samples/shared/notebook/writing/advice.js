/* ----- what is said of a wrong word: one useful sentence, never the word itself ----- */
var ALIKE = ["there their they're", "to too two", "hear here", "see sea", "for four", "by buy bye", "one won", "right write", "wear where", "stair stare",
  "stairs stares", "pair pear", "sale sail", "sales sails", "road rode", "peace piece", "weight wait", "whole hole", "son sun", "eight ate", "past passed",
  "aloud allowed", "brake break", "flour flower", "plane plain", "meet meat", "your you're", "who's whose", "male mail", "board bored", "knew new", "no know",
  "are our", "through threw", "week weak", "tied tide", "tail tale", "hall haul", "aisle isle"].map(function (s) { return s.split(" "); });
/* How many letters are to be changed, added or left out to make a of b. */
function away(a, b) {
  var row = [], i, j;
  for (j = 0; j <= b.length; j++) row.push(j);
  for (i = 1; i <= a.length; i++) {
    var next = [i];
    for (j = 1; j <= b.length; j++) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1));
    row = next;
  }
  return row[b.length];
}
function plain(word) { return String(word).toLowerCase().replace(/[\u2018\u2019\u02bc`]/g, "'"); }
/* ``rest``: the words of the line still to be written after this one. */
function advice(word, given, rest) {
  var asked = SampleWords.forms(word)[0] || "", said = SampleWords.forms(given)[0] || "", names = [plain(word), plain(given)];
  if (ALIKE.some(function (group) { return group.indexOf(names[0]) >= 0 && group.indexOf(names[1]) >= 0; })) return "It sounds like that, but it is another word.";
  var both = asked.length < said.length ? [asked, said] : [said, asked], more = both[1].slice(both[0].length);
  if (both[0] && both[1].indexOf(both[0]) === 0 && /^(s|es|d|ed|ing|er|ly)$/.test(more)) return "The start is right. Listen to how it ends.";
  if (rest.some(function (w) { return SampleWords.same(w, given); })) return "That word comes later. One is missing before it.";
  var n = away(asked, said);
  return n === 1 ? "One letter is off." : n === 2 && asked.length > 5 ? "Close: two letters are off." : "Not this word. Listen again.";
}
/* Signs only a Vietnamese keyboard makes, in a word that is not the one asked. */
var VIETNAMESE = /[\u0103\u00e2\u0111\u00ea\u00f4\u01a1\u01b0\u00e0\u00e1\u00e3\u00e8\u00e9\u00ec\u00ed\u0129\u00f2\u00f3\u00f5\u00f9\u00fa\u0169\u00fd\u1ea1-\u1ef9]/i;
function isVietnamese(word, given) {
  var said = String(given).normalize ? String(given).normalize("NFC") : String(given);
  return VIETNAMESE.test(said) && !SampleWords.same(word, said);
}
/* "he" where the line says "he's": the first half of "he is", so the box waits for the rest. */
function begun(word, given) {
  var said = SampleWords.forms(given)[0];
  if (!said || SampleWords.same(word, given)) return false;
  return /['\u2019]/.test(word) && !/s'$/.test(plain(word)) ? SampleWords.forms(word).slice(1).some(function (form) { return form.indexOf(said) === 0; })
    : /-/.test(word) && (SampleWords.forms(word)[0] || "").indexOf(said) === 0;
}
