# Movie Listening

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "movie-listening",
  "title": "Movie Listening",
  "intro": {
    "en": "A film or a podcast you have, cut into short cards. Listen, repeat the lines, then write what you hear.",
    "vi": "Phim hoặc podcast bạn có, cắt thành các thẻ ngắn. Nghe, nói theo lời thoại, rồi viết lại điều bạn nghe."
  },
  "summary": "Learn English from a film or a podcast you have, scene by scene. Each card is one scene: the film, or the podcast's wave, on top and its lines running under it, English with Vietnamese, the word being said underlined. Five ways to work on it: Listen first, Subtitles, Shadowing, Dictation and Fill in, where you answer inside the line itself. Voice and Auto on the card let Voice Answer hear you and Auto Flip go on from line to line. Add a Film turns one video or episode into one deck, with or without a subtitle file, and checks every clip's sound first. Nothing to listen to is included: add your own.",
  "summaries": {
    "vi": "Học tiếng Anh từ một bộ phim hoặc podcast bạn có, từng cảnh một. Mỗi thẻ là một cảnh: phim, hoặc sóng âm của podcast, ở trên, các câu thoại chạy ở dưới, tiếng Anh kèm tiếng Việt, từ đang nói được gạch chân. Có năm cách học: Listen first, Subtitles, Shadowing, Dictation và Fill in, và bạn trả lời ngay trong câu thoại. Voice và Auto trên thẻ để Voice Answer nghe bạn và Auto Flip tự đi từ câu này sang câu khác. Add a Film biến một video hoặc một tập podcast thành một deck, có hoặc không có file phụ đề, và kiểm tra âm thanh của từng đoạn trước. Mẫu không kèm gì để nghe: hãy thêm phim hoặc podcast của bạn."
  },
  "version": "1.2.0",
  "changes": [
    {
      "version": "1.2.0",
      "en": [
        "Podcasts too: Add a Film takes a sound file and cuts it into parts at the end of a sentence. Its card shows a wave that fills as you listen.",
        "From which share right the back suggests Good or Hard is yours to set: Features → Idea by Idea → Fine tuning. The card counts as before until you change it."
      ],
      "vi": [
        "Có cả podcast: Add a Film nhận file âm thanh và cắt thành từng phần ở cuối câu. Thẻ của nó có hình sóng âm đầy dần khi bạn nghe.",
        "Đúng từ bao nhiêu thì mặt sau gợi ý Good hay Hard: bạn tự đặt, ở Tính năng → Idea by Idea → Tinh chỉnh. Chưa đổi thì thẻ vẫn tính như cũ."
      ]
    },
    {
      "version": "1.1.0",
      "en": [
        "New look: the film, the five modes, then the lines running with the sound. Previous line, play and next line under them; the arrow keys do the same, and R repeats a line.",
        "In Dictation and Fill in you write inside the line, one line after another; Fill in now leaves out one word a line. An answered line is locked until the card comes back.",
        "Voice and Auto on the card turn on Voice Answer and Auto Flip for it, line by line. They replace the Shadowing feature and its Say it button.",
        "The back shows the share you got right and suggests a button; you still grade the card. The card is in English in both languages of Omnia. Your films and notes stay as they are."
      ],
      "vi": [
        "Giao diện mới: phim, năm chế độ, rồi các câu thoại chạy theo tiếng. Bên dưới có câu trước, phát và câu sau; các phím mũi tên làm việc tương tự, và R phát lại một câu.",
        "Ở Dictation và Fill in, bạn viết ngay trong câu thoại, lần lượt từng câu; Fill in giờ bỏ trống một từ mỗi câu. Câu đã trả lời được khóa cho đến khi thẻ quay lại.",
        "Voice và Auto trên thẻ bật Voice Answer và Auto Flip cho thẻ, từng câu một. Chúng thay cho tính năng Shadowing và nút Nói câu này.",
        "Mặt sau cho biết bạn đúng bao nhiêu phần và gợi ý một nút; bạn vẫn tự chấm thẻ. Chữ trên thẻ là tiếng Anh, dù Omnia dùng ngôn ngữ nào. Phim và note của bạn giữ nguyên."
      ]
    },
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
    "lesson_walk": {
      "default_on": true,
      "note_type": {
        "enabled": true,
        "suggest_good_from": 0.9,
        "suggest_hard_from": 0.7
      },
      "unused": [
        "grade_by",
        "opening",
        "answer_grading.choice_good_from"
      ]
    }
  },
  "settings": {
    "voice_answer": {
      "cards": {
        "Scene": {
          "mode": "auto",
          "say_verdict": false,
          "say_again_when_wrong": true,
          "say_again_tries": 2,
          "move_on_when_right": true
        }
      },
      "off": [
        "Scene"
      ]
    },
    "auto_flip": {
      "cards": {
        "Scene": {
          "mode": "auto",
          "delay_question_seconds": 20,
          "delay_answer_seconds": 5
        }
      },
      "off": [
        "Scene"
      ]
    },
    "audio_speed": {
      "off": [
        ""
      ]
    }
  },
  "recommended": [
    {
      "card": "Scene",
      "feature": "Idea by Idea",
      "setting": "On (set up by Install)",
      "why": "Voice Answer and Auto Flip then work on each line of the scene. You still grade the card."
    },
    {
      "card": "Scene",
      "feature": "Voice Answer",
      "setting": "Set up but off until you press Voice on the card: hands-free, Say it again when it was wrong (2 tries), Move on when it was right",
      "why": "It hears the line you repeat, or the words you would write."
    },
    {
      "card": "Scene",
      "feature": "Auto Flip",
      "setting": "Set up but off until you press Auto on the card: 20 s to answer a line, 5 s to read it",
      "why": "It shows a line's answer when its time is up, then goes on to the next line."
    }
  ]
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
    START_MODE: "auto",    // what a card opens on: listen, subs, shadow, dict, fill, or "auto" (a new scene: listen; later: what you used last)
    AUTOPLAY: true,        // play the scene when the card opens
    READ_SECONDS: 2,       // ... after this long, to read what is going on
    LINE_TAIL_MS: 150,     // a line plays this much past its end, so its last sound is not cut
    REPEAT_SHARE: 1.4,     // Shadowing with Voice and Auto off: the pause lasts this many times the line
    REPEAT_LEAST_MS: 1500, // ... and at least this long
    ASK_SECONDS: 15,       // Auto without Omnia: time to answer a line, or after the scene has played
    ANSWER_SECONDS: 5,     // Auto without Omnia: time to read its answer
    GOOD_FROM: 0.9,        // the back suggests Good from this share right (with Omnia: Idea by Idea's settings)
    HARD_FROM: 0.7         // ... and Hard from this one, else Again
  };
  /* ===== end of settings ===== */
</script>
<div class="mv" id="mv" data-omnia-walk="film" lang="en">
  <div class="mv-head">
    <div class="mv-title"><h1 id="mv-scene">{{Scene}}</h1><span id="mv-film">{{Film}}</span></div>
    <div class="mv-switches" id="mv-switches"></div>
    <p class="mv-about"><span id="mv-about"></span> <b id="mv-task"></b></p>
  </div>
  <div class="mv-media" id="mv-media">{{Clip}}</div>
  <div class="mv-problem mv-hide" id="mv-problem"></div>
  <div class="mv-modes" id="mv-modes" role="group" aria-label="Practice"></div>
  <div class="mv-score" id="mv-score" aria-live="polite"></div>
  <div class="mv-list" id="mv-list"></div>
  <div class="mv-bar" id="mv-bar"></div>
