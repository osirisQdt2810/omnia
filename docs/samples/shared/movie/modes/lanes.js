/* ----- the two lanes: a block a word, on one scale; a dashed box is a pause the original has not ----- */
function drawLanes(box, i, how) {
  var line = lines[i], rate = how.rate || 1, long = (line.end - line.start) / rate, said = how.said || [];
  var spoken = said.filter(Boolean), from = spoken.length ? spoken[0][0] : 0;
  var took = spoken.length ? spoken[spoken.length - 1][1] - from : 0, whole = Math.max(long, took) || 1;
  if (mine !== i && !took) return;
  var lanes = el(box, "div", "mv-lanes"), pauses = how.pace ? how.pace.pauses : [];
  function lane(name, label, play, seconds) {
    if (play) icon(button(lanes, "mv-hear", "", play, label), "play");
    else el(lanes, "span");
    el(lanes, "span", "mv-lane-name", name);
    var bar = el(lanes, "div", "mv-lane");
    el(lanes, "span", "mv-lane-time", seconds ? seconds.toFixed(1) + " s" : "");
    return bar;
  }
  function piece(bar, tag, cls, a, b) {
    var one = el(bar, tag, cls);
    one.style.left = a / whole * 100 + "%";
    one.style.width = "calc(" + Math.max(0.5, (b - a) / whole * 100) + "% - 2px)";
    return one;
  }
  var film = lane("Original", "Play the original", function () { hushMine(); playOnce(i); }, long);
  line.words.forEach(function (_, n) {
    piece(film, "i", "", line.at[n] / rate, n + 1 < line.words.length ? line.at[n + 1] / rate : long);
  });
  var own = lane("You", "Play your recording", mine === i ? function () { playMine(own, said); } : null, took);
  said.forEach(function (when, n) {
    if (!when) return;
    var stop = pauses.filter(function (p) { return p[0] === n; })[0], after = said.slice(n + 1).filter(Boolean)[0];
    if (stop) piece(own, "s", "", when[0] - from - stop[1], when[0] - from).textContent = stop[1].toFixed(1);
    var gap = pauses.filter(function (p) { return p[0] === n + 1; })[0];
    var end = gap && after ? Math.min(when[1], after[0] - gap[1]) : when[1];
    piece(own, "i", slipped(how, n) ? "mv-slip" : "mv-right", when[0] - from, Math.max(end, when[0] + 0.05) - from);
  });
}
/* The sound of word n that was heard as another: [expected, heard], or nothing. */
function slipped(how, n) {
  return how && how.sounds ? how.sounds.slips.filter(function (s) { return s[0] === n; })[0] : null;
}
function playMine(lane, said) {
  hushMine();
  clip.halt();
  var blocks = lane.querySelectorAll("i"), k = 0;
  toShadowing("play", {}, function (r) {
    if (!r || !r.ok || !live) return;
    said.forEach(function (when) {
      if (!when) return;
      var one = blocks[k++];
      lights.push(setTimeout(function () { one.classList.add("mv-lit"); }, when[0] * 1000));
      lights.push(setTimeout(function () { one.classList.remove("mv-lit"); }, when[1] * 1000));
    });
  });
}
function hushMine() {
  lights.forEach(clearTimeout);
  lights = [];
  Array.prototype.forEach.call(root.querySelectorAll(".mv-lit"), function (b) { b.classList.remove("mv-lit"); });
}
