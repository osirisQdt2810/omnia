/* IELTS audio: a field's clips played in order, in every Anki app, with Omnia or without (the
   #avAud + #dynPlayer pattern of AnkiVocabulary and Interview Speaking, ADR-102). Copy this
   block byte for byte into every IELTS card side that plays audio. The side holds its audio
   fields raw in a hidden <div id="avAud" hidden>, one <span data-aud="role"> per field, and
   one <audio id="dynPlayer" preload="auto"></audio>; a field may hold several <audio src>
   clips, each a whole file or a stretch of one (name.mp3#t=101.2,114.8).
   clips(role) -> [{file, start, end, url}]; play(clips, o) plays them one after another (o:
   started(i, clip), failed(i, clip), done()) and returns {stop}; a clip that cannot be played is
   told to failed and the next one plays. replayWith(run): R and Omnia's replay run it again; once(): replay does nothing (an Exam's audio is heard once); aiVoice(chip, clips)
   shows the chip when a clip was made by a speech engine (any file not named ielts-private-).
   Bluetooth headphones sleep when idle: after AV_IDLE_MS of quiet a short silence
   (AV_LEAD_IN_MS) plays first. When the app blocks sound until a tap, the first button with
   data-aud is marked and the first tap plays what was asked. The template's CFG may set
   AV_LEAD_IN_MS, AV_IDLE_MS and AV_REPLAY_GAP_MS. */
