/* ----- the player: one stretch of the note's sound, or all of it ----- */
var RATES = [1, 0.9, 0.75, 0.5];
var media = $("dn-audio") && $("dn-audio").querySelector("audio, video"), whole = false, frame = 0, wasOn = null;
var NO_SOUND = "This app cannot play the sound of this note.";
var clip = SampleStretch(media, {tail: CFG.LINE_TAIL_MS / 1000, blocked: function () { root.classList.add("dn-tap"); drawKeys(); }});
clip.rate(Number(setting("speed", CFG.SPEED)) || 1);
function lengthOf() { return Math.max(media && media.duration > 0 ? media.duration : 0, lines.length ? lines[lines.length - 1].end : 0); }
/* Which part of the tape time t lies in. */
function partAt(t) {
  var found = 0;
  lines.forEach(function (line, i) { if (line.from <= t) found = i; });
  return found;
}
function playLine(from) {
  whole = false;
  root.classList.remove("dn-tap");
  if (!state.done[at]) {
    state.plays[at] = (state.plays[at] || 0) + 1;
    save();
  }
  quiet();
  clip.stretch(from === undefined ? lines[at].start : from, lines[at].end, heard);
  drawTools();
  beat();
}
/* The whole tape, from t on; then the line at work waits as before. */
function playWhole(t, done) {
  quiet();
  whole = true;
  clip.halt();
  clip.play(t || 0);
  stopWhole = done || null;
  beat();
}
var stopWhole = null;
function stopPlaying() {
  clip.drop();
  clip.halt();
  beat();
}
/* The big button: plays the line, stops it, and goes on where it stopped. */
function pressPlay() {
  var t = clip.now(), line = lines[at];
  if (clip.on()) clip.halt();
  else if (whole && t > 0 && t < lengthOf() - 0.1) { clip.start(); }
  else if (clip.ending()) clip.start();
  else playLine();
  beat();
}
function pressBack() {
  if (whole && clip.on()) { clip.back(SET.back); return; }
  playLine(Math.max(lines[at].start, Math.min(clip.now(), lines[at].end) - SET.back));
}
function pressSpeed() {
  clip.rate(RATES[(RATES.indexOf(clip.rate()) + 1) % RATES.length]);
  drawKeys();
}
/* ----- how the player looks ----- */
function drawPlayer() {
  var player = $("dn-player");
  player.innerHTML = PLANT;
  var panel = el(player, "div", "dn-panel"), box = el(panel, "div", "dn-tape");
  box.innerHTML = CASSETTE;
  var label = box.querySelector(".dn-label-text");
  if (label) label.textContent = note.tape;
  el(panel, "div", "dn-strip");
  el(panel, "div", "dn-clock dn-big");
  el(panel, "div", "dn-keys");
}
function drawStrip() {
  var strip = root.querySelector(".dn-strip"), now = clip.on() && whole ? partAt(clip.now()) : at;
  empty(strip);
  lines.forEach(function (line, i) {
    var begun = state.marks[i].some(function (m) { return !m.given && !waits(m); });
    var b = button(strip, "dn-part dn-big" + (state.done[i] ? " dn-done" : begun ? " dn-begun" : "") + (i === now ? " dn-now" : ""), "", function () { pressLine(i); }, "Part " + line.name);
    el(b, "span", "dn-mark", line.name);
    b.style.flexGrow = String(Math.max(0.5, line.end - line.from));
    if (state.done[i] && tally(i).share === 1) icon(b, "check");
  });
  el(strip, "i", "dn-needle");
  drawNeedle();
}
function drawKeys() {
  var keys = root.querySelector(".dn-keys"), on = clip.on();
  empty(keys);
  icon(button(keys, "dn-key dn-go dn-big" + (on ? " dn-in" : ""), on ? "Pause" : "Play part " + lines[at].name, pressPlay), on ? "pause" : "play", true);
  button(keys, "dn-key dn-big", "\u2212" + SET.back + "s", pressBack, "Back " + SET.back + " seconds");
  button(keys, "dn-key dn-big", clip.rate() + "\u00d7", pressSpeed, "Speed of the tape");
  var all = button(keys, "dn-key dn-big", "", function () { playWhole(0); }, "Whole track");
  el(all, "span", "dn-wide", "Whole track");
  el(all, "span", "dn-short", "All");
}
function clock(t) { return Math.floor(t / 60) + ":" + ("0" + Math.floor(t % 60)).slice(-2); }
function drawNeedle() {
  if (!lines.length) return;
  var t = clip.on() || clip.now() > 0 ? clip.now() : lines[at].start, i = whole || !clip.ending() && clip.on() ? partAt(t) : at, line = lines[i];
  var part = root.querySelectorAll(".dn-part")[i], needle = root.querySelector(".dn-needle"), time = root.querySelector(".dn-clock"), all = lengthOf();
  if (!part || !needle) return;
  if (t < line.start || t > line.end + 1) t = Math.max(line.start, Math.min(t, line.end));
  needle.style.left = (part.offsetLeft || 0) + (part.offsetWidth || 0) * Math.min(1, Math.max(0, (t - line.start) / (line.end - line.start))) + "px";
  time.textContent = clock(t);
  el(time, "small", "", "/ " + clock(all));
  [].forEach.call(root.querySelectorAll(".dn-wound"), function (reel, n) { reel.setAttribute("r", String(n ? 14 + 11 * t / all : 25 - 11 * t / all)); });
}
/* Whenever the sound moves. */
function beat() {
  if (!live || !lines.length) return;
  clip.beat();
  var on = clip.on();
  if (whole && media && media.ended) {
    var run = stopWhole;
    whole = false;
    stopWhole = null;
    if (run) run();
  }
  if (on !== wasOn) {
    wasOn = on;
    root.classList.toggle("dn-playing", on);
    if (on) root.classList.remove("dn-tap");
    drawKeys();
    drawTools();
    drawStrip();
  } else if (whole && on && !root.querySelectorAll(".dn-part")[partAt(clip.now())].classList.contains("dn-now")) drawStrip();
  else drawNeedle();
  if (on && window.requestAnimationFrame) {
    window.cancelAnimationFrame(frame);
    frame = window.requestAnimationFrame(beat);
  }
}
