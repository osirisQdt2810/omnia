/* ----- a word, or a phrase, looked up ----- */
/* A click on a word shows its meaning, a drag over several the phrase's; beside the words a click
   plays the line, as ever. With Omnia the meaning is asked for; else the line's Vietnamese stands. */
var TAP = setting("player", "tap", CFG.TAP) !== false, dragged = null, swallow = false, asks = 0, pop = null;
var WHOLE = "The whole line";   /* whose Vietnamese stands where the word's own is not known */
function lookable() { return TAP && (mode === "subs" || mode === "chat" || BACK); }
function takesTaps(span, i, n) {
  span.classList.add("mv-tapped");
  span.addEventListener("click", function (ev) {
    ev.stopPropagation();
    if (swallow) { swallow = false; return; }
    look(i, n, n);
  });
  span.addEventListener("pointerdown", function (ev) {
    if (ev.button) return;
    dragged = {line: i, from: n, to: n, live: ev.pointerType === "mouse"};
    var mine = dragged;
    /* A finger may be scrolling: only one that stays picks words. */
    if (!mine.live) mine.wait = setTimeout(function () { mine.live = true; paint(); }, 340);
  });
}
function wordUnder(ev) {
  var under = document.elementFromPoint && document.elementFromPoint(ev.clientX, ev.clientY);
  return under && dragged ? drawn[dragged.line].words.indexOf(under) : -1;
}
function paint() {
  var d = dragged, low = Math.min(d.from, d.to), high = Math.max(d.from, d.to);
  drawn[d.line].words.forEach(function (w, n) { if (w) w.classList.toggle("mv-pick", n >= low && n <= high); });
}
function unpaint() {
  Array.prototype.forEach.call(root.querySelectorAll(".mv-pick"), function (w) { w.classList.remove("mv-pick"); });
}
function dragTo(ev) {
  if (!dragged) return;
  if (!dragged.live) { stopDrag(); return; }
  var n = wordUnder(ev);
  if (n < 0 || n === dragged.to) return;
  dragged.to = n;
  paint();
}
function stopDrag() {
  if (dragged) clearTimeout(dragged.wait);
  dragged = null;
}
function dropDrag() {
  var d = dragged;
  stopDrag();
  if (!d || !d.live || d.from === d.to) return;
  swallow = true;   /* the click that ends the drag */
  setTimeout(function () { swallow = false; }, 0);
  look(d.line, Math.min(d.from, d.to), Math.max(d.from, d.to));
}
function look(i, from, to) {
  var line = lines[i], one = from === to;
  var text = line.words.slice(from, to + 1).join(" ").replace(/^[^A-Za-z0-9\u00c0-\u024f]+|[^A-Za-z0-9\u00c0-\u024f]+$/g, "");
  closeLook();
  if (!text) return;
  hold();
  clip.halt();
  asks += 1;
  drawn[i].words.forEach(function (w, n) { if (w) w.classList.toggle("mv-pick", n >= from && n <= to); });
  pop = el($("mv-work"), "div", "mv-pop");
  pop.line = line;
  pop.at = [i, from];
  pop.addEventListener("click", function (ev) { ev.stopPropagation(); });   /* a click beside it closes it */
  pop.setAttribute("role", "dialog");
  pop.setAttribute("aria-label", text);
  var top = el(pop, "div", "mv-pop-top");
  el(top, "b", "", text);
  el(top, "i", "", one && line.ipa && line.ipa[from] ? "/" + line.ipa[from] + "/" : "");
  if (LIVE && facts) icon(button(top, "mv-tool", "", function () { hearWord(text); }, "Hear it"), "say");
  icon(button(top, "mv-tool", "", closeLook, "Close"), "close");
  pop.said = el(pop, "div", "mv-meaning");
  pop.from = el(pop, "p", "mv-from-where");
  meant({vi: line.vi}, line.vi ? WHOLE : "");
  var acts = el(pop, "div", "mv-pop-acts");
  icon(button(acts, "mv-link", "Play the line", function () { closeLook(); touched = 0; playOnce(i); }), "play", true);
  placeLook(i, from);
  askMeaning(line, i, text);
}
function askMeaning(line, i, text) {
  var mine = String(asks), around = [i - 2, i - 1, i + 1, i + 2].filter(function (n) { return lines[n]; }).map(function (n) { return lines[n].en; });
  steps.to("scene_player", "look", {text: text, line: line.en, around: around, ask: mine}, function (r) {
    if (!pop || mine !== String(asks) || !r || !r.ok) return;
    if (r.mine) meant({vi: r.mine.meaning}, "In your cards: " + r.mine.source);
    else if (r.asking) meant({vi: ""}, "Looking it up\u2026");
    else answered(r);
  });
}
function answered(d) {
  if (d.error) meant({vi: pop.line.vi}, WHOLE + ". " + d.error);
  else meant(d, "From your text model");
}
/* What it means, and who says so. */
function meant(says, source) {
  empty(pop.said);
  if (says.vi) el(pop.said, "p", "", says.vi).setAttribute("lang", "vi");
  if (says.en) el(pop.said, "p", "", says.en);
  pop.from.textContent = source;
  placeLook(pop.at[0], pop.at[1]);   /* it is as tall as what it says */
}
/* Under the word, or over it (over the picture, in a low window), or at the foot of a narrow card. */
function placeLook(i, from) {
  var work = $("mv-work"), word = drawn[i].words[from];
  if (!work.getBoundingClientRect || !word) return;
  var all = work.getBoundingClientRect(), small = all.width < 620;
  if (small || word.getBoundingClientRect().bottom - all.top + 14 + pop.offsetHeight > all.height)
    list.scrollTop = Math.max(0, drawn[i].box.offsetTop - 6);   /* the line on top, the room under it */
  if (small) return;
  var r = word.getBoundingClientRect(), under = r.bottom - all.top + 8;
  pop.style.left = Math.max(12, Math.min(all.width - pop.offsetWidth - 12, r.left - all.left - 14)) + "px";
  pop.style.top = (under + pop.offsetHeight < all.height - 6 ? under : Math.max(6 - all.top, r.top - all.top - pop.offsetHeight - 8)) + "px";
}
function closeLook() {
  if (!pop) return;
  pop.parentNode.removeChild(pop);
  pop = null;
  unpaint();
}
/* The line once, and the film stays there. */
function playOnce(i) {
  if (at !== i && !BACK) at = i;
  playLine(i, function () { /* it stays on the line */ });
  light(i);
}
/* Word Sound: a file that is there plays at once; one being made is told by an event. */
function hearWord(text) {
  steps.to("word_sound", "say", {text: text, lang: "en"}, function (r) { if (r && r.file) playSound(r.file); });
}
function playSound(file) {
  var sound = document.createElement("audio");
  sound.src = file;
  sound.play();
}
listen(window, "omnia:word-sound", function (ev) {
  var made = ev.detail || {};
  if (pop && made.file && pop.getAttribute("aria-label") === made.text) playSound(made.file);
});
listen(document, "pointermove", dragTo);
listen(document, "pointerup", dropDrag);
listen(document, "pointercancel", stopDrag);
/* The page hears Scene Player and the other features of the film. */
window.omniaScene = {take: function (message) {
  var d = message || {};
  if (!live) return;
  if (d.type === "meaning" && pop && d.ask === String(asks)) answered(d);
  else if (d.type === "take") heardTake(d);
  else if (d.type === "chat") hearChat(d);
}};
