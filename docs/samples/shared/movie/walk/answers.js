/* ----- answers ----- */
/* Keep what line i came to. ``given``: what was heard, or what stands in each box; ``right``: as
   Omnia judged what it heard, or undefined: judged here. */
function take(i, given, right, said) {
  var line = lines[i], fill = mode === "fill", ok;
  if (!fill) ok = SampleWords.compare(line.words, given || "").ok;
  else if (Array.isArray(given)) {
    ok = missing(line).map(function (word, k) {
      return SampleWords.same(word, given[k] || "");
    });
    given = given.join("").trim() ? missing(line).map(function (_, k) { return (given[k] || "").trim() || "\u2026"; }).join(", ") : "";
  } else ok = right ? missing(line).map(function () { return true; }) : SampleWords.compare(missing(line), given || "").ok;
  if (typeof right !== "boolean") right = ok.indexOf(false) < 0;
  state.marks[mode][i] = {text: String(given || "").trim(), ok: ok, right: right, said: said};
  save();
  return right;
}
function written() { return mode === "fill" ? fields.map(function (f) { return f.value; }) : fields[0] ? fields[0].value : ""; }
function answer(given, expired, shown) {
  if (mark(at) || place(at) < 0) return;
  if (mode === "shadow") {   /* its text is on screen: there is no answer to show */
    state.marks.shadow[at] = {text: "", ok: null, right: null, said: false};
    save();
    next();
    return;
  }
  var i = at, ms = phase === "ask" ? Date.now() - since : 0, right = take(i, given, undefined, false);
  if (shown) { state.marks[mode][i].shown = true; save(); }
  tell("answer", {index: place(i), text: [].concat(given).join(" ").trim(), option: null, right: right, elapsed_ms: ms, expired: expired});
  leave();
  clip.halt();
  drawRow(i);
  centre();
  show();
}
/* The eye: the line is shown, and counts as missed whatever was typed. */
function giveUp() { answer(mode === "fill" ? [] : "", false, true); }
/* Enter and the main button: Check, then Next. An empty box asks once more, as Skip: an answer
   is kept for good. Two presses within 0.4 s are one. */
function press() {
  if (mode === "quiz" && Date.now() - pressed >= 400) { pressed = Date.now(); pressQuiz(); return; }
  if (!ASKING[mode] || Date.now() - pressed < 400) return;
  pressed = Date.now();
  var given = written();
  if (RECORDS && mode === "shadow" && place(at) >= 0) {   /* the button that stands out */
    if (rec || !mark(at) || main && main.classList.contains("mv-go") && weak(mark(at)) && !mark(at).done) pressRecord();
    else next();
    return;
  }
  if (mark(at) || place(at) < 0) next();
  else if (mode === "shadow") answer("", false);
  else if (![].concat(given).join("").trim() && skip !== at) {
    skip = at;
    main.textContent = "Skip";
    fields[0].placeholder = mode === "fill" ? "" : "No answer yet";
    focus();
  } else answer(given, false);
}
/* Enter in a box: the next empty one of the line, or Check. */
function enter(field) {
  var after = fields.slice(fields.indexOf(field) + 1).filter(function (f) { return !f.value.trim(); })[0];
  if (after && field.value.trim()) after.focus({preventScroll: true});
  else press();
}
