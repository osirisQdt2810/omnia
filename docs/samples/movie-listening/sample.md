# Movie Listening

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "movie-listening",
  "title": "Movie Listening",
  "summary": "Learn English from a film you have, scene by scene. Each card is one scene: the film on top, its lines under it with their time and a Vietnamese line, the word being said marked. Five tabs work on the same scene: Subtitles, Shadowing, Dictation, Fill in and Listen first. Add a Film turns one video into one deck, with or without a subtitle file, and checks every clip's sound first. No film is included: add your own.",
  "summaries": {
    "vi": "Học tiếng Anh từ một bộ phim bạn có, từng cảnh một. Mỗi thẻ là một cảnh: phim ở trên, các câu thoại ở dưới kèm mốc giờ và câu tiếng Việt, từ đang nói được đánh dấu. Năm tab cùng làm việc trên cảnh đó: Phụ đề, Shadowing, Chính tả, Điền từ và Nghe trước. Add a Film biến một video thành một deck, có hoặc không có file phụ đề, và kiểm tra âm thanh của từng đoạn trước. Mẫu không kèm phim nào: hãy thêm phim của bạn."
  },
  "version": "1.0.0",
  "changes": [
    {
      "version": "1.0.0",
      "en": [
        "First version: one card per scene, with Subtitles, Shadowing, Dictation, Fill in and Listen first.",
        "Add a Film makes one deck from one video: with its subtitle file, or with a speech model that writes the lines."
      ],
      "vi": [
        "Phiên bản đầu tiên: mỗi cảnh một thẻ, với Phụ đề, Shadowing, Chính tả, Điền từ và Nghe trước.",
        "Add a Film làm một deck từ một video: dùng file phụ đề của phim, hoặc để một model giọng nói viết lời thoại."
      ]
    }
  ],
  "guide": "guide.md",
  "guides": {
    "en": "guide.md",
    "vi": "guide.vi.md"
  },
  "features": {
    "add_film": {
      "default_on": true,
      "note_type": {}
    },
    "shadowing": {
      "default_on": true,
      "note_type": {}
    }
  },
  "settings": {
    "voice_answer": {
      "off": [
        ""
      ]
    },
    "auto_flip": {
      "off": [
        ""
      ]
    },
    "audio_speed": {
      "off": [
        ""
      ]
    }
  }
}
```

## Note type

```json note-type
{
  "name": "Movie Listening",
  "fields": [
    "ID",
    "Film",
    "Scene",
    "Starts at",
    "Clip",
    "Lines",
    "Words",
    "Check",
    "Source",
    "Notes"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Scene

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    LANG: "auto",         // the buttons' language: "vi", "en", or "auto" (Omnia's, else this app's)
    START_TAB: "subs",    // the tab a new card opens on: subs, shadow, dict, fill or listen
    AUTOPLAY: true,       // play the scene when the card opens
    LINE_TAIL_MS: 150,    // a single line plays this much past its end, so its last sound is not cut
    REPEAT_SHARE: 1.4,    // Shadowing: your turn lasts this many times the line
    REPEAT_LEAST_MS: 1500, // Shadowing: and at least this long
    WORDS_PER_BLANK: 6,   // Fill in: one blank for about this many words
    BLANKS_MOST: 3        // Fill in: at most this many blanks in a line
  };
  /* ===== end of settings ===== */
</script>
<div class="mv" id="mv">
  <div class="mv-stage" id="mv-stage">
    <div class="mv-media" id="mv-media">{{Clip}}</div>
    <div class="mv-title"><span class="mv-film">{{Film}}</span><span class="mv-scene">{{Scene}}</span></div>
    <button type="button" class="mv-big tappable" id="mv-big" aria-label="Play">▶</button>
    <div class="mv-problem mv-hide" id="mv-problem"></div>
  </div>
  <div class="mv-seek tappable" id="mv-seek"><div class="mv-seek-on" id="mv-seek-on"></div></div>
  <div class="mv-tabs" id="mv-tabs" role="tablist"></div>
  <div class="mv-bar" id="mv-bar"></div>
  <div class="mv-panel" id="mv-panel"></div>
  <div class="omnia-slot mv-voice" data-omnia="shadowing"></div>
  <div class="mv-list" id="mv-list"></div>
</div>
<div class="mv-data" hidden><div id="mv-d-id">{{ID}}</div><div id="mv-d-lines">{{Lines}}</div><div id="mv-d-words">{{Words}}</div><div id="mv-d-check">{{Check}}</div></div>
<script>
/* The Movie Listening card. It works without Omnia: everything here runs in the card alone.
   Omnia adds one thing, the microphone check of Shadowing, through DOM events only:
   out  "movie:line" {on, id, index, text}  the line to say (on: false, none);
   out  "movie:turn"                        the line has played: say it now;
   in   "movie:hello"                       say the line again (the feature has just started);
   in   "movie:pause"                       the microphone opens: stop the film;
   in   "movie:language" {lang}             the buttons' language.
   Film text is always written as text, never as HTML. */
(function () {
  "use strict";
  var root = document.getElementById("mv");
  if (!root) return;
  if (window.__mvStop) { try { window.__mvStop(); } catch (e) { /* the card before is gone */ } }

  var TEXT = {
    en: {
      subs: "Subtitles", shadow: "Shadowing", dict: "Dictation", fill: "Fill in", listen: "Listen first",
      play: "Play", pause: "Pause", back: "Line before", again: "Line again", next: "Next line",
      vi_on: "Vietnamese: on", vi_off: "Vietnamese: off", speed: "Speed",
      line: "Line {n} of {all}", your_turn: "Your turn: say it", listen_now: "Listen",
      auto: "Line by line", stop: "Stop", dict_ask: "Write what you hear", check: "Check", hint: "Hint",
      show: "Show it", retry: "Try again", dict_score: "{right} of {all} words", done: "All lines done: {right} of {all} words",
      fill_ask: "Fill the blanks: Enter checks a word, tap a time to hear its line", fill_score: "{right} of {all} blanks",
      show_all: "Show the answers", listen_ask: "No text: listen to the whole scene. Tap a line to read it.",
      no_clip: "This app cannot play the clip. Video needs Anki on a computer, AnkiDroid, or a recent iPhone; a film added as Sound only plays everywhere.",
      no_lines: "This note has no readable lines. Each one is: 0:01.0 - 0:02.5 | English | Vietnamese",
      bad_line: "This line cannot be read: ", back_dict: "Dictation", back_fill: "Fill in", heard: "Check this line"
    },
    vi: {
      subs: "Phụ đề", shadow: "Shadowing", dict: "Chính tả", fill: "Điền từ", listen: "Nghe trước",
      play: "Phát", pause: "Dừng", back: "Câu trước", again: "Nghe lại câu", next: "Câu sau",
      vi_on: "Tiếng Việt: hiện", vi_off: "Tiếng Việt: ẩn", speed: "Tốc độ",
      line: "Câu {n} / {all}", your_turn: "Đến lượt bạn: nói lại", listen_now: "Nghe",
      auto: "Từng câu một", stop: "Dừng", dict_ask: "Viết lại câu bạn nghe được", check: "Kiểm tra", hint: "Gợi ý",
      show: "Xem đáp án", retry: "Làm lại", dict_score: "Đúng {right} / {all} từ", done: "Xong cả cảnh: đúng {right} / {all} từ",
      fill_ask: "Điền vào chỗ trống: Enter để kiểm tra từ, chạm vào mốc giờ để nghe câu", fill_score: "Đúng {right} / {all} chỗ trống",
      show_all: "Xem đáp án", listen_ask: "Không có chữ: hãy nghe cả cảnh. Chạm vào một câu để đọc nó.",
      no_clip: "Ứng dụng này không phát được đoạn phim. Video cần Anki trên máy tính, AnkiDroid, hoặc iPhone đời mới; phim thêm ở dạng Chỉ âm thanh thì phát được ở mọi nơi.",
      no_lines: "Note này không có câu nào đọc được. Mỗi câu có dạng: 0:01.0 - 0:02.5 | English | Tiếng Việt",
      bad_line: "Không đọc được dòng này: ", back_dict: "Chính tả", back_fill: "Điền từ", heard: "Hãy kiểm tra câu này"
    }
  };
  var TABS = ["subs", "shadow", "dict", "fill", "listen"];
  var ICONS = {subs: "💬", shadow: "🎙", dict: "⌨", fill: "␣", listen: "🎧"};
  var RATES = [1, 0.75, 0.5, 1.25];
  var STORE = "movie.last";

  function $(id) { return document.getElementById(id); }
  function el(parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  }
  function button(parent, cls, text, run) {
    var b = el(parent, "button", cls + " tappable", text);
    b.type = "button";
    b.addEventListener("click", function (ev) {
      if (ev && ev.stopPropagation) ev.stopPropagation();
      run(ev);
    });
    return b;
  }
  function empty(node) { while (node.lastChild) node.removeChild(node.lastChild); }
  function recall(name, fallback) {
    try { var v = window.localStorage.getItem("movie." + name); return v === null ? fallback : v; } catch (e) { return fallback; }
  }
  function remember(name, value) {
    try { window.localStorage.setItem("movie." + name, String(value)); } catch (e) { /* kept for this card only */ }
  }

  /* ----- the note ----- */
  /* A field's lines: the editor writes a line as <br>, <div> or <p>. */
  function rows(name) {
    var node = $("mv-d-" + name);
    if (!node) return [];
    var box = document.createElement("div");
    box.innerHTML = String(node.innerHTML || "").replace(/<\/(div|p|li)>|<br[^>]*>|<(div|p|li)[^>]*>/gi, "\n");
    return String(box.textContent).replace(/\u00a0/g, " ").split("\n")
      .map(function (s) { return s.trim(); }).filter(Boolean);
  }
  function seconds(stamp) {
    return stamp.split(":").reduce(function (sum, part) { return sum * 60 + parseFloat(part); }, 0);
  }
  var LINE = /^((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*[-–—]\s*((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*\|\s*([^|]*?)\s*(?:\|\s*(.*))?$/;
  function readNote() {
    var times = {}, checks = {}, lines = [], bad = [];
    rows("words").forEach(function (row) {
      var at = row.indexOf("=");
      if (at > 0) times[row.slice(0, at).trim()] = row.slice(at + 1).trim().split(/\s+/).map(Number);
    });
    rows("check").forEach(function (row) {
      var m = /^(\d+)\s*:\s*(.+)$/.exec(row);
      if (m) checks[m[1]] = m[2];
    });
    rows("lines").forEach(function (row, index) {
      var m = LINE.exec(row);
      if (!m || !m[3]) { bad.push(row); return; }
      var line = {start: seconds(m[1]), end: seconds(m[2]), en: m[3], vi: m[4] || "", check: checks[index + 1] || ""};
      if (!(line.end > line.start)) line.end = line.start + 1;
      line.words = line.en.split(/\s+/);
      var own = times[m[1]];
      line.timed = !!own && own.length === line.words.length && own.every(function (n) { return n >= 0; });
      line.at = line.timed ? own.map(function (n) { return n / 100; }) : spread(line);
      lines.push(line);
    });
    return {id: ($("mv-d-id") ? $("mv-d-id").textContent : "").trim(), lines: lines, bad: bad};
  }
  /* No word times: the line's time shared out by the words' length (drawn as an estimate). */
  function spread(line) {
    var sizes = line.words.map(function (w) { return w.length + 1; });
    var all = sizes.reduce(function (a, b) { return a + b; }, 0), sum = 0;
    return sizes.map(function (n) { var at = sum / all * (line.end - line.start); sum += n; return at; });
  }

  /* ----- comparing words ----- */
  var SHORT = {"won't": "will not", "can't": "can not", "cannot": "can not", "let's": "let us", "gonna": "going to",
    "wanna": "want to", "gotta": "got to", "ok": "okay", "i'm": "i am", "it's": "it is", "that's": "that is",
    "he's": "he is", "she's": "she is", "what's": "what is", "there's": "there is", "here's": "here is",
    "who's": "who is", "where's": "where is", "how's": "how is"};
  var ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
    "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"];
  var TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"];
  function spell(n) {
    if (n < 20) return ONES[n];
    return TENS[Math.floor(n / 10)] + (n % 10 ? " " + ONES[n % 10] : "");
  }
  /* A written word as the words it stands for: "We're" is "we are", "20" is "twenty". */
  function sounds(word) {
    var w = word.toLowerCase().replace(/[\u2018\u2019\u0060]/g, "'").replace(/^[^a-z0-9\u00c0-\u024f]+|[^a-z0-9\u00c0-\u024f]+$/g, "");
    if (!w) return [];
    if (SHORT[w]) return SHORT[w].split(" ");
    if (/^\d{1,2}$/.test(w)) return spell(Number(w)).split(" ");
    w = w.replace(/n't$/, " not").replace(/'re$/, " are").replace(/'ve$/, " have").replace(/'ll$/, " will").replace(/'m$/, " am");
    return w.replace(/'/g, "").split(/[^a-z0-9\u00c0-\u024f]+/).filter(Boolean);
  }
  /* Which of the expected words were written, in order (the longest run of matches). */
  function matched(expected, typed) {
    var want = [], got = [], owner = [], i, j;
    expected.forEach(function (w, n) { sounds(w).forEach(function (s) { want.push(s); owner.push(n); }); });
    typed.split(/\s+/).forEach(function (w) { got = got.concat(sounds(w)); });
    var t = [];
    for (i = want.length; i >= 0; i--) {
      t[i] = [];
      for (j = got.length; j >= 0; j--) {
        t[i][j] = i === want.length || j === got.length ? 0
          : want[i] === got[j] ? 1 + t[i + 1][j + 1] : Math.max(t[i + 1][j], t[i][j + 1]);
      }
    }
    var ok = expected.map(function () { return true; });
    for (i = 0, j = 0; i < want.length;) {
      if (j < got.length && want[i] === got[j]) { i++; j++; }
      else if (j < got.length && t[i][j + 1] >= t[i + 1][j]) j++;
      else { ok[owner[i]] = false; i++; }
    }
    return {ok: ok, extra: got.length > t[0][0]};
  }

  /* ----- state: goes from the front to the back, and comes back to the card ----- */
  var note = readNote(), lines = note.lines, BACK = !!$("mv-back");
  function saved() {
    var s = window.__mvLast;
    if (!s || s.id !== note.id) {
      try { s = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { s = null; }
    }
    return s && s.id === note.id ? s : null;
  }
  var state = (BACK && saved()) || {id: note.id, tab: CFG.START_TAB, at: 0, line: 0, dict: {}, fill: {}};
  if (TABS.indexOf(state.tab) < 0) state.tab = "subs";
  if (BACK) state.tab = "subs";
  function save() {
    window.__mvLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  }

  var lang = CFG.LANG;
  if (lang !== "vi" && lang !== "en") lang = window.omniaMovieLang || (/^vi/i.test((window.navigator || {}).language || "") ? "vi" : "en");
  function say(key, values) {
    var text = (TEXT[lang] || TEXT.en)[key];
    Object.keys(values || {}).forEach(function (k) { text = text.replace("{" + k + "}", values[k]); });
    return text;
  }

  /* ----- the clip ----- */
  var media = $("mv-media") && $("mv-media").querySelector("video, audio");
  var rate = Number(recall("rate", 1)) || 1, showVi = recall("vi", "1") !== "0";
  var stopAt = null, onStop = null, held = -1, timer = 0, frame = 0, active = -1, activeWord = -1, touched = 0, live = true;
  function trouble(text) {
    var box = $("mv-problem");
    box.textContent = text;
    box.className = "mv-problem" + (text ? "" : " mv-hide");
  }
  function now() { return media ? media.currentTime || 0 : 0; }
  function paused() { return !media || media.paused !== false; }
  function pause() {
    clearTimeout(timer);
    stopAt = null; onStop = null;
    if (media && media.pause) media.pause();
  }
  function start() {
    if (!media || !media.play) return;
    media.playbackRate = rate;
    var going = media.play();
    if (going && going.catch) going.catch(function (e) {
      if (e && e.name === "NotAllowedError") $("mv-big").className += " mv-tap";
    });
  }
  function playFrom(at) {
    pause();
    held = -1;
    if (media) media.currentTime = Math.max(0, at);
    start();
  }
  /* One line, stopping at its end; then done(). */
  function playLine(index, done) {
    var line = lines[index];
    if (!line) return;
    state.line = index;
    playFrom(line.start);
    stopAt = line.end + CFG.LINE_TAIL_MS / 1000;
    onStop = done || null;
    held = index;   // the line stays the current one after its end, until the film goes on
    mark(index);
  }
  function toggle() {
    if (paused()) { stopAt = null; onStop = null; held = -1; start(); } else pause();
  }
  function tick() {
    if (!live) return;
    var t = now();
    if (stopAt !== null && t >= stopAt) {
      var done = onStop;
      pause();
      if (done) done();
    }
    follow(t);
    $("mv-seek-on").style.width = media && media.duration ? (t / media.duration * 100) + "%" : "0";
    root.classList.toggle("mv-playing", !paused());
    if (!paused() && window.requestAnimationFrame) frame = window.requestAnimationFrame(tick);
  }

  /* ----- the transcript ----- */
  var list = $("mv-list"), drawn = [];
  function stamp(s) {
    var m = Math.floor(s / 60), r = Math.floor(s % 60);
    return (m < 10 ? "0" : "") + m + ":" + (r < 10 ? "0" : "") + r;
  }
  function lineAt(t) {
    var found = -1;
    lines.forEach(function (line, i) { if (line.start <= t + 0.05) found = i; });
    return found;
  }
  function current(t) { return held >= 0 ? held : lineAt(t); }
  function follow(t) {
    var i = current(t);
    if (i !== active) mark(i);
    if (i < 0) return;
    var line = lines[i], w = -1, into = t - line.start;
    if (into >= -0.05 && t <= line.end + 0.2) {
      for (var n = 0; n < line.at.length; n++) if (line.at[n] <= into + 0.05) w = n;
    }
    if (w !== activeWord) {
      var row = drawn[i];
      if (row && row.words[activeWord]) row.words[activeWord].classList.remove("mv-now");
      if (row && row.words[w]) row.words[w].classList.add("mv-now");
      activeWord = w;
    }
  }
  function mark(i) {
    var old = drawn[active], row = drawn[i];
    if (old) {
      old.box.classList.remove("mv-on");
      if (old.words[activeWord]) old.words[activeWord].classList.remove("mv-now");
    }
    active = i; activeWord = -1;
    if (!row) return;
    row.box.classList.add("mv-on");
    if (Date.now() - touched < 2500) return;   // the learner is scrolling: leave the list alone
    var top = row.box.offsetTop - (list.clientHeight - row.box.offsetHeight) / 2;
    if (list.scrollTo) list.scrollTo({top: top, behavior: "smooth"}); else list.scrollTop = top;
  }
  function drawList() {
    empty(list);
    drawn = [];
    active = -1; activeWord = -1;
    note.bad.forEach(function (row) { el(list, "div", "mv-badline", say("bad_line") + row); });
    if (!lines.length) { el(list, "div", "mv-badline", say("no_lines")); return; }
    lines.forEach(function (line, i) {
      var masked = (state.tab === "listen" && !(state.read || {})[i]) || (state.tab === "dict" && !state.dict[i]);
      var box = el(list, "div", "mv-line tappable" + (masked ? " mv-masked" : "") + (line.timed ? "" : " mv-guess"));
      button(box, "mv-time", stamp(line.start), function () { choose(i); });
      var body = el(box, "div", "mv-text"), en = el(body, "div", "mv-en"), row = {box: box, words: []};
      drawn.push(row);
      var blanks = state.tab === "fill" ? blanksOf(i) : [], result = state.tab === "dict" && state.dict[i];
      line.words.forEach(function (word, n) {
        if (n) en.appendChild(document.createTextNode(" "));
        if (blanks.indexOf(n) >= 0) { row.words.push(blank(en, i, n, word)); return; }
        var span = el(en, "span", "mv-w", masked ? "•••" : word);
        if (result) span.classList.add(result.ok[n] ? "mv-right" : "mv-wrong");
        row.words.push(span);
      });
      if (line.vi && !masked && showVi) el(body, "div", "mv-vi", line.vi);
      if (line.check && state.tab === "subs") el(body, "div", "mv-check", "⚠ " + say("heard") + ": " + line.check);
      box.addEventListener("click", function () {
        if (state.tab === "listen") {
          state.read = state.read || {};
          if (!state.read[i]) { state.read[i] = true; drawList(); mark(i); return; }
        }
        if (state.tab !== "fill") choose(i);
      });
    });
  }
  /* A tap on a line: Subtitles goes on from there; the line-by-line tabs work on that line. */
  function choose(i) {
    touched = 0;
    if (state.tab === "subs" || state.tab === "listen") { state.line = i; playFrom(lines[i].start); mark(i); return; }
    state.line = i;
    if (state.tab === "fill") playLine(i);
    else { drawPanel(); if (state.tab === "shadow") shadow(false); else playLine(i); }
  }
  function step(by) {
    if (!lines.length) return;
    var from = state.tab === "subs" || state.tab === "listen" ? Math.max(0, current(now())) : state.line;
    choose(Math.max(0, Math.min(lines.length - 1, from + by)));
  }

  /* ----- Shadowing: hear a line, say it in the pause ----- */
  var auto = false;
  function send(name, detail) {
    if (typeof window.CustomEvent !== "function" || !document.dispatchEvent) return;
    document.dispatchEvent(new window.CustomEvent(name, {detail: detail || {}}));
  }
  function announce() {
    var on = state.tab === "shadow" && !!lines[state.line];
    send("movie:line", {on: on, id: note.id, index: state.line, text: on ? lines[state.line].en : ""});
  }
  function shadow(goOn) {
    auto = goOn;
    drawPanel();
    announce();
    playLine(state.line, function () {
      var line = lines[state.line], wait = Math.max(CFG.REPEAT_LEAST_MS, (line.end - line.start) * CFG.REPEAT_SHARE * 1000);
      turn(true, wait);
      send("movie:turn");
      if (!auto) return;
      timer = setTimeout(function () {
        if (!live || !auto) return;
        if (state.line + 1 >= lines.length) { auto = false; drawPanel(); return; }
        state.line += 1;
        shadow(true);
      }, wait);
    });
  }
  function turn(yours, wait) {
    var tag = $("mv-turn"), fill = $("mv-turn-on");
    if (!tag) return;
    tag.textContent = say(yours ? "your_turn" : "listen_now");
    tag.className = "mv-turn" + (yours ? " mv-yours" : "");
    fill.style.transition = "none";
    fill.style.width = "0";
    if (yours && auto) {
      void fill.offsetWidth;
      fill.style.transition = "width " + wait + "ms linear";
      fill.style.width = "100%";
    }
  }

  /* ----- Dictation ----- */
  var hints = {};
  function total(kind) {
    var right = 0, all = 0;
    Object.keys(state[kind]).forEach(function (i) {
      state[kind][i].ok.forEach(function (ok) { if (typeof ok === "boolean") { all += 1; if (ok) right += 1; } });
    });
    return {right: right, all: all};
  }
  function checkLine(typed, shown) {
    var i = state.line, seen = hints[i] || {}, found = matched(lines[i].words, typed);
    state.dict[i] = {typed: typed, ok: found.ok.map(function (ok, n) { return ok && !shown && !seen[n]; })};
    save();
    drawList(); mark(i); drawPanel();
  }
  /* One more letter of the first word not written yet. */
  function hint(typed) {
    var i = state.line, ok = matched(lines[i].words, typed).ok, seen = hints[i] = hints[i] || {};
    for (var n = 0; n < ok.length; n++) if (!ok[n] && (seen[n] || 0) < lines[i].words[n].length) { seen[n] = (seen[n] || 0) + 1; break; }
    $("mv-hint").textContent = lines[i].words.map(function (w, n) {
      return ok[n] ? w : w.slice(0, seen[n] || 0) + w.slice(seen[n] || 0).replace(/[A-Za-z0-9\u00c0-\u024f]/g, "_");
    }).join("  ");
  }

  /* ----- Fill in ----- */
  var SKIP = " that this these those with from have what when where which would could should there their they them then than your yours about into just like been were will because really very some much many here ";
  function chance(seed) {
    var h = 2166136261;
    for (var i = 0; i < seed.length; i++) { h ^= seed.charCodeAt(i); h = Math.imul ? Math.imul(h, 16777619) : (h * 16777619) | 0; }
    return (h >>> 0) / 4294967296;
  }
  /* The same words each time for a note: long, telling ones first, then by a fixed shuffle. */
  function blanksOf(i) {
    var words = lines[i].words;
    if (words.length < 2) return [];
    var free = [];
    words.forEach(function (w, n) {
      var bare = w.toLowerCase().replace(/\u2019/g, "'").replace(/[^a-z'\u00c0-\u024f]/g, "");
      if (bare.length >= 4 && bare.indexOf("'") < 0 && SKIP.indexOf(" " + bare + " ") < 0) free.push({n: n, key: chance(note.id + i + ":" + n + bare)});
    });
    free.sort(function (a, b) { return a.key - b.key; });
    var most = Math.min(CFG.BLANKS_MOST, Math.max(1, Math.round(words.length / CFG.WORDS_PER_BLANK)));
    return free.slice(0, most).map(function (f) { return f.n; }).sort(function (a, b) { return a - b; });
  }
  function filled(i) { return state.fill[i] || (state.fill[i] = {blanks: blanksOf(i), ok: [], typed: []}); }
  function blank(parent, i, n, word) {
    var lead = /^[^A-Za-z0-9\u00c0-\u024f]*/.exec(word)[0], tail = /[^A-Za-z0-9\u00c0-\u024f]*$/.exec(word)[0];
    var bare = word.slice(lead.length, word.length - tail.length), at = blanksOf(i).indexOf(n), was = state.fill[i];
    var box = el(parent, "span", "mv-w", lead), field = el(box, "input", "mv-blank tappable");
    field.type = "text";
    field.setAttribute("autocomplete", "off");
    field.setAttribute("autocapitalize", "off");
    field.setAttribute("spellcheck", "false");
    field.style.width = Math.max(3, bare.length + 1) + "ch";
    if (tail) box.appendChild(document.createTextNode(tail));
    function settle(ok, typed) {
      field.value = ok ? bare : typed;
      field.disabled = true;
      field.className = "mv-blank " + (ok ? "mv-right" : "mv-wrong");
      if (!ok) el(box, "span", "mv-answer", bare);
    }
    function judge() {
      if (field.disabled || !field.value.trim()) return false;
      var got = filled(i), found = matched([bare], field.value), ok = found.ok[0] && !found.extra;
      got.ok[at] = ok; got.typed[at] = field.value.trim();
      save();
      settle(ok, field.value.trim());
      drawPanel();
      return true;
    }
    if (was && was.ok[at] !== undefined && was.ok[at] !== null) settle(was.ok[at], was.typed[at]);
    keys(field, function () {
      if (!judge()) return;
      var left = list.querySelectorAll("input.mv-blank"), seen = false;
      for (var k = 0; k < left.length; k++) {
        if (left[k] === field) seen = true; else if (seen && !left[k].disabled) { left[k].focus(); return; }
      }
    });
    field.addEventListener("focus", function () { if (active !== i || paused()) { state.line = i; if (state.heard !== i) { state.heard = i; playLine(i); } } });
    field.addEventListener("click", function (ev) { ev.stopPropagation(); });
    return box;
  }
  /* A box's keys are its own: Enter runs, and none of them reaches the app's shortcuts. */
  function keys(field, enter) {
    ["keydown", "keypress", "keyup"].forEach(function (kind) {
      field.addEventListener(kind, function (ev) {
        ev.stopPropagation();
        if (kind === "keydown" && ev.key === "Enter" && !ev.isComposing) { ev.preventDefault(); enter(); }
      });
    });
  }

  /* ----- the panel under the tabs ----- */
  function drawPanel() {
    var panel = $("mv-panel"), i = state.line, score;
    empty(panel);
    panel.className = "mv-panel mv-p-" + state.tab;
    if (!lines.length || state.tab === "subs") return;
    if (state.tab === "listen") { el(panel, "div", "mv-ask", say("listen_ask")); return; }
    if (state.tab === "shadow") {
      var head = el(panel, "div", "mv-row");
      el(head, "span", "mv-count", say("line", {n: i + 1, all: lines.length}));
      el(head, "span", "mv-turn", say("listen_now")).id = "mv-turn";
      button(head, "mv-do", say(auto ? "stop" : "auto"), function () {
        if (auto) { auto = false; pause(); drawPanel(); } else shadow(true);
      });
      el(el(panel, "div", "mv-turn-bar"), "div", "mv-turn-on").id = "mv-turn-on";
      return;
    }
    if (state.tab === "fill") {
      el(panel, "div", "mv-ask", say("fill_ask"));
      score = total("fill");
      var foot = el(panel, "div", "mv-row"), count = lines.reduce(function (n, _l, k) { return n + blanksOf(k).length; }, 0);
      el(foot, "span", "mv-count", say("fill_score", {right: score.right, all: count}));
      button(foot, "mv-do", say("show_all"), function () {
        lines.forEach(function (_l, k) {
          var got = filled(k);
          got.blanks.forEach(function (_n, a) { if (typeof got.ok[a] !== "boolean") { got.ok[a] = false; got.typed[a] = ""; } });
        });
        save(); drawList(); drawPanel();
      });
      if (score.all) button(foot, "mv-do mv-plain", say("retry"), function () { state.fill = {}; save(); drawList(); drawPanel(); });
      return;
    }
    var top = el(panel, "div", "mv-row"), done = state.dict[i];
    el(top, "span", "mv-count", say("line", {n: i + 1, all: lines.length}));
    score = total("dict");
    if (score.all) el(top, "span", "mv-count mv-score", say(Object.keys(state.dict).length === lines.length ? "done" : "dict_score", score));
    if (done) {
      var own = el(panel, "div", "mv-typed", done.typed || "–");
      own.setAttribute("dir", "auto");
      var after = el(panel, "div", "mv-row");
      button(after, "mv-do mv-plain", say("retry"), function () { delete state.dict[i]; delete hints[i]; save(); drawList(); drawPanel(); playLine(i); });
      if (i + 1 < lines.length) button(after, "mv-do", say("next"), function () { choose(i + 1); }).focus();
      return;
    }
    var field = el(panel, "input", "mv-dict tappable");
    field.type = "text";
    field.placeholder = say("dict_ask");
    ["autocomplete", "autocapitalize", "autocorrect"].forEach(function (a) { field.setAttribute(a, "off"); });
    field.setAttribute("spellcheck", "false");
    el(panel, "div", "mv-hint").id = "mv-hint";
    var does = el(panel, "div", "mv-row");
    button(does, "mv-do", say("check"), function () { if (field.value.trim()) checkLine(field.value, false); else field.focus(); });
    button(does, "mv-do mv-plain", say("hint"), function () { hint(field.value); field.focus(); });
    button(does, "mv-do mv-plain", say("show"), function () { checkLine(field.value, true); });
    keys(field, function () { if (field.value.trim()) checkLine(field.value, false); });
    if (field.focus) field.focus();
  }

  function drawBar() {
    var bar = $("mv-bar");
    empty(bar);
    var icons = [["⏮", "back", function () { step(-1); }], ["↻", "again", function () { step(0); }], ["⏭", "next", function () { step(1); }]];
    icons.forEach(function (b) { button(bar, "mv-ctl", b[0], b[2]).title = say(b[1]); });
    var speed = button(bar, "mv-ctl mv-word", rate + "×", function () {
      rate = RATES[(RATES.indexOf(rate) + 1) % RATES.length];
      remember("rate", rate);
      if (media) media.playbackRate = rate;
      speed.textContent = rate + "×";
    });
    speed.title = say("speed");
    if (lines.some(function (l) { return l.vi; })) {
      var vi = button(bar, "mv-ctl mv-word" + (showVi ? " mv-picked" : ""), "VI", function () {
        showVi = !showVi;
        remember("vi", showVi ? "1" : "0");
        drawBar(); drawList(); mark(current(now()));
      });
      vi.title = say(showVi ? "vi_on" : "vi_off");
    }
  }
  function drawTabs() {
    var tabs = $("mv-tabs");
    empty(tabs);
    TABS.forEach(function (tab) {
      var b = button(tabs, "mv-tab" + (tab === state.tab ? " mv-picked" : ""), "", function () { open(tab); });
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", String(tab === state.tab));
      b.setAttribute("data-tab", tab);
      el(b, "span", "mv-icon", ICONS[tab]);
      el(b, "span", "", say(tab));
    });
  }
  function open(tab) {
    pause();
    auto = false;
    state.tab = tab;
    state.line = Math.max(0, current(now()));
    if (tab === "dict") {
      for (var i = 0; i < lines.length && state.dict[state.line]; i++) state.line = (state.line + 1) % lines.length;
    }
    save();
    draw();
    announce();
    if (tab === "dict" && !state.dict[state.line]) playLine(state.line);
    else if (tab === "shadow") shadow(false);
    else mark(state.line);
  }
  function drawResults() {
    var box = $("mv-results");
    if (!box) return;
    empty(box);
    [["dict", "back_dict", "dict_score"], ["fill", "back_fill", "fill_score"]].forEach(function (kind) {
      var score = total(kind[0]);
      if (score.all) el(box, "div", "mv-result", say(kind[1]) + ": " + say(kind[2], score));
    });
  }
  function draw() { drawTabs(); drawBar(); drawPanel(); drawList(); drawResults(); }

  /* ----- wiring ----- */
  function listen(name, run) {
    document.addEventListener(name, run);
    undo.push(function () { if (document.removeEventListener) document.removeEventListener(name, run); });
  }
  var undo = [];
  window.__mvStop = function () {
    live = false;
    pause();
    if (frame && window.cancelAnimationFrame) window.cancelAnimationFrame(frame);
    undo.forEach(function (run) { run(); });
  };
  listen("movie:hello", announce);
  listen("movie:pause", function () { auto = false; pause(); });
  listen("movie:language", function (ev) {
    var wanted = ev.detail && ev.detail.lang;
    if (CFG.LANG !== "auto" || !TEXT[wanted] || wanted === lang) return;
    lang = window.omniaMovieLang = wanted;
    draw(); mark(current(now()));
  });
  /* Anki's R: the line again (Omnia calls this; Anki alone has no sound of its own to replay). */
  window.omniaReplay = function () { step(0); };
  ["wheel", "touchmove"].forEach(function (kind) { list.addEventListener(kind, function () { touched = Date.now(); }); });
  $("mv-big").addEventListener("click", function (ev) { ev.stopPropagation(); toggle(); });
  $("mv-seek").addEventListener("click", function (ev) {
    var box = $("mv-seek").getBoundingClientRect();
    if (media && media.duration && box.width) { playFrom((ev.clientX - box.left) / box.width * media.duration); }
  });
  draw();
  if (media) {
    root.classList.toggle("mv-sound", String(media.tagName).toUpperCase() === "AUDIO");
    media.removeAttribute("controls");
    media.setAttribute("playsinline", "");
    media.preload = "auto";
    ["play", "pause", "seeked", "timeupdate", "loadedmetadata", "ended"].forEach(function (kind) { media.addEventListener(kind, tick); });
    media.addEventListener("error", function () { trouble(say("no_clip")); });
    if (media.error) trouble(say("no_clip"));
    media.addEventListener("click", toggle);
    if (BACK) { if (state.at) media.currentTime = state.at; }
    else if (CFG.AUTOPLAY && (state.tab === "subs" || state.tab === "listen")) start();
    if (!BACK) media.addEventListener("timeupdate", function () { if (live) { state.at = now(); save(); } });
    tick();
  }
  if (!BACK) save();
  announce();
})();
</script>
```

```html back
<div id="mv-back"></div>
{{FrontSide}}
<div class="mv-after">
  <div class="mv-results" id="mv-results"></div>
  {{#Notes}}<div class="mv-notes">{{Notes}}</div>{{/Notes}}
  <div class="mv-foot"><span>{{Film}} · {{Starts at}}</span><span>{{Source}}</span></div>
</div>
```

## Styling

```css
/* Movie Listening: always dark, as a film is watched. Every class starts with mv-. */
.card {
  --mv-bg: #070b10; --mv-soft: #101922; --mv-line: #22303b; --mv-ink: #f3f6f8; --mv-ink-2: #8d9aa5; --mv-ink-3: #66737e;
  --mv-teal: #57d3c4; --mv-teal-bg: #0d2f2e; --mv-now: #ffb27a; --mv-ok: #5fd694; --mv-bad: #ff8c8c; --mv-warn: #f2c14e;
  font-family: "Avenir Next", "Nunito Sans", -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 19px; line-height: 1.4; color: var(--mv-ink); background: var(--mv-bg); margin: 0; padding: 0; text-align: left;
}
html, body, body.card, .card.nightMode, .card.night_mode { background: #070b10; }
body.card, .card #qa { margin: 0; padding: 0; }
.mv { max-width: 860px; margin: 0 auto; display: flex; flex-direction: column; height: 100vh; min-height: 560px; box-sizing: border-box; background: var(--mv-bg); }
.mv-hide, .mv-data { display: none !important; }
.mv button { font: inherit; color: inherit; cursor: pointer; margin: 0; min-height: 0; box-shadow: none; }
.mv button:focus-visible, .mv input:focus-visible { outline: 2px solid var(--mv-teal); outline-offset: 1px; }

/* the film */
.mv-stage { position: relative; flex: 0 0 auto; background: #000; display: flex; justify-content: center; }
.mv-media { width: 100%; display: flex; justify-content: center; }
.mv-media video { display: block; width: 100%; max-height: 44vh; object-fit: contain; background: #000; }
.mv-title { position: absolute; left: 14px; right: 14px; top: 10px; display: flex; justify-content: space-between; font-size: 13px; color: #fff; text-shadow: 0 1px 4px #000; opacity: .85; pointer-events: none; transition: opacity .3s; }
.mv-playing .mv-title { opacity: 0; }
.mv-big { position: absolute; left: 50%; top: 50%; width: 64px; height: 64px; margin: -32px 0 0 -32px !important; padding: 0 !important; border-radius: 50% !important; border: 0; background: rgba(0, 0, 0, .55); color: #fff !important; font-size: 26px !important; transition: opacity .2s; }
.mv-playing .mv-big { opacity: 0; pointer-events: none; }
.mv-tap { box-shadow: 0 0 0 4px var(--mv-now); }
.mv-sound .mv-stage { min-height: 104px; align-items: center; background: linear-gradient(135deg, #0d2f2e, #101922); }
.mv-sound.mv-playing .mv-title { opacity: .85; }
.mv-problem { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding: 20px; text-align: center; font-size: 15px; background: rgba(7, 11, 16, .94); color: var(--mv-warn); min-height: 90px; }
.mv-seek { flex: 0 0 auto; height: 10px; cursor: pointer; background: linear-gradient(var(--mv-line), var(--mv-line)) center / 100% 3px no-repeat; }
.mv-seek-on { height: 3px; position: relative; top: 3.5px; width: 0; background: var(--mv-teal); }

/* the tabs */
.mv-tabs { flex: 0 0 auto; display: flex; gap: 12px; overflow-x: auto; padding: 12px 14px 8px; scrollbar-width: none; }
.mv-tabs::-webkit-scrollbar { display: none; }
.mv-tab { flex: 0 0 auto; display: flex; gap: 8px; align-items: center; padding: 9px 18px; border-radius: 999px; border: 1px solid var(--mv-line); background: var(--mv-soft); color: #b9c6cf !important; font-size: 16px !important; }
.mv-tab.mv-picked { border-color: #2c7a72; background: var(--mv-teal-bg); color: var(--mv-teal) !important; }
.mv-icon { font-size: 14px; line-height: 1; filter: grayscale(1); }
.mv-bar { flex: 0 0 auto; display: flex; gap: 8px; padding: 0 14px 10px; border-bottom: 1px solid var(--mv-line); }
.mv-ctl { min-width: 42px; height: 32px; padding: 0 10px; border-radius: 9px; border: 1px solid var(--mv-line); background: transparent; color: var(--mv-ink-2) !important; font-size: 15px !important; }
.mv-word { font-size: 13px !important; font-weight: 600; }
.mv-ctl.mv-picked { color: var(--mv-teal) !important; border-color: #2c7a72; }

/* the panel of a tab */
.mv-panel { flex: 0 0 auto; padding: 10px 14px; border-bottom: 1px solid var(--mv-line); background: #0b1218; }
.mv-panel:empty { display: none; }
.mv-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 4px 0; }
.mv-ask, .mv-count { font-size: 14px; color: var(--mv-ink-2); }
.mv-score { color: var(--mv-teal); }
.mv-do { padding: 6px 16px; border-radius: 999px; border: 1px solid #2c7a72; background: var(--mv-teal-bg); color: var(--mv-teal) !important; font-size: 14px !important; }
.mv-do.mv-plain { border-color: var(--mv-line); background: transparent; color: var(--mv-ink-2) !important; }
.mv-turn { font-size: 15px; font-weight: 700; color: var(--mv-ink-2); }
.mv-turn.mv-yours { color: var(--mv-now); }
.mv-turn-bar { height: 3px; margin-top: 8px; background: var(--mv-line); border-radius: 3px; overflow: hidden; }
.mv-turn-on { height: 3px; width: 0; background: var(--mv-now); }
.mv-dict { width: 100%; box-sizing: border-box; font: inherit; font-size: 19px; color: var(--mv-ink); background: var(--mv-soft); border: 1px solid var(--mv-line); border-radius: 12px; padding: 10px 14px; margin: 4px 0; }
.mv-hint { font-size: 16px; letter-spacing: .08em; color: var(--mv-now); }
.mv-hint:empty { display: none; }
.mv-typed { font-size: 17px; color: var(--mv-ink-2); margin: 2px 0; }
.mv-voice:empty { display: none; }

/* the transcript */
.mv-list { flex: 1 1 0; min-height: 200px; box-sizing: border-box; overflow-y: auto; padding: 6px 0 20vh; position: relative; scrollbar-width: thin; scrollbar-color: var(--mv-line) transparent; }
.mv-line { display: flex; gap: 18px; padding: 9px 14px; border: 1px solid transparent; border-left: 0; border-right: 0; cursor: pointer; }
.mv-line.mv-on { background: #0f1e27; border-color: #2a4a50; }
.mv-time { flex: 0 0 auto; align-self: flex-start; width: 54px; padding: 2px 0 0; border: 0; background: none; color: var(--mv-ink-3) !important; font-size: 16px !important; letter-spacing: .04em; text-align: left; font-variant-numeric: tabular-nums; }
.mv-on .mv-time { color: var(--mv-teal) !important; font-weight: 700; }
.mv-text { flex: 1 1 auto; min-width: 0; }
.mv-en { font-size: 21px; font-weight: 500; letter-spacing: .01em; word-spacing: .12em; }
.mv-on .mv-en { font-weight: 700; }
.mv-vi { font-size: 17px; color: var(--mv-ink-2); margin-top: 3px; }
.mv-w { border-bottom: 3px solid transparent; }
.mv-w.mv-now { color: var(--mv-now); border-bottom-color: var(--mv-now); }
.mv-guess .mv-w.mv-now { color: #f3cfb3; border-bottom-color: transparent; }
.mv-masked .mv-w { color: var(--mv-ink-3); letter-spacing: .1em; }
.mv-w.mv-right { color: var(--mv-ok); }
.mv-w.mv-wrong { color: var(--mv-bad); text-decoration: underline; }
.mv-check { font-size: 14px; color: var(--mv-warn); margin-top: 4px; }
.mv-badline { font-size: 14px; color: var(--mv-warn); padding: 10px 14px; }
.mv-blank { font: inherit; text-align: center; color: var(--mv-ink); background: var(--mv-soft); border: 0; border-bottom: 2px solid var(--mv-teal); border-radius: 6px 6px 0 0; padding: 0 2px; }
.mv-blank.mv-right { color: var(--mv-ok); border-bottom-color: var(--mv-ok); }
.mv-blank.mv-wrong { color: var(--mv-bad); border-bottom-color: var(--mv-bad); text-decoration: line-through; }
.mv-answer { color: var(--mv-ok); margin-left: 6px; }

/* the back */
.mv-after { max-width: 860px; margin: 0 auto; padding: 12px 14px; box-sizing: border-box; font-size: 16px; background: var(--mv-bg); }
.mv-result { color: var(--mv-teal); margin: 2px 0; }
.mv-notes { background: var(--mv-soft); border: 1px solid var(--mv-line); border-radius: 12px; padding: 8px 12px; margin: 8px 0; }
.mv-foot { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px; font-size: 13px; color: var(--mv-ink-3); }

@media (max-width: 560px) {
  .mv-tab { padding: 8px 14px; font-size: 15px !important; }
  .mv-line { gap: 10px; }
  .mv-en { font-size: 19px; }
  .mv-vi { font-size: 16px; }
}
```
