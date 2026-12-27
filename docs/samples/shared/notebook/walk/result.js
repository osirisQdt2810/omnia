/* ----- how the tape went ----- */
/* The grade is Omnia's where it gives one; else the card suggests a button by its own two shares. */
function gradeOf(share) { return share >= CFG.GOOD_FROM ? "Good" : share >= CFG.HARD_FROM ? "Hard" : "Again"; }
function drawResult(parent) {
  var count = tally(), graded = BACK && state.grade, name = graded || gradeOf(count.share), missed = [];
  var slip = el(parent, "div", "dn-slip" + (name === "Good" || name === "Easy" ? "" : " dn-warn")), says;
  el(slip, "h2", "", count.own + " of " + count.all + (count.all === 1 ? " word" : " words") + " on your own");
  says = el(slip, "p", "", graded ? "This card is graded " : "Suggested button: ");
  el(says, "b", "", name);
  says.appendChild(document.createTextNode(", " + Math.round(count.share * 100) + "% of the words."));
  if (state.picked !== null && lines[note.fits]) {
    var fits = lines[note.fits].name;
    says.appendChild(document.createTextNode(state.picked === note.fits ? " The picture: " + fits + ", right." : " The picture: you chose " + lines[state.picked].name + ", it is " + fits + "."));
  }
  lines.forEach(function (line, i) {
    if (tally(i).share < 0.5) missed.push([i, "line " + line.name]);
    else line.words.forEach(function (word, n) { if (!mark(i, n).given && !own(mark(i, n))) missed.push([i, word.text]); });
  });
  if (!missed.length) return;
  var row = el(slip, "div", "dn-chips");
  el(row, "span", "", "Hear again:");
  missed.slice(0, 8).forEach(function (one) {
    icon(button(row, "dn-chip dn-hand", one[1], function () { pressLine(one[0]); }, "Play line " + lines[one[0]].name), "hear", true);
  });
}
/* "Next tape" on the back presses the button the card is worth: Omnia sees to the grade. */
function nextCard() {
  if (!LIVE || ended) return;
  ended = true;
  pycmd("ease" + ({Again: 1, Hard: 2, Good: 3, Easy: 4}[state.grade || gradeOf(tally().share)] || 3));
}
