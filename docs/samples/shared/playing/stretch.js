/* One stretch of a sound or a film played: from a line's start to its end, again and again, at a
   speed of its own (the pitch kept, as the browser does). For any card with an <audio> or <video>
   it plays itself; how it looks is the card's. scripts/dev/sample_blocks.py copies this block: edit
   it here, never in a sample.
   var clip = SampleStretch(media, {tail, blocked()}): ``tail``: seconds played past a stretch's
   end, so its last sound is not cut; ``blocked``: the app waits for a tap before it plays.
   play(t) from t on; stretch(start, end, done) once, or as often as repeat(n) asks (-1: until
   repeat(0)), then done(); hold({start, end}) over and over until hold(null); on(), start(), halt(),
   drop() forgets the stretch; back(s); rate(value); now(); ending() whether a stretch plays.
   The card calls beat() whenever the media says its time moved. */
function SampleStretch(media, options) {
  "use strict";
  var o = options || {}, REST = 450;   /* between two plays of a stretch that repeats, in ms */
  var speed = 1, stopAt = null, onStop = null, times = 0, held = null, timer = 0, clip = {};
  function past(end) { return media && media.ended || clip.now() >= end + (o.tail || 0); }
  clip.now = function () { return media ? media.currentTime || 0 : 0; };
  clip.on = function () { return !!media && media.paused === false; };
  clip.ending = function () { return stopAt !== null; };
  clip.start = function () {
    if (!media || !media.play) return;
    media.playbackRate = speed;
    var going = media.play();
    if (going && going.catch) going.catch(function (e) {
      if (e && e.name === "NotAllowedError" && o.blocked) o.blocked();
    });
  };
  clip.halt = function () { if (media && media.pause) media.pause(); };
  clip.drop = function () {
    clearTimeout(timer);
    stopAt = null;
    onStop = null;
  };
  clip.play = function (t) {
    clip.drop();
    if (media) media.currentTime = Math.max(0, t);
    clip.start();
  };
  clip.stretch = function (start, end, done) {
    clip.halt();
    clip.play(start);
    stopAt = end;
    onStop = function () {
      if (times === 0 || times === 1) {
        clip.repeat(0);
        done();
        return;
      }
      if (times > 0) times -= 1;
      timer = setTimeout(function () { clip.stretch(start, end, done); }, REST);
    };
    if (!media || media.error) timer = setTimeout(function () {   /* nothing to hear: go on */
      clip.drop();
      clip.repeat(0);
      done();
    }, 0);
  };
  clip.repeat = function (n) {
    times = n;
    if (o.repeating) o.repeating(n);
  };
  clip.repeats = function () { return times; };
  clip.hold = function (stretch) { held = stretch; };
  clip.back = function (s) { if (media) media.currentTime = Math.max(0, clip.now() - s); };
  clip.rate = function (value) {
    if (value === undefined) return speed;
    speed = value;
    if (media) media.playbackRate = speed;
    return speed;
  };
  clip.beat = function () {
    if (held && past(held.end)) {
      var ended = media.ended;
      media.currentTime = held.start;
      if (ended) clip.start();
    } else if (stopAt !== null && past(stopAt)) {
      var done = onStop;
      clip.drop();
      clip.halt();
      if (done) done();
    }
  };
  return clip;
}
