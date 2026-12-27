/* ----- the (i): how to study in this mode ----- */
var STUDY = {
  listen: ["Following speech with nothing to read.", ["Play the scene once and only listen.", "Play it again. Who wants what?", "Click a line only when you are lost."],
    "Play that line three times, then the line before it.", "You can say what happened without looking."],
  subs: ["Joining the sound to the words.", ["Read along once at normal speed.", "Look up the words you do not know.", "Hide the Vietnamese and play it again."],
    "Slow the scene to 0.75\u00d7, then go back to 1\u00d7.", "You no longer look at the Vietnamese."],
  shadow: ["Pace, linking and clear sounds.", ["Hear the line twice before you speak.", "Say it with the actor's rhythm, not word by word.", "Say it again with one thing better."],
    "Take the hard half of the line alone, then the whole line.", "Your pauses stand where the actor's do."],
  dict: ["Hearing the small words.", ["Play the line, then write all of it.", "Use the number of words to find what is missing.", "Read your sentence: is it correct English?"],
    "The words you missed are usually short ones. Listen for them again.", "You write most lines after one play."],
  fill: ["Catching the words that carry the meaning.", ["Read the line before it plays.", "Guess the missing words, then listen."],
    "Say the whole line aloud with the right words.", "You guess most words before you hear them."],
  quiz: ["What people mean, not only what they say.", ["Watch the scene once, then read a question.", "Choose before you ask for a hint.", "Read why, even when you were right."],
    "The hint plays the line that holds the answer. Listen to how it is said.", "You answer without a hint."],
  chat: ["Saying what you think, in your own words.", ["Answer in two or three sentences.", "Use one phrase from the scene.", "Read the better version aloud before you go on."],
    "Ask for a hint, then try again without your first language.", "You keep talking without stopping to translate."]};
var reading = null;
function study() {
  var says = STUDY[mode], name = MODES.filter(function (m) { return m[0] === mode; })[0];
  if (!says || reading) return;
  reading = el(root, "div", "mv-sheet");
  reading.addEventListener("click", function (ev) { if (ev.target === reading) closeStudy(); });
  var page = el(reading, "div", "mv-page"), top = el(page, "div", "mv-page-top");
  page.setAttribute("role", "dialog");
  page.setAttribute("aria-label", "How to study this");
  el(top, "h2", "", "How to study: " + name[1]);
  var close = button(top, "mv-ctl", "", closeStudy, "Close");
  icon(close, "close");
  [["What it trains", says[0]], ["How to do it", says[1]], [mode === "chat" ? "If you cannot find the words" : mode === "quiz" ? "If you are not sure" : "If you miss a line", says[2]], ["Ready for the next one when", says[3]]].forEach(function (part) {
    el(page, "h3", "", part[0]);
    if (!Array.isArray(part[1])) { el(page, "p", "", part[1]); return; }
    var steps = el(page, "ul");
    part[1].forEach(function (step) { el(steps, "li", "", step); });
  });
  tell("reading", {on: true});
  wait(true);
  if (LIVE) close.focus();
}
function closeStudy() {
  if (!reading) return;
  root.removeChild(reading);
  reading = null;
  tell("reading", {on: false});
  wait(false);
}