</div>
<div class="mv-data" hidden><div id="mv-d-id">{{ID}}</div><div id="mv-d-lines">{{Lines}}</div><div id="mv-d-words">{{Words}}</div><div id="mv-d-check">{{Check}}</div></div>
<script>
/* The Movie Listening card: a scene of a film, its lines running under it, five ways to work on
   them. It works without Omnia: the film, the lines, typing and checking all run here.
   With Omnia (the feature lesson_walk, "Idea by Idea") a line is a step: Voice Answer and Auto Flip
   do for it what they do for a card. The page says begin (the lines of this mode, or none; the
   learner grades the card), away (a line plays), ask (it is over: answer; with no index: the scene
   is, and asked nothing), answer, shown (its
   answer is on screen), typing, focus and switch; it hears window.omniaLesson.take({type:
   listening | deaf | again | mark | tick | expire | next | pause | enter}). Every pycmd call is
   behind typeof pycmd. The back is the front with #mv-back before it: every line is shown, with how
   the exercises went. Film text is always written as text, never as HTML. Never write a field
   reference inside a script: Anki fills it in, even inside a comment. */
(function () {
  "use strict";
  var root = document.getElementById("mv");
  if (!root) return;
  if (window.__mvStop) { try { window.__mvStop(); } catch (e) { /* the card before is gone */ } }

  var MODES = [["listen", "Listen first"], ["subs", "Subtitles"], ["shadow", "Shadowing"], ["dict", "Dictation"], ["fill", "Fill in"]];
  var TASKS = {listen: "Listen without reading. Click a line to see it.", subs: "Watch and read along.",
    shadow: "Hear a line, then say it.", dict: "Write each line you hear.", fill: "Write the missing word of each line."};
  var ASKING = {shadow: true, dict: true, fill: true};
  var RATES = [1, 0.75, 0.5, 1.25];
  var LOOK = 1500;   /* a verdict stays on screen this long before a voice goes on, in ms */
  var STORE = "movie.last";
  var NO_CLIP = "This app cannot play the clip. Video needs Anki on a computer, AnkiDroid, or a recent iPhone; a film added as Sound only plays everywhere.";
  var NO_LINES = "This note has no readable lines. Each one is: 0:01.0 - 0:02.5 | English | Vietnamese";
  var ICONS = {prev: "M6 5h2.5v14H6zM20 5v14L9.5 12z", play: "M7 4.5v15l13-7.5z", pause: "M6 5h4v14H6zM14 5h4v14h-4z", next: "M15.5 5H18v14h-2.5zM4 5v14l10.5-7z"};

  function $(id) { return document.getElementById(id); }
  function el(parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  }
  /* A button of the card ("tappable": AnkiDroid leaves a tap on it to the card). */
  function button(parent, cls, text, run) {
    var b = el(parent, "button", cls + " tappable", text);
    b.type = "button";
    b.addEventListener("click", function (ev) {
      if (ev && ev.stopPropagation) ev.stopPropagation();
      run(ev);
    });
    return b;
  }
  function icon(b, name) {
    b.innerHTML = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="' + ICONS[name] + '"></path></svg>';
  }
  function empty(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function recall(name) {
    try { return window.localStorage.getItem("movie." + name); } catch (e) { return null; }
  }
  function remember(name, value) {
    try { window.localStorage.setItem("movie." + name, String(value)); } catch (e) { /* this card only */ }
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
  /* Which of the expected words were given, in order (the longest run of matches); null: a mark or
     a note, which nobody says. */
  function matched(expected, given) {
    var want = [], got = [], owner = [], i, j;
    expected.forEach(function (w, n) { sounds(w).forEach(function (s) { want.push(s); owner.push(n); }); });
    given.split(/\s+/).forEach(function (w) { got = got.concat(sounds(w)); });
    var t = [];
    for (i = want.length; i >= 0; i--) {
      t[i] = [];
      for (j = got.length; j >= 0; j--) {
        t[i][j] = i === want.length || j === got.length ? 0
          : want[i] === got[j] ? 1 + t[i + 1][j + 1] : Math.max(t[i + 1][j], t[i][j + 1]);
      }
    }
    var ok = expected.map(function (w) { return sounds(w).length ? true : null; });
    for (i = 0, j = 0; i < want.length;) {
      if (j < got.length && want[i] === got[j]) { i++; j++; }
      else if (j < got.length && t[i][j + 1] >= t[i + 1][j]) j++;
      else { ok[owner[i]] = false; i++; }
    }
    return {ok: ok, extra: got.length > t[0][0]};
  }

  /* ----- the missing word of Fill in ----- */
  var SKIP = " that this these those with from have what when where which would could should there their they them then than your yours about into just like been were will because really very some much many here ";
  var EDGE = /^([^A-Za-z0-9\u00c0-\u024f]*)(.*?)([^A-Za-z0-9\u00c0-\u024f]*)$/;
  function chance(seed) {
    var h = 2166136261;
    for (var i = 0; i < seed.length; i++) { h ^= seed.charCodeAt(i); h = Math.imul(h, 16777619); }
    return (h >>> 0) / 4294967296;
  }
  /* The same telling word each time for a note, or -1: a line too short to miss one. */
  function gapOf(line, i) {
    var best = -1, least = 2;
    if (line.words.length < 2) return -1;
    line.words.forEach(function (w, n) {
      var bare = w.toLowerCase().replace(/\u2019/g, "'").replace(/[^a-z'\u00c0-\u024f]/g, "");
      if (bare.length < 4 || bare.indexOf("'") >= 0 || SKIP.indexOf(" " + bare + " ") >= 0) return;
      var key = chance(note.id + i + ":" + n + bare);
      if (key < least) { least = key; best = n; }
    });
    return best;
  }

  /* ----- state: goes from the front to the back ----- */
  var note = readNote(), lines = note.lines, BACK = !!$("mv-back"), LIVE = typeof pycmd === "function";
  lines.forEach(function (line, i) { line.gap = gapOf(line, i); });
  var facts = window.omniaCard, card = facts && facts.card_id ? facts.card_id : null;
  function saved() {
    var s = window.__mvLast;
    if (!s || s.id !== note.id) {
      try { s = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { s = null; }
    }
    return s && s.id === note.id && s.marks ? s : null;
  }
  /* A new scene is listened to first; one met before opens on what was used last. */
  function firstMode() {
    var known = MODES.map(function (m) { return m[0]; }), used = recall("mode");
    if (known.indexOf(CFG.START_MODE) >= 0) return CFG.START_MODE;
    var met = facts && facts.reps > 0 || recall("met." + note.id);
    return met && known.indexOf(used) >= 0 ? used : "listen";
  }
  /* marks: what each line came to, by exercise: {text, ok (word by word), right, said}. */
  var state = BACK && saved() || {id: note.id, mode: firstMode(), line: 0, read: {}, marks: {shadow: {}, dict: {}, fill: {}}};
  var mode = BACK ? "back" : state.mode, at = Math.max(0, Math.min(state.line, lines.length - 1));
  function save() {
    if (BACK) return;
    state.mode = mode;
    state.line = at;
    window.__mvLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  }
  function mark(i) { return ASKING[mode] ? state.marks[mode][i] : undefined; }
  /* The lines this mode asks, in order: a line's place there is its index for Omnia. */
  function places(name) {
    if (!ASKING[name]) return [];
    return lines.map(function (_, i) { return i; }).filter(function (i) {
      return name === "fill" ? lines[i].gap >= 0 : lines[i].words.some(function (w) { return sounds(w).length; });
    });
  }
  var asked = places(mode);
  function place(i) { return asked.indexOf(i); }
  function left() { return asked.filter(function (i) { return !mark(i); }); }
  function bare(line) { return EDGE.exec(line.words[line.gap])[2]; }

  /* ----- Omnia ----- */
  var omnia = null, voice = false, auto = false, live = true;
  function post(op, data, reply) {
    if (typeof pycmd !== "function" || !card) return;
    data.card_id = card;
    pycmd("omnia:" + JSON.stringify({plugin: "lesson_walk", op: op, data: data}), reply || function () { /* nothing to do */ });
  }
  function tell(op, data, reply) { if (omnia && !BACK) post(op, data || {}, reply); }
  /* What this mode asks, told again at each change of mode; nothing while it only plays. */
  function begin() {
    if (BACK) return;
    var here = mode;
    post("begin", {grade: "learner", exercise: mode, ideas: asked.map(function (i) {
      var line = lines[i], fill = mode === "fill";
      return {label: "Line " + (i + 1), answer: fill ? bare(line) : line.en, loose: true,
        context: fill ? line.words.map(function (w, n) { return n === line.gap ? "___" : w; }).join(" ") : ""};
    })}, function (r) {
      if (!r || !r.ok || !live || here !== mode) return;
      omnia = r;
      if (holding) tell("focus", {held: true});   /* the box had the keyboard before Omnia answered */
      (r.marks || []).forEach(function (m) {   /* drawn again in the same showing */
        var i = asked[m.index];
        if (i !== undefined && !mark(i)) { take(i, m.heard, m.right, true); drawRow(i); }
      });
      switches(r);
      if (phase === "ask" || phase === "over") ask();
      else if (phase) tell("shown", {index: place(at)});
      else if (place(at) >= 0) tell("away", {index: place(at)});
    });
  }

  /* ----- the clip ----- */
  var media = $("mv-media") && $("mv-media").querySelector("video, audio");
  /* A podcast has nothing to watch: a wave stands for the picture, filled as far as it was heard. */
  var TALK = !!media && media.getAttribute("data-kind") === "podcast", heard = TALK ? wave() : null;
  function wave() {
    var d = "", seed = chance(note.id) * 9;
    for (var i = 0; i < 60; i++) {
      var half = 4 + Math.round(24 * Math.abs(Math.sin(i * 1.9 + seed) * Math.sin(i * 0.37 + seed * 3)));
      d += "M" + (5 + i * 10) + " " + (32 - half) + "v" + 2 * half;
    }
    var svg = '<svg viewBox="0 0 600 64" preserveAspectRatio="none" aria-hidden="true"><path d="' + d + '"></path></svg>';
    var box = el($("mv-media"), "div", "mv-wave"), over = el(box, "div", "mv-heard");
    el(box, "div").innerHTML = over.innerHTML = svg;
    box.addEventListener("click", function () { toggle(); });
    return over;
  }
  if (TALK) TASKS.subs = "Listen and read along.";
  var rate = Number(recall("rate")) || 1, showVi = recall("vi") !== "0";
  var stopAt = null, onStop = null, held = -1, looped = -1, frame = 0, active = -1, activeWord = -1, touched = 0, opening = 0;
  function trouble(text) {
    $("mv-problem").textContent = text;
    $("mv-problem").classList.toggle("mv-hide", !text);
  }
  function now() { return media ? media.currentTime || 0 : 0; }
  function paused() { return !media || media.paused !== false; }
  function halt() { if (media && media.pause) media.pause(); }
  function drop() { stopAt = null; onStop = null; }
  /* The scene waits a moment as the card opens, so its title and situation can be read first. */
  function opened() {
    clearTimeout(opening);
    opening = 0;
    if (ASKING[mode]) go(at); else playFrom(0);
  }
  function hold() {
    if (!opening) return false;
    clearTimeout(opening);
    opening = 0;
    return true;
  }
  function start() {
    hold();
    if (!media || !media.play) return;
    media.playbackRate = rate;
    var going = media.play();
    if (going && going.catch) going.catch(function (e) {
      if (e && e.name === "NotAllowedError") playButton.classList.add("mv-tap");
    });
  }
  function playFrom(t) {
    drop();
    held = -1;
    if (media) media.currentTime = Math.max(0, t);
    start();
  }
  /* One line, stopping at its end; then done(). */
  function playLine(i, done) {
    var line = lines[i];
    halt();
    playFrom(line.start);
    held = i;   /* it stays the current line after its end */
    stopAt = line.end + CFG.LINE_TAIL_MS / 1000;
    onStop = done;
    if (!media || media.error) later(0, function () { drop(); done(); });
  }
  /* The end of the line being repeated while R is held, or of the line that was to play. */
  function over(t) {
    var ended = media && media.ended;
    if (looped >= 0 && lines[looped] && (ended || t >= lines[looped].end + CFG.LINE_TAIL_MS / 1000)) {
      media.currentTime = lines[looped].start;
      if (ended) start();
    } else if (stopAt !== null && (ended || t >= stopAt)) {
      var done = onStop;
      drop();
      halt();
      if (done) done();
    }
  }
  function tick() {
    if (!live) return;
    if (heard && media.duration > 0) heard.style.clipPath = "inset(0 " + (100 - now() / media.duration * 100) + "% 0 0)";
    over(now());
    if (!phase && !BACK && !ASKING[mode] && lines.length && media && media.ended) sceneOver();
    follow(now());
    var on = !paused();
    if (on !== shownPlaying) {
      shownPlaying = on;
      icon(playButton, on ? "pause" : "play");
      playButton.setAttribute("aria-label", on ? "Pause" : "Play");
      if (on) playButton.classList.remove("mv-tap");
    }
    if (on && window.requestAnimationFrame) {
      window.cancelAnimationFrame(frame);
      frame = window.requestAnimationFrame(tick);
    }
  }

  /* ----- following the film ----- */
  var list = $("mv-list"), drawn = [], shownPlaying = null, playButton = null, count = null;
  function lineAt(t) {
    var found = 0;
    lines.forEach(function (line, i) { if (line.start <= t + 0.05) found = i; });
    return found;
  }
  function follow(t) {
    if (!lines.length) return;
    var i = held >= 0 ? held : ASKING[mode] ? at : lineAt(t);
    if (i !== active) light(i);
    var line = lines[i], w = -1, into = t - line.start;
    if (into >= -0.05 && t <= line.end + 0.2) {
      for (var n = 0; n < line.at.length; n++) if (line.at[n] <= into + 0.05) w = n;
    }
    if (w === activeWord) return;
    say(i, activeWord, false);
    say(i, w, true);
    activeWord = w;
  }
  function say(i, w, on) {
    var word = drawn[i] && drawn[i].words[w];
    if (word) word.classList.toggle("mv-now", on);
  }
  /* Line i is the current one: lit, and in the middle of the list. */
  function light(i) {
    if (drawn[active]) {
      drawn[active].box.classList.remove("mv-on");
      say(active, activeWord, false);
    }
    active = i;
    activeWord = -1;
    if (!ASKING[mode]) at = i;
    if (count && lines.length) count.textContent = "Line " + (i + 1) + " of " + lines.length;
    if (!drawn[i]) return;
    drawn[i].box.classList.add("mv-on");
    centre();
    save();
  }
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function centre() {
    if (!drawn[active] || Date.now() - touched < 2500) return;   /* the learner is scrolling */
    /* A line taller than the list shows its beginning. */
    var box = drawn[active].box, top = box.offsetTop - Math.max(0, list.clientHeight - box.offsetHeight) / 2;
    if (list.scrollTo) list.scrollTo({top: top, behavior: still ? "auto" : "smooth"});
    else list.scrollTop = top;
  }

  /* ----- the lines ----- */
  var field = null, typed = "", told = false, holding = false, skip = -1, status = null, bar = null, main = null;
  function stamp(s) {
    var m = Math.floor(s / 60), r = Math.floor(s % 60);
    return (m < 10 ? "0" : "") + m + ":" + (r < 10 ? "0" : "") + r;
  }
  function drawList() {
    empty(list);
    drawn = [];
    active = activeWord = -1;
    note.bad.forEach(function (row) { el(list, "div", "mv-badline", "This line cannot be read: " + row); });
    if (!lines.length) el(list, "div", "mv-badline", NO_LINES);
    lines.forEach(function (_, i) {
      var box = el(list, "div", "mv-line tappable");
      box.addEventListener("click", function () {
        if (mode === "listen" && !state.read[i]) { state.read[i] = true; drawRow(i); }
        touched = 0;
        go(i);
      });
      drawn.push({box: box, words: []});
      drawRow(i);
    });
    light(at);
  }
  /* The exercise whose marks the lines show: this one, or on the back the one worked on last. */
  var worked = !BACK ? "" : [state.mode, "dict", "fill", "shadow"].filter(function (name) {
    return Object.keys(state.marks[name] || {}).length;
  })[0] || "";
  if (worked) {   /* the back opens on the first line missed */
    at = Math.max(0, lines.findIndex(function (_, i) { return (state.marks[worked][i] || {}).right === false; }));
  }
  function drawRow(i) {
    var row = drawn[i], line = lines[i], m = BACK ? (state.marks[worked] || {})[i] : mark(i), box = row.box, now = i === at && ASKING[mode];
    var hidden = mode === "listen" && !state.read[i] || mode === "dict" && !m;
    var gap = (mode === "fill" || worked === "fill" && m) ? line.gap : -1;
    if (now) letGo();
    empty(box);
    box.className = "mv-line tappable" + (i === active ? " mv-on" : "") + (hidden ? " mv-masked" : "") +
      (line.timed ? "" : " mv-guess") + (m && m.right === true ? " mv-ok" : m && m.right === false ? " mv-no" : "");
    var time = button(box, "mv-time", stamp(line.start), function () { touched = 0; go(i); });
    if (m && typeof m.right === "boolean") {
      var sign = el(time, "span", "mv-sign", m.right ? " \u2713" : " \u2717");
      sign.setAttribute("aria-label", m.right ? "right" : "missed");
    }
    var body = el(box, "div", "mv-text"), en = null, writes = now && mode === "dict" && !m;
    row.words = [];
    if (writes) answerBox(el(body, "div", "mv-ask"), "Write what you hear", false);
    else en = el(body, "div", "mv-en");
    line.words.forEach(function (word, n) {
      if (!en) return;
      if (n) en.appendChild(document.createTextNode(" "));
      if (n === gap && !m) {
        var part = EDGE.exec(word), slot = el(en, "span", "mv-slot", part[1]);
        if (now) answerBox(slot, "", part[2].length);
        else el(slot, "span", "mv-gap", "\u2003\u2003\u2003");
        slot.appendChild(document.createTextNode(part[3]));
        row.words.push(null);
        return;
      }
      var span = el(en, "span", "mv-w", hidden ? "\u2022\u2022\u2022" : word);
      var ok = m && m.ok && (gap < 0 || n === gap) ? m.ok[gap < 0 ? n : 0] : null;
      if (typeof ok === "boolean") span.classList.add(ok ? "mv-right" : "mv-wrong");
      row.words.push(hidden ? null : span);
    });
    var verdict = el(body, "div", "mv-verdict");
    if (now) {
      status = el(verdict, "div", "mv-say");
      status.setAttribute("aria-live", "polite");
    }
    if (m && m.right === false && (now || BACK)) {
      el(verdict, "div", "mv-given", m.text ? (m.said ? "You said: " : "You wrote: ") + m.text : "No answer");
    }
    var seen = mode === "dict" || mode === "fill" ? m || place(i) < 0 : !hidden;
    if (line.vi && showVi && seen) {
      var vi = el(body, "div", "mv-vi", line.vi);
      vi.setAttribute("lang", "vi");
    }
    if (line.check && (mode === "subs" || BACK)) el(body, "div", "mv-check", "\u26a0 Check this line: " + line.check);
    if (!now) return;
    bar = el(el(body, "div", "mv-turn"), "div", "mv-turn-on");
    /* The one main button: Check (Skip, for an empty box), then Next. */
    if (field || m) main = button(el(box, "div", "mv-do"), "mv-go", !m ? "Check" : left().length ? "Next" : "See result", press);
    tellState();
  }
  /* The answer box, in the line itself; size: the letters of the missing word. */
  function answerBox(parent, hint, size) {
    field = el(parent, "input", "mv-field tappable");
    field.type = "text";
    field.value = typed;
    field.placeholder = hint;
    field.setAttribute("aria-label", size ? "The missing word" : "Write the line");
    ["autocomplete", "autocapitalize", "autocorrect"].forEach(function (name) { field.setAttribute(name, "off"); });
    field.setAttribute("spellcheck", "false");
    if (size) field.style.width = Math.max(5, size + 3) + "ch";
    var mine = field;
    mine.addEventListener("click", function (ev) { ev.stopPropagation(); });
    /* What is typed is the box's own: no key of it reaches the app's shortcuts. */
    ["keydown", "keypress", "keyup"].forEach(function (kind) {
      mine.addEventListener(kind, function (ev) { ev.stopPropagation(); });
    });
    mine.addEventListener("focus", function () { holding = true; tell("focus", {held: true}); });
    mine.addEventListener("blur", function () { if (field === mine) free(); });
    mine.addEventListener("input", function () {
      typed = mine.value;
      if (skip >= 0) { skip = -1; main.textContent = "Check"; }
      if (told) return;
      told = true;
      hearing = false;
      tellState();
      tell("typing");
    });
  }
  function free() {
    if (holding) tell("focus", {held: false});
    holding = false;
  }
  function letGo() {
    free();
    field = status = bar = main = null;
  }
  /* The keyboard to the box on a computer; on a phone it would hide the film. */
  function focus() { if (field && LIVE) field.focus({preventScroll: true}); }

  /* ----- one line after another ----- */
  /* phase: "" while a line plays, "ask" once it waits for its answer, "shown" with its answer, "over"
     once a scene that asked nothing has played to its end. */
  var phase = "", turn = 0, timers = [], counting = 0, since = 0, hearing = false, again = false, pressed = 0, own = false, ended = false, closing = false;
  function later(ms, run) {
    var mine = turn;
    timers.push(setTimeout(function () { if (live && mine === turn) run(); }, ms));
  }
  /* Off the line on screen: its clocks, and Omnia's microphone and timer. */
  function leave() {
    hold();
    if (phase === "over") {
      tell("away");
      if (!LIVE) empty($("mv-score"));
    }
    closing = false;
    turn += 1;
    timers.forEach(clearTimeout);
    timers = [];
    secondsLeft(null);
    drop();
    hearing = again = own = false;
    looped = -1;
    phase = "";
  }
  /* Go to line i and play it: the film goes on from there, or stops for the line's answer. */
  function go(i) {
    if (!lines[i]) return;
    var before = at;
    leave();
    if (!ASKING[mode]) {
      playFrom(lines[i].start);
      light(i);
      return;
    }
    if (i !== at) { typed = ""; told = false; skip = -1; }
    at = i;
    if (before !== i) drawRow(before);
    drawRow(i);
    if (active === i) centre();
    else light(i);
    if (place(i) >= 0) tell("away", {index: place(i)});
    playLine(i, played);
    focus();
  }
  function played() {
    if (place(at) < 0) {   /* nothing to ask in it: the film goes on */
      if (left().length) next();
      else if (closing) toTheEnd();
    } else if (mark(at)) show();
    else {
      phase = "ask";
      since = Date.now();
      tellState();
      focus();
      if (omnia) ask();
      else { countDown(CFG.ASK_SECONDS); ownTurn(); }
    }
  }
  function ask() {
    tell("ask", phase === "over" ? {} : {index: place(at)}, function (r) {
      if (live && phase === "ask" && (!r || !r.by)) ownTurn();
    });
  }
  /* Listen first or Subtitles has played to its end: with Auto on the card turns over in time. */
  function sceneOver() {
    phase = "over";
    if (omnia) ask();
    else timeOver();
  }
  /* Auto by the page itself; a phone's page cannot turn the card, so it says how to grade it. */
  function timeOver() {
    if (LIVE) countDown(CFG.ASK_SECONDS);
    else if (auto) drawScore();
  }
  function show() {
    phase = "shown";
    since = Date.now();
    tellState();
    tell("shown", {index: place(at)});
    if (!omnia) countDown(CFG.ANSWER_SECONDS);
  }
  /* Shadowing with nobody listening or counting: a pause as long as the line asks for. */
  function ownTurn() {
    if (mode !== "shadow" || own || phase !== "ask") return;
    var line = lines[at], ms = Math.max(CFG.REPEAT_LEAST_MS, (line.end - line.start) * CFG.REPEAT_SHARE * 1000);
    own = true;
    tellState();
    if (bar) {
      bar.style.transition = "none";
      bar.style.width = "0";
      void bar.offsetWidth;
      bar.style.transition = "width " + ms + "ms linear";
      bar.style.width = "100%";
    }
    later(ms, pass);
  }
  /* A line said with nobody to judge it: done, neither right nor wrong. */
  function pass() {
    state.marks.shadow[at] = {text: "", ok: null, right: null, said: false};
    save();
    if (left().length) next();
    else { leave(); drawRow(at); }
  }
  /* The next line that waits, in film order, then those skipped; after the last one, the result. */
  function next() {
    var rest = left(), i = at + 1;
    if (!rest.length) { toTheEnd(); return; }
    while (i < lines.length && place(i) >= 0 && mark(i)) i++;
    go(i < lines.length ? i : rest[0]);
  }
  /* Every line is answered: what is left of the scene still plays, then the card turns over. */
  function toTheEnd() {
    var i = at + 1;
    if (i >= lines.length || lines.some(function (_, n) { return n >= i && place(n) >= 0; })) { finish(); return; }
    go(i);
    closing = true;
  }
  function finish() {
    leave();
    halt();
    save();
    if (ended && LIVE) return;
    ended = true;
    if (LIVE) pycmd("ans");
    else drawScore();
  }

  /* ----- answers ----- */
  /* Keep what line i came to; judged by Omnia (what it heard), or here (right undefined). */
  function take(i, text, right, said) {
    var line = lines[i], fill = mode === "fill", found = matched(fill ? [bare(line)] : line.words, text || "");
    if (typeof right !== "boolean") right = found.ok.indexOf(false) < 0 && !(fill && found.extra);
    if (fill) found.ok = [right];
    state.marks[mode][i] = {text: String(text || "").trim(), ok: found.ok, right: right, said: said};
    save();
    return right;
  }
  function answer(text, expired) {
    if (mark(at) || place(at) < 0) return;
    if (mode === "shadow") {   /* its text is on screen: there is no answer to show */
      state.marks.shadow[at] = {text: "", ok: null, right: null, said: false};
      save();
      next();
      return;
    }
    var i = at, ms = phase === "ask" ? Date.now() - since : 0, right = take(i, text, undefined, false);
    tell("answer", {index: place(i), text: text, option: null, right: right, elapsed_ms: ms, expired: expired});
    leave();
    halt();
    drawRow(i);
    centre();
    show();
  }
  /* Enter and the main button: Check, then Next. An empty box asks once more, as Skip: an answer
     is kept for good. Two presses within 0.4 s are one. */
  function press() {
    if (!ASKING[mode] || Date.now() - pressed < 400) return;
    pressed = Date.now();
    if (mark(at) || place(at) < 0) next();
    else if (field && !field.value.trim() && skip !== at) {
      skip = at;
      main.textContent = "Skip";
      field.placeholder = "No answer yet";
      focus();
    } else answer(field ? field.value : "", false);
  }
  /* What the current line says of itself: whose turn it is, the microphone, the verdict. */
  function tellState() {
    if (!status) return;
    var m = mark(at), text = "";
    if (again) text = "Say it again";
    else if (hearing) text = "Listening";
    else if (m && typeof m.right === "boolean") text = m.right ? "\u2713 Correct" : "\u2717 Not quite";
    /* With Voice on, only once the microphone hears: a line said before that is lost. */
    else if (mode === "shadow" && phase === "ask" && !voice) text = "Your turn: say it";
    status.textContent = text;
    status.className = "mv-say" + (hearing || again ? " mv-mic" : m ? "" : " mv-yours");
    bar.parentNode.classList.toggle("mv-hide", !own);
  }

  /* ----- Voice and Auto: Voice Answer and Auto Flip on this card ----- */
  var buttons = {};
  function drawSwitches() {
    var box = $("mv-switches");
    empty(box);
    [["voice", "Voice", "Voice Answer on this card"], ["auto", "Auto", "Auto Flip on this card"]].forEach(function (s) {
      buttons[s[0]] = button(box, "mv-switch", s[1], function () { turnOn(s[0]); });
      buttons[s[0]].title = s[2] + ": in Shadowing, Dictation and Fill in";
    });
    buttons.left = el(buttons.auto, "span", "mv-left");
    switches({auto: recall("auto") === "1"});
  }
  function switches(r) {
    voice = !!r.voice;
    auto = !!r.auto;
    buttons.voice.setAttribute("aria-pressed", String(voice));
    buttons.auto.setAttribute("aria-pressed", String(auto));
    buttons.voice.classList.toggle("mv-hide", !omnia);
    if (!auto) secondsLeft(null);
  }
  function turnOn(what) {
    var on = !(what === "voice" ? voice : auto);
    if (!omnia) {
      remember("auto", on ? "1" : "0");
      switches({auto: on});
      if (phase === "over") timeOver();
      else if (phase) countDown(phase === "shown" ? CFG.ANSWER_SECONDS : CFG.ASK_SECONDS);
      return;
    }
    tell("switch", {what: what, on: on}, function (r) {
      if (!r || !live) return;
      switches(r);
      if (phase !== "ask") return;
      if (voice || auto) {   /* theirs now: the page's own pause ends */
        timers.forEach(clearTimeout);
        own = false;
        tellState();
      } else ownTurn();
    });
  }
  /* The seconds left, in the Auto switch; null: none are counted. */
  function secondsLeft(n) {
    clearTimeout(counting);
    if (buttons.left) buttons.left.textContent = n === null ? "" : n + " s";
  }
  /* With no Omnia the page counts for itself: a line's answer, then the next line. */
  function countDown(n) {
    secondsLeft(null);
    if (omnia || !auto || mode === "shadow") return;
    secondsLeft(n);
    counting = setTimeout(function () {
      if (!live || !phase) return;
      if (n > 1) countDown(n - 1);
      else if (phase === "over") finish();
      else if (phase === "ask") answer(field ? field.value : "", true);
      else next();
    }, 1000);
  }

  /* ----- what Omnia says ----- */
  var waited = false, unread = false;
  window.omniaLesson = {take: function (message) {
    var d = message || {}, here = ASKING[mode] && d.index === place(at);
    if (BACK || !live) return;
    if (d.type === "listening" || d.type === "again") {
      if (here && !phase) { halt(); drop(); phase = "ask"; since = Date.now(); }
      hearing = here && d.type === "listening";
      again = here && d.type === "again";
      tellState();
    } else if (d.type === "deaf") {
      if (here) hearing = again = false;
      tellState();
    } else if (d.type === "mark" && d.exercise && d.exercise !== mode) {
      return;   /* of a mode just left: Omnia keeps it, and says it again there */
    } else if (d.type === "mark" && asked[d.index] !== undefined && !mark(asked[d.index])) {
      take(asked[d.index], d.heard, !!d.right, true);
      if (here) { leave(); halt(); }
      drawRow(asked[d.index]);
      if (here) { centre(); show(); }
    } else if (d.type === "tick") {
      secondsLeft(phase && d.seconds > 0 ? d.seconds : null);
    } else if (d.type === "expire") {
      if (phase === "over" && d.index === null) finish();
      else if (here && !mark(at)) answer(field ? field.value : "", true);
    } else if (d.type === "next") {
      if (here && mark(at)) later(Math.max(0, phase === "shown" ? LOOK - (Date.now() - since) : 0), next);
    } else if (d.type === "pause") {
      if (d.on) { unread = hold(); waited = !paused(); halt(); }
      else if (unread) opened();
      else if (waited) start();
      if (!d.on) waited = unread = false;
    } else if (d.type === "enter") press();
  }};

  /* ----- the modes, and the buttons under the lines ----- */
  function drawModes() {
    var box = $("mv-modes");
    empty(box);
    $("mv-task").textContent = TASKS[mode] || "";
    if (BACK) return;
    MODES.forEach(function (m) {
      var b = button(box, "mv-mode", m[1], function () { open(m[0]); });
      b.setAttribute("data-mode", m[0]);
      b.setAttribute("aria-pressed", String(m[0] === mode));
      if (m[0] === mode) box.scrollLeft = (b.offsetLeft || 0) - (box.clientWidth - b.offsetWidth) / 2;
    });
  }
  function open(name) {
    leave();
    halt();
    held = -1;
    mode = name;
    remember("mode", mode);
    asked = places(mode);
    typed = "";
    told = false;
    skip = -1;
    var i = at;
    if (ASKING[mode] && left().length) while (place(i) < 0 || mark(i)) i = (i + 1) % lines.length;
    at = i;
    begin();
    drawModes();
    letGo();
    drawList();
    go(at);
  }
  function step(by) {
    touched = 0;
    go(Math.max(0, Math.min(lines.length - 1, active + by)));
  }
  /* R: the line again; held down, over and over until it is let go. */
  function repeat() {
    var i = Math.max(0, active);
    touched = 0;
    go(i);
    looped = document.hasFocus && document.hasFocus() ? i : -1;
  }
  function toggle() {
    if (!paused()) halt();
    else if (opening) opened();
    else if (phase === "over") { leave(); playFrom(0); }
    else if (ASKING[mode] && stopAt === null) go(at);
    else start();
  }
  function drawBar() {
    var box = $("mv-bar");
    empty(box);
    function control(name, label, run) {
      var b = button(box, "mv-ctl" + (name === "play" ? " mv-main" : ""), "", run);
      icon(b, name);
      b.setAttribute("aria-label", label);
      return b;
    }
    control("prev", "Previous line", function () { step(-1); });
    playButton = control("play", "Play", toggle);
    control("next", "Next line", function () { step(1); });
    count = el(box, "span", "mv-count");
    var speed = button(box, "mv-ctl mv-word", rate + "\u00d7", function () {
      rate = RATES[(RATES.indexOf(rate) + 1) % RATES.length];
      remember("rate", rate);
      if (media) media.playbackRate = rate;
      speed.textContent = rate + "\u00d7";
    });
    speed.setAttribute("aria-label", "Speed");
    if (!lines.some(function (l) { return l.vi; })) return;
    var vi = button(box, "mv-ctl mv-word", "VI", function () {
      showVi = !showVi;
      remember("vi", showVi ? "1" : "0");
      vi.setAttribute("aria-pressed", String(showVi));
      var typing = holding;
      lines.forEach(function (_, i) { drawRow(i); });
      if (typing) focus();
      centre();
    });
    vi.setAttribute("aria-label", "Vietnamese");
    vi.setAttribute("aria-pressed", String(showVi));
  }

  /* ----- how it went: shown on the back, or here when there is no back to turn to ----- */
  /* An exercise's share right: Fill in by lines, the others by words. A line not answered is missed;
     one that was said with nobody to judge it is left out. */
  function result(name) {
    var kept = state.marks[name] || {}, done = 0, right = 0, all = 0, of = 0;
    places(name).forEach(function (i) {
      var m = kept[i];
      if (m && !m.ok) return;
      of += 1;
      if (m) done += 1;
      (m ? m.ok : name === "fill" ? [false] : matched(lines[i].words, "").ok).forEach(function (ok) {
        if (ok !== null) all += 1;
        if (ok) right += 1;
      });
    });
    var finished = places(name).every(function (i) { return kept[i]; });
    return {name: name, finished: finished, done: done, of: of, right: right, all: all, share: all ? right / all : 0};
  }
  /* What the suggestion follows: the weakest exercise finished, or with none the weakest one started.
     Shadowing has its text on screen, so it counts only when there is no other. */
  function weakest(results) {
    var some = results.filter(function (r) { return r.finished; });
    if (!some.length) some = results;
    var hidden = some.filter(function (r) { return r.name !== "shadow"; });
    return Math.min.apply(null, (hidden.length ? hidden : some).map(function (r) { return r.share; }));
  }
  /* From which share right each button is suggested, where Idea by Idea's settings say. */
  var shares = {};
  function drawScore() {
    var box = $("mv-score");
    empty(box);
    var results = ["dict", "fill", "shadow"].map(result).filter(function (r) { return r.done; });
    results.forEach(function (r) {
      var title = MODES.filter(function (m) { return m[0] === r.name; })[0][1];
      var p = el(box, "p", "mv-result"), missed = r.of - r.done;
      el(p, "b", "", title + ": " + Math.round(r.share * 100) + "% right");
      el(p, "span", "", r.right + " of " + r.all + (r.name === "fill" ? " lines" : " words") + (missed ? ", " + missed + (missed > 1 ? " lines" : " line") + " not answered" : ""));
    });
    if (!results.length) {
      el(box, "p", "mv-result", "No line was checked: grade how well you followed the " + (TALK ? "part." : "scene."));
      return;
    }
    var worst = weakest(results), good = shares.good || CFG.GOOD_FROM, hard = shares.hard || CFG.HARD_FROM;
    var name = worst >= good ? "Good" : worst >= hard ? "Hard" : "Again";
    var advice = el(box, "p", "mv-advice", "Suggested button: ");
    el(advice, "b", "", name);
  }

  /* ----- wiring ----- */
  /* The keys: true when the card took it. */
  function key(ev) {
    var target = ev.target, tag = target && target.tagName || "", name = ev.key;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(tag)) {
      if (target !== field) return false;
      if (name === "Enter") press();
      else if (name === "Escape") field.blur();
      else if (name === "ArrowUp" || name === "ArrowLeft" && !field.value) step(-1);
      else if (name === "ArrowDown" || name === "ArrowRight" && !field.value) step(1);
      else return false;
      return true;
    }
    if (name === "ArrowLeft" || name === "ArrowUp") step(-1);
    else if (name === "ArrowRight" || name === "ArrowDown") step(1);
    else if (name === "r" || name === "R") { if (!ev.repeat) repeat(); }
    else if ((name === "Enter" || name === " ") && ASKING[mode] && !(tag === "BUTTON" && root.contains(target))) press();
    else return false;
    return true;
  }
  var undo = [];
  function listen(node, name, run, capture) {
    node.addEventListener(name, run, !!capture);
    undo.push(function () { if (node.removeEventListener) node.removeEventListener(name, run, !!capture); });
  }
  window.__mvStop = function () {
    leave();
    live = false;
    halt();
    if (window.cancelAnimationFrame) window.cancelAnimationFrame(frame);
    undo.forEach(function (run) { run(); });
  };
  listen(document, "keydown", function (ev) {
    if (!lines.length || ev.ctrlKey || ev.metaKey || ev.altKey || ev.isComposing || !key(ev)) return;
    ev.preventDefault();
    ev.stopPropagation();
  }, true);
  listen(document, "keyup", function (ev) { if (/^r$/i.test(ev.key || "")) looped = -1; }, true);
  listen(window, "blur", function () { looped = -1; });
  /* Anki's R: Omnia calls this; Anki alone has no sound of its own to play again. */
  window.omniaReplay = function () { if (lines.length) repeat(); };
  ["wheel", "touchmove"].forEach(function (kind) { list.addEventListener(kind, function () { touched = Date.now(); }, {passive: true}); });

  /* The Scene field: "3 / 24", and when the scene was named "3 / 24 | title | what is going on". */
  var parts = $("mv-scene").textContent.split("|").map(function (s) { return s.trim(); });
  var numbered = /^(\d+)\s*\/\s*(\d+)$/.exec(parts[0]);
  if (numbered) parts[0] = (TALK ? "Part " : "Scene ") + numbered[1] + " of " + numbered[2];
  $("mv-scene").textContent = parts[1] || parts[0];
  if (parts[1]) $("mv-film").textContent += ", " + parts[0].toLowerCase();
  $("mv-about").textContent = parts[2] || "";
  drawBar();
  drawModes();
  if (!BACK) { drawSwitches(); remember("met." + note.id, 1); }
  drawList();
  if (media) {
    root.classList.toggle("mv-sound", String(media.tagName).toUpperCase() === "AUDIO");
    root.classList.toggle("mv-talk", TALK);
    media.removeAttribute("controls");
    media.setAttribute("playsinline", "");
    media.preload = "auto";
    ["play", "pause", "seeked", "timeupdate", "loadedmetadata", "ended"].forEach(function (kind) { media.addEventListener(kind, tick); });
    media.addEventListener("error", function () { trouble(NO_CLIP); });
    if (media.error) trouble(NO_CLIP);
    media.addEventListener("click", toggle);
  }
  if (BACK) {
    drawScore();
    post("begin", {grade: "learner", exercise: state.mode, ideas: []}, function (r) {
      if (!r || !r.ok || !r.tuning || !live) return;
      shares = r.tuning;
      drawScore();
    });
    if (media && lines[at]) media.currentTime = lines[at].start;
  } else {
    save();
    begin();
    if (CFG.AUTOPLAY && lines.length) opening = setTimeout(function () { if (live) opened(); }, CFG.READ_SECONDS * 1000);
  }
  tick();
})();
</script>
```

```html back
<div id="mv-back"></div>
{{FrontSide}}
<div class="mv-after">
  {{#Notes}}<div class="mv-notes">{{Notes}}</div>{{/Notes}}
  <div class="mv-foot"><span>{{Film}} · {{Starts at}}</span><span>{{Source}}</span></div>
</div>
```

## Styling

```css
/* Movie Listening: always dark, as a film is watched. Every class starts with mv-. */
.card {
  --mv-bg: #070b10; --mv-soft: #101922; --mv-line: #22303b; --mv-edge: #5f717d; --mv-ink: #f3f6f8; --mv-ink-2: #a3b0ba;
  --mv-a: #7fe0d0; --mv-a-bg: #0d2f2e; --mv-on: #04211d; --mv-now: #ffb27a; --mv-ok: #6fdd9f; --mv-bad: #ff9a9a; --mv-warn: #f2c14e;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 18px; line-height: 1.45; color: var(--mv-ink); background: var(--mv-bg); margin: 0; padding: 0; text-align: left; color-scheme: dark;
}
html, body, body.card, .card.nightMode, .card.night_mode { background: #070b10; }
body.card, .card #qa { margin: 0; padding: 0; }
.mv { max-width: 900px; margin: 0 auto; display: flex; flex-direction: column; height: 100vh; min-height: 540px; background: var(--mv-bg); }
.mv, .mv * { box-sizing: border-box; min-width: 0; }
.mv-hide, .mv-data { display: none !important; }
.mv button, .mv input { font: inherit; color: inherit; margin: 0; }
/* Anki draws every button of a card as its own: what it adds is taken off. */
.mv button { cursor: pointer; min-height: 0; box-shadow: none; background-image: none; -webkit-tap-highlight-color: transparent; touch-action: manipulation; }
.mv button:focus-visible { outline: 3px solid #6aa8ff; outline-offset: 1px; }

/* the scene's title and the two switches */
.mv-head { flex: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 12px; padding: 8px 16px; }
.mv-title { flex: 1; display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 12px; }
.mv-title h1 { margin: 0; font-size: 20px; line-height: 1.3; font-weight: 700; }
.mv-title span { font-size: 15px; color: var(--mv-ink-2); }
.mv-about { flex-basis: 100%; margin: 2px 0 0; font-size: 16px; color: #cfd9e0; }
.mv-about b { font-weight: 650; color: var(--mv-ink); }
.mv-switches { flex: none; display: flex; gap: 8px; }
.mv .mv-switch { display: flex; align-items: center; gap: 8px; min-height: 36px; padding: 0 12px 0 9px; border: 1px solid var(--mv-edge); border-radius: 99px; background: none; font-size: 15px; font-weight: 600; }
.mv-switch::before { content: ""; flex: none; width: 28px; height: 16px; border-radius: 8px; background: radial-gradient(circle at 8px 8px, #fff 5px, transparent 5.5px) rgba(255, 255, 255, .26); }
.mv-switch[aria-pressed="true"] { border-color: var(--mv-a); }
.mv-switch[aria-pressed="true"]::before { background: radial-gradient(circle at 20px 8px, var(--mv-on) 5px, transparent 5.5px) var(--mv-a); }
.mv-left { font-size: 14px; font-variant-numeric: tabular-nums; }
.mv-left:empty { display: none; }

/* the film */
.mv-media { flex: none; display: flex; justify-content: center; background: #000; }
.mv-media video { display: block; width: 100%; max-height: 35vh; object-fit: contain; background: #000; cursor: pointer; }
.mv-sound .mv-media { display: none; }
.mv-talk .mv-media { display: block; padding: 4px 16px 0; background: none; }
.mv-wave { position: relative; height: 72px; cursor: pointer; }
.mv-wave svg { position: absolute; left: 0; top: 0; width: 100%; height: 100%; }
.mv-wave path { fill: none; stroke: var(--mv-line); stroke-width: 4; stroke-linecap: round; }
.mv-heard { position: absolute; left: 0; top: 0; width: 100%; height: 100%; clip-path: inset(0 100% 0 0); }
.mv-heard { z-index: 1; }
.mv-heard path { stroke: var(--mv-a); }
.mv-problem { flex: none; padding: 14px 16px; font-size: 15px; color: var(--mv-warn); }

/* the five modes */
.mv-modes { position: relative; flex: none; display: flex; gap: 10px; overflow-x: auto; padding: 12px 16px; border-bottom: 1px solid var(--mv-line); scrollbar-width: none; }
.mv-modes:empty { display: none; }
.mv-modes::-webkit-scrollbar { display: none; }
.mv .mv-mode { flex: none; min-height: 42px; padding: 0 17px; border: 1px solid var(--mv-line); border-radius: 99px; background: var(--mv-soft); color: #cfd9e0; font-size: 16px; font-weight: 500; transition: background .15s, color .15s; }
.mv .mv-mode[aria-pressed="true"] { border-color: #3c8a80; background: var(--mv-a-bg); color: var(--mv-a); font-weight: 650; }

/* how it went */
.mv-score { flex: none; }
.mv-score:empty { display: none; }
.mv-score { padding: 12px 16px; border-bottom: 1px solid var(--mv-line); }
.mv-score p { margin: 2px 0; }
.mv-result { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 12px; font-size: 16px; color: var(--mv-ink-2); }
.mv-result b { font-size: 19px; color: var(--mv-ink); }
.mv-advice { font-size: 16px; }
.mv-advice b { color: var(--mv-a); }

/* the lines */
.mv-list { flex: 1 1 0; min-height: 150px; overflow-y: auto; padding: 6px 0 14vh; position: relative; scrollbar-width: thin; scrollbar-color: var(--mv-line) transparent; }
.mv-line { display: grid; grid-template-columns: 74px minmax(0, 1fr) auto; gap: 2px 10px; padding: 9px 16px; border-block: 1px solid transparent; cursor: pointer; transition: background .18s, border-color .18s; }
.mv-line:hover { background: #0c141b; }
.mv-line.mv-on { background: #0d1c22; border-color: #2a4a50; }
.mv .mv-time { align-self: start; padding: 3px 0 0; border: 0; background: none; color: var(--mv-ink-2); font-size: 15px; text-align: left; font-variant-numeric: tabular-nums; white-space: nowrap; }
.mv-on .mv-time { color: var(--mv-a); font-weight: 700; }
.mv-ok .mv-sign { color: var(--mv-ok); font-weight: 700; }
.mv-no .mv-sign { color: var(--mv-bad); font-weight: 700; }
.mv-en { font-size: 20px; font-weight: 500; line-height: 1.5; color: #dde5ea; overflow-wrap: anywhere; }
.mv-on .mv-en { font-weight: 700; color: #fff; }
.mv-vi { font-size: 16px; color: var(--mv-ink-2); margin-top: 2px; }
.mv-w { text-decoration: underline 3px transparent; text-underline-offset: 6px; }
.mv-w.mv-now { color: var(--mv-now); text-decoration-color: var(--mv-now); }
.mv-guess .mv-w.mv-now { text-decoration-style: dotted; }
.mv-masked .mv-w { color: var(--mv-ink-2); letter-spacing: .1em; }
.mv-w.mv-right { color: var(--mv-ok); }
.mv-w.mv-wrong { color: var(--mv-bad); text-decoration: underline 2px var(--mv-bad); }
.mv-gap { border-bottom: 2px solid var(--mv-edge); }
.mv-verdict { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 12px; }
.mv-given { font-size: 16px; color: #cfd9e0; overflow-wrap: anywhere; }
.mv-check, .mv-badline { font-size: 15px; color: var(--mv-warn); margin-top: 4px; }
.mv-badline { padding: 10px 16px; margin: 0; }

/* the answer, in the line itself */
.mv-ask { display: flex; }
.mv .mv-field { min-height: 42px; padding: 0 6px; border: 0; border-bottom: 2px solid var(--mv-now); border-radius: 6px 6px 0 0; background: rgba(255, 255, 255, .05); color: #fff; font-size: 19px; font-weight: 500; }
.mv-ask .mv-field { flex: 1; }
.mv-slot .mv-field { max-width: 100%; text-align: center; }
.mv .mv-field:focus { outline: 0; background: rgba(255, 178, 122, .13); }
.mv-field::placeholder { color: var(--mv-ink-2); opacity: 1; font-size: 17px; }
.mv .mv-go { flex: none; min-height: 42px; padding: 0 18px; border: 0; border-radius: 10px; background: var(--mv-a); color: var(--mv-on); font-size: 16px; font-weight: 700; }
.mv-do { align-self: center; }
.mv-say { flex: none; font-size: 16px; font-weight: 650; }
.mv-say:empty { display: none; }
.mv-ok .mv-say { color: var(--mv-ok); }
.mv-no .mv-say { color: var(--mv-bad); }
.mv-line .mv-yours, .mv-line .mv-mic { color: var(--mv-now); }
.mv-mic::before { content: ""; display: inline-block; width: 11px; height: 11px; margin: 0 14px 0 6px; border-radius: 50%; background: var(--mv-now); box-shadow: 0 0 0 5px rgba(255, 178, 122, .28); }
.mv-turn { height: 4px; margin-top: 8px; border-radius: 2px; background: var(--mv-line); overflow: hidden; }
.mv-turn-on { width: 0; height: 100%; background: var(--mv-now); }

/* the buttons under the lines */
.mv-bar { flex: none; display: flex; align-items: center; gap: 8px; padding: 8px 16px; border-top: 1px solid var(--mv-line); background: var(--mv-soft); }
.mv .mv-ctl { display: grid; place-items: center; width: 48px; height: 48px; padding: 0; border: 0; border-radius: 12px; background: none; }
.mv .mv-ctl:hover { background: var(--mv-line); }
.mv .mv-main { border-radius: 50%; background: var(--mv-a); color: var(--mv-on); }
.mv .mv-main:hover { background: var(--mv-a); filter: brightness(1.08); }
.mv .mv-tap { box-shadow: 0 0 0 4px var(--mv-now); }
.mv-count { flex: 1; text-align: right; font-size: 15px; color: var(--mv-ink-2); white-space: nowrap; font-variant-numeric: tabular-nums; }
.mv .mv-word { font-size: 15px; font-weight: 650; color: var(--mv-ink-2); }
.mv .mv-word[aria-pressed="true"] { color: var(--mv-a); }

/* the back */
.mv-after { max-width: 900px; margin: 0 auto; padding: 12px 16px; box-sizing: border-box; font-size: 16px; }
.mv-notes { background: var(--mv-soft); border: 1px solid var(--mv-line); border-radius: 12px; padding: 8px 12px; margin: 0 0 8px; }
.mv-foot { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px; font-size: 14px; color: var(--mv-ink-2); }

@media (max-width: 560px) {
  .mv-head { padding: 6px 12px; }
  .mv-title h1 { font-size: 18px; }
  .mv .mv-switch { min-height: 34px; padding: 0 9px 0 7px; font-size: 14px; }
  .mv-line { grid-template-columns: 66px minmax(0, 1fr); padding: 9px 12px; }
  .mv-do { grid-column: 2; margin-top: 6px; }
  .mv-modes { padding: 10px 12px; }
  .mv-en { font-size: 19px; }
}
@media (prefers-reduced-motion: reduce) { .mv * { transition: none !important; } }
```