window.IELTSAudio = (function () {
  var A = {};
  function setting(name, fallback) {
    var value = typeof CFG === "object" && CFG ? CFG[name] : undefined;
    return typeof value === "number" ? value : fallback;
  }
  /* Seconds from a media fragment's time: 101.2, 1:41.2 or 0:01:41.2 (npt: allowed). */
  function seconds(text) {
    var total = 0, parts = String(text).replace(/^npt:/, "").split(":");
    for (var i = 0; i < parts.length; i++) {
      var n = parseFloat(parts[i]);
      if (isNaN(n)) return null;
      total = total * 60 + n;
    }
    return total;
  }
  A.clips = function (role) {
    var box = document.getElementById("avAud"), found = [];
    if (!box) return found;
    var spans = box.getElementsByTagName("span");
    for (var i = 0; i < spans.length; i++) {
      if (spans[i].getAttribute("data-aud") !== role) continue;
      var tags = spans[i].querySelectorAll("audio, source");
      for (var j = 0; j < tags.length; j++) {
        var src = String(tags[j].getAttribute("src") || "").trim();
        if (!src) continue;
        var at = src.indexOf("#t="), file = at < 0 ? src : src.slice(0, at);
        var times = at < 0 ? [] : src.slice(at + 3).split(",");
        var start = times.length ? seconds(times[0]) : null;
        var end = times.length > 1 ? seconds(times[1]) : null;
        found.push({file: file, start: start, end: end, url: src});
      }
    }
    return found;
  };
  function silence() {
    if (window.avSilenceUri) return window.avSilenceUri;
    var rate = 8000, n = Math.round(rate * setting("AV_LEAD_IN_MS", 300) / 1000), bytes = [];
    function u32(v) { bytes.push(v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255); }
    function u16(v) { bytes.push(v & 255, (v >> 8) & 255); }
    function text(s) { for (var i = 0; i < s.length; i++) bytes.push(s.charCodeAt(i)); }
    text("RIFF"); u32(36 + n); text("WAVEfmt "); u32(16); u16(1); u16(1); u32(rate); u32(rate);
    u16(1); u16(8); text("data"); u32(n);
    for (var i = 0; i < n; i++) bytes.push(128);
    var bin = "";
    for (var j = 0; j < bytes.length; j++) bin += String.fromCharCode(bytes[j]);
    window.avSilenceUri = "data:audio/wav;base64," + (typeof btoa === "function" ? btoa(bin) : "");
    return window.avSilenceUri;
  }
  function lastPlayed(set) {
    try {
      if (set) window.sessionStorage.setItem("avLast", String(Date.now()));
      return Number(window.sessionStorage.getItem("avLast") || 0);
    } catch (e) {
      if (set) window.avLastAt = Date.now();
      return window.avLastAt || 0;
    }
  }
  function blocked() {
    var first = document.querySelector("button[data-aud]");
    if (first) first.classList.add("avTap");
    if (window.ieWaitTap) return;
    window.ieWaitTap = true;
    document.addEventListener("pointerdown", function tap() {
      document.removeEventListener("pointerdown", tap, true);
      window.ieWaitTap = false;
      var marked = document.querySelector(".avTap");
      if (marked) marked.classList.remove("avTap");
      if (window.iePendingPlay) window.iePendingPlay();
    }, true);
  }
  /* Play url; fail(): it cannot be. A start that something else took the place of (AbortError:
     stopped, skipped, the next clip) is left alone, or the old clip would come back. */
  function start(p, url, fail) {
    try { p.pause(); } catch (e) { /* not playing */ }
    p.onerror = function () {
      p.onerror = null;
      /* Some apps resolve media from the root. */
      if (p.currentTime > 0 || /^(\/|data:|blob:)/.test(url)) fail();
      else start(p, "/" + url, fail);
    };
    p.src = url;
    try { p.load(); } catch (e) { /* loads on play */ }
    var promise = null;
    try { promise = p.play(); } catch (e) { return; }
    /* Heard only once it really starts: a blocked start leaves the headphones asleep. */
    if (!promise || !promise.then) { lastPlayed(true); return; }
    promise.then(function () { lastPlayed(true); }, function (err) {
      if (err && err.name === "NotAllowedError") blocked();
    });
  }
  A.play = function (clips, o) {
    var opts = o || {}, p = document.getElementById("dynPlayer"), i = 0, stopped = false;
    function clear() {
      if (!p) return;
      p.onended = null;
      p.onerror = null;
      p.ontimeupdate = null;
      p.onpause = null;
    }
    function stop() {
      stopped = true;
      clear();
      if (p) { try { p.pause(); } catch (e) { /* not playing */ } }
    }
    function next() {
      if (stopped) return;
      if (i >= clips.length) {
        stopped = true;
        clear();
        if (opts.done) opts.done();
        return;
      }
      var clip = clips[i], index = i++;
      function past() {
        if (clip.end !== null && p.currentTime >= clip.end - 0.05) {
          clear();
          try { p.pause(); } catch (e) { /* not playing */ }
          next();
        }
      }
      clear();
      p.onended = next;
      if (clip.end !== null) {
        p.ontimeupdate = past;
        p.onpause = past;
      }
      if (opts.started) opts.started(index, clip);
      start(p, clip.url, function () {
        if (opts.failed) opts.failed(index, clip);
        next();
      });
    }
    function begin() {
      if (!p || !clips.length) {
        if (opts.done) opts.done();
        return;
      }
      if (Date.now() - lastPlayed(false) <= setting("AV_IDLE_MS", 5000)) { next(); return; }
      clear();
      p.onended = next;
      start(p, silence(), next);
    }
    /* What a first tap plays when the app blocked the sound: this, from its first clip. */
    window.iePendingPlay = function () {
      if (!stopped && p && p.isConnected) {
        i = 0;
        begin();
      }
    };
    begin();
    return {stop: stop};
  };
  A.replayWith = function (run) {
    var last = -1e12;
    window.omniaReplay = function () {
      var now = Date.now();
      if (now - last < setting("AV_REPLAY_GAP_MS", 300)) return;
      last = now;
      run();
    };
    if (window.ieReplayKeys) return;
    window.ieReplayKeys = true;
    document.addEventListener("keydown", function (ev) {
      if (ev.ctrlKey || ev.metaKey || ev.altKey || (ev.key !== "r" && ev.key !== "R")) return;
      var tag = String((ev.target && ev.target.tagName) || "").toUpperCase();
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (typeof window.omniaReplay === "function") window.omniaReplay();
    });
  };
  A.once = function () {
    window.omniaReplay = function () { /* heard once, as in the test */ };
  };
  A.aiVoice = function (chip, clips) {
    if (!chip) return;
    var made = clips.some(function (c) {
      return !/^ielts-private-/.test(c.file.split("/").pop());
    });
    chip.classList.toggle("ie-hide", !made);
  };
  return A;
})();
