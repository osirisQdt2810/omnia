/* ----- the panel of the line at work ----- */
/* fields: its answer boxes; typed: what stands in them, kept when it is drawn again. */
var fields = [], typed = [], told = false, skip = -1, status = null, main = null;
function drawPanel(row, i, m) {
  var box = row.box, line = lines[i];
  var tools = el(box, "div", "mv-tools");
  drawTools(tools, m);
  if (mode === "shadow") { drawSaying(row, i, m); return; }
  if (m) drawAnswered(row, i, m);
  else if (mode === "dict") drawDictation(box, line);
  else drawGaps(row, line);
  if (!m) drawAsked(box);
  tellState();
}
function drawTools(tools, m) {
  /* How a line went stands where its play button was: the lanes play it. */
  var judged = mode === "shadow" && m && m.how && !rec && drawOverall(tools, m);
  if (judged) el(tools, "span", "mv-gapto");
  else playButton(tools, "mv-round");
  rateButton(tools);
  loopButton(tools, true);
  if (!judged) el(tools, "span", "mv-gapto");
  if (mode === "shadow" && lines[at].ipa) {
    button(tools, "mv-tool", "IPA", function () { showIpa = !showIpa; drawAgain(); }, "How it is said")
      .setAttribute("aria-pressed", String(showIpa));
  }
  viButton(tools);
  var n = el(tools, "span", "mv-count");
  el(n, "b", "", String(at + 1));
  el(n, "span", "", " / " + lines.length);
}
function drawDictation(box, line) {
  var ask = el(box, "div", "mv-ask"), many = line.words.filter(said).length;
  var area = answerBox(ask, "textarea", 0, "Write what you hear", "Write the line"), tally = el(ask, "span", "mv-words");
  area.rows = 1;
  function counted() {
    empty(tally);
    el(tally, "b", "", String(area.value.split(/\s+/).filter(said).length));
    el(tally, "span", "", " / " + many + (many === 1 ? " word" : " words"));
    area.style.height = "auto";
    if (area.scrollHeight) area.style.height = area.scrollHeight + 2 + "px";
  }
  area.addEventListener("input", counted);
  counted();
}
function drawGaps(row, line) {
  var en = el(row.box, "div", "mv-en mv-gaps");
  line.words.forEach(function (word, n) {
    if (n) en.appendChild(document.createTextNode(" "));
    var k = line.gaps.indexOf(n);
    if (k < 0) { row.words.push(el(en, "span", "mv-w", word)); return; }
    var part = EDGE.exec(word), slot = el(en, "span", "mv-slot", part[1]);
    var one = answerBox(slot, "input", k, "", line.gaps.length > 1 ? "Missing word " + (k + 1) + " of " + line.gaps.length : "The missing word");
    one.type = "text";
    one.style.width = Math.max(5, part[2].length + 3) + "ch";
    slot.appendChild(document.createTextNode(part[3]));
    row.words.push(null);
  });
}
/* Under what is asked: Check (Skip, for an empty box), the eye, and Next, which leaves it for later. */
function drawAsked(box) {
  status = el(box, "div", "mv-say");
  status.setAttribute("aria-live", "polite");
  var acts = el(box, "div", "mv-acts");
  main = button(acts, "mv-go", "Check", press);
  icon(button(acts, "mv-tool", "", giveUp, mode === "fill" ? "Show the words: they then count as missed"
    : "Show the line: it then counts as missed"), "eye");
  if (left().length > 1) icon(button(acts, "mv-link", "Next", next), "go");
}
function drawAnswered(row, i, m) {
  var box = row.box;
  status = el(box, "div", "mv-say");
  status.setAttribute("aria-live", "polite");
  drawWords(el(box, "div", "mv-en"), row, i, m, mode);
  if (m.right === false) el(box, "div", "mv-given", givenText(m));
  drawVi(box, lines[i]);
  drawNext(el(box, "div", "mv-acts mv-end"));
}
function drawNext(acts, quiet) {
  var b = button(acts, "mv-go" + (quiet ? " mv-quiet" : ""), left().length ? "Next" : "See result", press);
  icon(b, "go");
  if (!quiet) main = b;
  return b;
}
/* An answer box, number k of the line's. */
function answerBox(parent, tag, k, hint, label) {
  var mine = el(parent, tag, "mv-field tappable");
  fields[k] = mine;
  mine.value = typed[k] || "";
  mine.placeholder = hint;
  mine.setAttribute("aria-label", label);
  ["autocomplete", "autocapitalize", "autocorrect"].forEach(function (name) { mine.setAttribute(name, "off"); });
  mine.setAttribute("spellcheck", "false");
  mine.addEventListener("click", function (ev) { ev.stopPropagation(); });
  /* What is typed is the box's own: no key of it reaches the app's shortcuts. */
  ["keydown", "keypress", "keyup"].forEach(function (kind) {
    mine.addEventListener(kind, function (ev) { ev.stopPropagation(); });
  });
  mine.addEventListener("focus", function () { steps.keyboard(true); });
  mine.addEventListener("blur", function (ev) {
    if (fields[k] === mine && fields.indexOf(ev && ev.relatedTarget) < 0) steps.keyboard(false);
  });
  mine.addEventListener("input", function () {
    typed[k] = mine.value;
    if (skip >= 0) { skip = -1; main.textContent = "Check"; }
    if (told) return;
    told = true;
    hearing = false;
    tellState();
    tell("typing");
  });
  return mine;
}
function letGo() {
  steps.keyboard(false);
  fields = [];
  status = main = null;
}
/* The keyboard to the first empty box on a computer; on a phone it would hide the film. */
function focus() {
  if (!fields.length || !LIVE) return;
  (fields.filter(function (f) { return !f.value; })[0] || fields[0]).focus({preventScroll: true});
}
/* The current line once more, with what is typed in it. */
function drawAgain() {
  var typing = steps.typing();
  drawRow(at);
  if (typing) focus();
}
/* What the current line says of itself: whose turn it is, the microphone, the verdict. */
function tellState() {
  if (!status) return;
  var m = mark(at), text = "";
  if (RECORDS && mode === "shadow" && !hearing && !saidAgain && (rec || !m)) {
    status.textContent = recordSays();
    status.className = "mv-say" + (rec === "listening" || rec === "recording" ? " mv-yours" : "");
    return;
  }
  if (saidAgain) text = "Say it again";
  else if (hearing) text = "Listening";
  else if (m && typeof m.right === "boolean") text = verdict(m);
  /* With Voice on, only once the microphone hears: a line said before that is lost. */
  else if (mode === "shadow" && phase === "ask" && !steps.voice) text = "Your turn: say it";
  status.textContent = text;
  status.className = "mv-say" + (hearing || saidAgain ? " mv-mic" : m ? "" : " mv-yours");
}
function verdict(m) {
  if (m.right) return "\u2713 Correct";
  if (m.shown) return "\u2717 Shown: counts as missed";
  var words = (m.ok || []).filter(function (ok) { return ok !== null; });
  return "\u2717 " + words.filter(Boolean).length + " of " + words.length + (words.length === 1 ? " word" : " words");
}
