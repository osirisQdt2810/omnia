/* ----- above and under the notebook: the title, the switches, the notes, the buttons ----- */
var switches = {};
function drawHead() {
  var head = $("dn-head"), top = el(null, "div", "dn-row"), names = head.querySelector(".dn-row");
  head.insertBefore(top, names);
  var which = note.tape.split("\u00b7").pop().trim();
  el(top, "span", "dn-kind dn-big", "Copy " + (lines.length === 1 ? "1 line" : lines.length + " lines") + (which ? " \u00b7 " + which : ""));
  el(top, "span", "dn-space");
  icon(button(top, "dn-pill", "Guide / Settings", study), "down");
  switches.score = el(top, "span", "dn-score");
  el(names, "span", "dn-space");
  if (!BACK) [["voice", "Voice", "Voice Answer on this card"], ["auto", "Auto", "Auto Flip on this card"]].forEach(function (s) {
    switches[s[0]] = button(names, "dn-switch", s[1], function () { steps.turn(s[0], switched); });
    switches[s[0]].title = s[2];
  });
  if (switches.auto) switches.left = el(switches.auto, "span", "dn-left");
  drawScore();
}
function drawSwitched() {
  if (!switches.voice) return;
  switches.voice.setAttribute("aria-pressed", String(steps.voice));
  switches.auto.setAttribute("aria-pressed", String(steps.auto));
  switches.voice.classList.toggle("dn-hide", !steps.omnia);
}
function drawLeft(n) { if (switches.left) switches.left.textContent = n === null ? "" : n + " s"; }
function drawScore() {
  var right = lines.filter(function (_, i) { return state.done[i] && tally(i).share === 1; }).length;
  switches.score.textContent = right + "/" + lines.length + " correct";
  var task = $("dn-task"), many = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"][lines.length] || lines.length;
  if (BACK || finished) task.textContent = "Read your lines once more" + (LIVE ? ", then change the tape." : ".");
  else if (state.every && SET.write !== "every") task.textContent = "You knew the phrases last time: now write every word.";
  else if (!task.getAttribute("data-own")) {
    task.textContent = (lines.length === 1 ? "One sentence is read" : many + " sentences are read") + (root.classList.contains("dn-bare") ? ". " : " about the picture. ")
      + (state.every ? "Write " + (lines.length === 1 ? "it" : "each one") + " word for word." : "Write the missing words.");
  }
}
/* A word with Vietnamese signs in it: the keyboard is still on Vietnamese. */
function drawKeyboardNote(parent) {
  var mac = /Mac|iP/.test(window.navigator && window.navigator.platform || ""), box = el(parent, "div", "dn-sticky");
  box.setAttribute("role", "status");
  box.appendChild(document.createTextNode("Vietnamese keyboard on? Switch to "));
  el(box, "kbd", "", mac ? "ABC" : "E");
  box.appendChild(document.createTextNode(" before you write "));
  var keys = el(box, "span", "dn-nowrap");
  keys.appendChild(document.createTextNode("("));
  el(keys, "kbd", "", mac ? "control" : "Ctrl");
  keys.appendChild(document.createTextNode(" + "));
  el(keys, "kbd", "", mac ? "space" : "Shift");
  keys.appendChild(document.createTextNode(")."));
}
/* What stands over the page: the result, or the note on the keyboard; under it, the question. */
function drawNotes() {
  var top = root.querySelector(".dn-notes"), under = root.querySelector(".dn-under");
  empty(top);
  empty(under);
  if (BACK || finished) drawResult(top);
  else if (viet && !root.classList.contains("dn-phone")) drawKeyboardNote(top);
  if (asking() && !finished) {
    var slip = el(under, "div", "dn-slip"), row;
    el(slip, "h2", "", "Which line fits the picture?");
    row = el(slip, "div", "dn-letters");
    lines.forEach(function (line, i) { button(row, "dn-pick dn-big", line.name, function () { pick(i); }, "Line " + line.name); });
    var view = root.classList.contains("dn-phone") ? set : root.querySelector(".dn-scroll");
    view.scrollTop = view.scrollHeight || 0;
  }
  place();
}
function drawFoot() {
  var foot = root.querySelector(".dn-foot"), rest = open(), ended = BACK || finished, b;
  empty(foot);
  if (sure) {
    var ask = el(foot, "div", "dn-pop dn-sure"), two;
    ask.setAttribute("role", "dialog");
    el(ask, "p", "", (rest.length === 1 ? "1 line is" : rest.length + " lines are") + " still open. What is not written counts as missed.");
    two = el(ask, "div", "dn-two");
    button(two, "dn-button", "Keep writing", function () { sure = false; drawFoot(); focusBox(); });
    button(two, "dn-button dn-main dn-big", "Next tape", pressMain);
  }
  b = button(foot, "dn-button", "", function () { step(-1); }, "Line above");
  icon(b, "left");
  b.disabled = !at;
  if (ended || over()) button(foot, "dn-button", "Hear it all", function () { playWhole(0); });
  else {
    b = button(foot, "dn-button", state.skipped[at] || rest.length === 1 && !state.done[at] ? "Show line" : "Skip line", pressSkip);
    b.disabled = !!state.done[at];
  }
  if (!ended || LIVE) icon(button(foot, "dn-button dn-main dn-big" + (over() ? " dn-ready" : ""), over() && !ended ? "See your tape" : "Next tape", pressMain), "right");
  else el(foot, "span", "dn-turn", BACK ? "Grade it with Anki's buttons." : "Turn the card over to grade it.");
  b = button(foot, "dn-button", "", function () { step(1); }, "Line below");
  icon(b, "right");
  b.disabled = at >= lines.length - 1;
}
