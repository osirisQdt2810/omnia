/* The sound around a recording made of clips: the pause after the narrator, the ring of a phone,
   and how a voice sounds where it is heard. Written in docs/samples/shared/lesson/sound.js: edit
   it there. A note's tag scene::<kind> says where its people are; with none, its own words do
   (scene()). The kinds:
     phone     one speaker is at the other end of the line, whoever speaks first, or the letter in
               scene::phone::b; it rings once, unless scene::phone::quiet
     lecture   a hall        tour   a large space        room   a small room
     anything else (radio, none): the voices as they were recorded.
   dress() gives a clip its sound: made here from the clip, as loud as it was, and only in Anki on
   a computer. Elsewhere, or when anything fails, the clip plays as it is. A recording holds its
   own sound and is never dressed. */
window.LessonSound = (function () {
  var S = {}, RATE = 24000, KEPT = 80;
  /* Each room: how long it rings on (s), how loud beside the voice (1: as loud), its brightness
     (Hz). Kept low: a word must stay as clear as it was. */
  var ROOMS = {room: [0.28, 0.13, 5200], tour: [0.55, 0.19, 4200], lecture: [0.95, 0.24, 3600]};

  /* {kind, far}: far is the letter of the speaker on the line, "" for whoever speaks first. */
  S.scene = function (tags, words, part) {
    var set = /(?:^|\s)scene::([a-z]+)(?:::([a-z]+))?(?=\s|$)/i.exec(tags || "");
    if (set) {
      var more = (set[2] || "").toLowerCase();
      return {kind: set[1].toLowerCase(), far: more.length === 1 ? more.toUpperCase() : "",
        rings: more !== "quiet"};
    }
    /* Somebody phones: the act, never the thing (a project on phone use), and only in Part 1. */
    var call = /\b((tele)?phon(es|ed|ing)|(on|by|over) the (tele)?phone|calls|calling|caller)\b/i;
    var kind = /\b(radio|podcast)\b/i.test(words) ? "radio" :
      (!part || part === "1") && call.test(words) ? "phone" :
      /\blectur/i.test(words) || part === "4" ? "lecture" :
      /\b(tour|guide|ranger)\b/i.test(words) ? "tour" :
      part === "2" || part === "3" ? "room" : "";
    return {kind: kind, far: "", rings: true};
  };

  /* A clip made here: long seconds of wave(second), from -1 to 1. */
  function made(long, wave) {
    var rate = 8000, n = Math.round(rate * long), bytes = "", i;
    function number(value, size) {
      for (var b = 0; b < size; b++) bytes += String.fromCharCode(value >>> (8 * b) & 255);
    }
    bytes += "RIFF"; number(36 + n, 4);
    bytes += "WAVEfmt "; number(16, 4); number(1, 2); number(1, 2); number(rate, 4); number(rate, 4);
    number(1, 2); number(8, 2);
    bytes += "data"; number(n, 4);
    for (i = 0; i < n; i++) bytes += String.fromCharCode(Math.round(128 + 127 * wave(i / rate)));
    return {file: "", start: null, end: null, url: "data:audio/wav;base64," + btoa(bytes)};
  }
  S.silence = function (long) { return made(long, function () { return 0; }); };
  /* One ring as the caller hears it: a long tone in America, a double one elsewhere. */
  S.ring = function (accent) {
    var long = /^(US|CA)$/i.test(accent || ""), tones = long ? [440, 480] : [400, 450];
    var bursts = long ? [[0, 1.5]] : [[0, 0.4], [0.6, 1]];
    return made(long ? 2.1 : 1.6, function (t) {
      var on = bursts.filter(function (b) { return t >= b[0] && t < b[1]; })[0];
      if (!on) return 0;
      var edge = Math.min(1, (t - on[0]) / 0.02, (on[1] - t) / 0.02);
      return 0.07 * edge * (Math.sin(6.2832 * tones[0] * t) + Math.sin(6.2832 * tones[1] * t));
    });
  };

  /* The kind of sound a line's voice has, or "": only the far speaker is on the phone. */
  S.of = function (scene, letter, far) {
    if (scene.kind === "phone") return letter === (scene.far || far) ? "phone" : "";
    return ROOMS[scene.kind] ? scene.kind : "";
  };
  function able() {
    return typeof pycmd === "function" && typeof fetch === "function" && window.URL &&
      window.URL.createObjectURL && window.Blob && window.OfflineAudioContext;
  }
  /* list: [{clip, how}], in the order they will play: each clip's url becomes its dressed one
     as soon as that is ready. */
  S.dress = function (list) {
    if (!able()) return;
    var kept = window.__lessonSounds = window.__lessonSounds || {names: [], urls: {}};
    list.filter(function (one) { return one.how; }).reduce(function (before, one) {
      var name = one.how + " " + one.clip.file;
      return before.then(function () {
        return kept.urls[name] || render(one.clip.file, one.how).then(function (url) {
          kept.urls[name] = url;
          kept.names.push(name);
          if (kept.names.length > KEPT) {
            var old = kept.names.shift();
            window.URL.revokeObjectURL(kept.urls[old]);
            delete kept.urls[old];
          }
          return url;
        });
      }).then(function (url) { one.clip.url = url; }, function () { /* it plays as it is */ });
    }, Promise.resolve());
  };
  function render(file, how) {
    return fetch(file).then(function (got) {
      if (!got.ok) throw new Error("no " + file);
      return got.arrayBuffer();
    }).then(function (bytes) {
      return new window.OfflineAudioContext(1, 1, RATE).decodeAudioData(bytes);
    }).then(function (dry) {
      var c = new window.OfflineAudioContext(1, dry.length + Math.round(0.3 * RATE), RATE);
      var from = c.createBufferSource();
      from.buffer = dry;
      (how === "phone" ? line : room)(c, from, how);
      from.start();
      return c.startRendering().then(function (wet) {
        return window.URL.createObjectURL(wav(wet.getChannelData(0), loud(dry.getChannelData(0))));
      });
    });
  }
  function through(c, from, nodes) {
    nodes.concat(c.destination).reduce(function (a, b) {
      a.connect(b);
      return b;
    }, from);
  }
  function filter(c, type, hz, q, gain) {
    var f = c.createBiquadFilter();
    f.type = type;
    f.frequency.value = hz;
    f.Q.value = q || 0.7;
    if (gain) f.gain.value = gain;
    return f;
  }
  /* Noise of energy 1 in shape: an echo as loud as the voice. The same each time, so a room never
     changes between two lines. */
  function noise(c, long, shape) {
    var n = Math.round(long * RATE), buffer = c.createBuffer(1, n, RATE), data = buffer.getChannelData(0);
    for (var i = 0, s = 7, sum = 0; i < n; i++) {
      s = s * 16807 % 2147483647;
      data[i] = (s / 1073741824 - 1) * shape(i / RATE);
      sum += data[i] * data[i];
    }
    for (i = 0; i < n; i++) data[i] /= Math.sqrt(sum);
    return buffer;
  }
  /* A phone line: the voice between 300 and 3400 Hz, a little pressed. */
  function line(c, from) {
    var press = c.createWaveShaper(), curve = new Float32Array(257);
    for (var i = 0; i < 257; i++) curve[i] = Math.tanh((i / 128 - 1) * 2.2) / Math.tanh(2.2);
    press.curve = curve;
    through(c, from, [filter(c, "highpass", 320), filter(c, "highpass", 320), filter(c, "peaking", 1700, 0.9, 5),
      press, filter(c, "lowpass", 3300), filter(c, "lowpass", 3300)]);
  }
  /* A room: the voice as it was, and the room answering it. */
  function room(c, from, how) {
    var long = ROOMS[how][0], wet = c.createGain(), echo = c.createConvolver();
    echo.normalize = false;   /* the browser's own scaling makes it all but silent */
    echo.buffer = noise(c, long, function (t) { return t < 0.012 ? 0 : Math.pow(10, -3 * t / long); });
    wet.gain.value = ROOMS[how][1];
    through(c, from, []);
    through(c, from, [echo, filter(c, "highpass", 250), filter(c, "lowpass", ROOMS[how][2]), wet]);
  }
  function loud(data) {
    for (var sum = 0, i = 0; i < data.length; i++) sum += data[i] * data[i];
    return Math.sqrt(sum / Math.max(1, data.length));
  }
  /* data as a 16-bit WAV as loud as want, never clipped. */
  function wav(data, want) {
    var most = 0, n = data.length, view = new DataView(new ArrayBuffer(44 + 2 * n)), i;
    for (i = 0; i < n; i++) most = Math.max(most, Math.abs(data[i]));
    var gain = Math.min(want / (loud(data) || 1), 0.98 / (most || 1));
    function text(at, s) { for (var j = 0; j < s.length; j++) view.setUint8(at + j, s.charCodeAt(j)); }
    text(0, "RIFF"); view.setUint32(4, 36 + 2 * n, true); text(8, "WAVEfmt ");
    view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
    view.setUint32(24, RATE, true); view.setUint32(28, 2 * RATE, true); view.setUint16(32, 2, true);
    view.setUint16(34, 16, true); text(36, "data"); view.setUint32(40, 2 * n, true);
    for (i = 0; i < n; i++) view.setInt16(44 + 2 * i, Math.round(32767 * gain * data[i]), true);
    return new window.Blob([view], {type: "audio/wav"});
  }
  return S;
})();
