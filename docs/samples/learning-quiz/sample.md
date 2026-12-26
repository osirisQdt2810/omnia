# Learning Quiz

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "learning-quiz",
  "title": "Learning Quiz",
  "intro": {
    "en": "A technical lesson in up to six questions. Answer them in order; each says why you were right or wrong.",
    "vi": "Một bài kỹ thuật trong tối đa sáu câu hỏi. Trả lời lần lượt; câu nào cũng nói vì sao đúng hay sai."
  },
  "summary": "A quiz note type for learning a technical subject lesson by lesson. A note is a round of up to six questions of one lesson, asked in order: a teacher opens it, every answer says why, and what you learned stays on the card. A question is a pick among options, one typed value, lines put in order, or an open question answered in your own words, with code, worked steps, pictures and maths where they help. One wrong answer brings the whole round back. No notes are included: add your own.",
  "summaries": {
    "vi": "Note type dạng quiz để học một môn kỹ thuật theo từng bài. Một note là một vòng tối đa sáu câu hỏi của một bài, hỏi lần lượt: giáo viên mở bài, câu trả lời nào cũng có lý do, và điều bạn vừa học được giữ lại trên thẻ. Mỗi câu là chọn một phương án, gõ một giá trị, sắp xếp các dòng, hoặc câu hỏi mở trả lời bằng lời của bạn; có mã, các bước giải, hình và công thức khi cần. Sai một câu thì cả vòng quay lại. Mẫu không kèm note nào: hãy thêm note của bạn."
  },
  "version": "2.1.0",
  "quick_asks": [
    {
      "id": "study_this",
      "name": {
        "en": "How should I study this?",
        "vi": "Tôi nên học thẻ này thế nào?"
      },
      "text": "I am a learner on this lesson, “{{Title}}” ({{Track}}). Be my teacher. Tell me how to study the question I am on now, from what I have answered so far: what to think about before I answer and what to say to myself after, one or two bullets each. Then one thing to practise today by myself, in five minutes. Name the idea I should work on, with one example sentence. Do not give away an answer I have not given yet. Keep it short.",
      "cards": [
        "Lesson"
      ],
      "remember": false
    },
    {
      "id": "why_wrong",
      "name": {
        "en": "Why was my answer wrong?",
        "vi": "Vì sao tôi trả lời sai?"
      },
      "text": "Look at the last question I answered in this lesson, “{{Title}}”, and at what I answered. In three short bullets: the belief that makes someone answer as I did, why it does not hold here, and in what situation it would be right, if there is one. End with the one difference to remember. If I was right, say why the nearest wrong answer is wrong.",
      "cards": [
        "Lesson"
      ],
      "remember": false
    },
    {
      "id": "explain_simply",
      "name": {
        "en": "Explain it simply",
        "vi": "Giải thích dễ hiểu"
      },
      "text": "Explain the idea behind the question I am on, in the lesson “{{Title}}” ({{Track}}), as if it were new to me. Start with the idea in one plain sentence, then one everyday comparison, then how it works in at most four short steps, and end with where the comparison stops being true. Explain every technical word you use. If I have not answered the question yet, explain without giving its answer away. Keep it short.",
      "cards": [
        "Lesson"
      ]
    },
    {
      "id": "quiz_me",
      "name": {
        "en": "Quiz me further",
        "vi": "Đố tôi thêm"
      },
      "text": "Quiz me on the ideas of this lesson, “{{Title}}” ({{Track}}), not on its wording. Ask one short question that applies an idea I have already answered to a new situation. Ask only that one question and do not give its solution. When I reply, tell me whether I am right and why, in 2 sentences, then ask the next one, a little harder.",
      "cards": [
        "Lesson"
      ],
      "remember": false
    }
  ],
  "changes": [
    {
      "version": "2.1.0",
      "en": [
        "Idea by Idea's settings: choose what grades the card (the lowest part, the average, the share right) and whether what is said first plays every time, the first time only, or when you press play. Nothing changes until you change it.",
        "Teacher's Note can write in Vietnamese and name up to three things to fix, also for one card only."
      ],
      "vi": [
        "Cài đặt của Idea by Idea: chọn thẻ được chấm theo gì (phần thấp nhất, trung bình, tỉ lệ đúng) và lời mở đầu phát mọi lần, chỉ lần đầu, hay khi bạn nhấn phát. Chưa đổi thì mọi thứ vẫn như cũ.",
        "Teacher's Note viết được nhận xét bằng tiếng Việt và nêu tối đa ba điều cần sửa, cũng đặt được cho riêng một thẻ."
      ]
    },
    {
      "version": "2.0.2",
      "en": [
        "Code with long lines no longer squeezes What you know so far: it scrolls in its own column, and Larger opens all of it."
      ],
      "vi": [
        "Code có dòng dài không còn ép hẹp What you know so far: nó cuộn trong cột của mình, và Larger mở ra toàn bộ."
      ]
    },
    {
      "version": "2.0.1",
      "en": [
        "When a question or an option speaks of a line of code, each line has its number at the left, also when the code is opened large.",
        "An answer you have typed is never lost: \"I said it aloud\" now hands in the words in the box.",
        "The top of the card names the lesson as part of the sentence: “Five questions about the hash table.”"
      ],
      "vi": [
        "Khi câu hỏi hay một phương án nhắc tới một dòng code, mỗi dòng có số của nó ở bên trái, kể cả khi mở code ra cỡ lớn.",
        "Câu trả lời bạn đã gõ không bao giờ mất: nút \"I said it aloud\" giờ nộp luôn những chữ đang có trong ô.",
        "Dòng đầu thẻ nêu tên bài học gọn trong câu: “Five questions about the hash table.”"
      ]
    },
    {
      "version": "2.0.0",
      "en": [
        "A note is now a round of a lesson: up to six questions, asked in order. The teacher opens it, the title and the situation stay at the top, and what each question taught stays beside the next one.",
        "Pick, type, put in order, or answer in your own words. Every option says why it is right or wrong. One wrong answer brings the whole round back.",
        "Voice and Auto on the card switch Voice Answer and Auto Flip on for it. With a text model set up in Omnia, Teacher's Note ticks which key facts your own words state; you can change every tick, or tick them yourself. The (i) beside the title says how to study the card.",
        "Your old Quiz and Self cards stay as they are; new notes do not make them. The next sync is a full one."
      ],
      "vi": [
        "Một note giờ là một vòng của bài học: tối đa sáu câu hỏi, hỏi lần lượt. Giáo viên mở bài, tên bài và tình huống luôn ở đầu thẻ, và điều mỗi câu vừa dạy nằm ngay cạnh câu tiếp theo.",
        "Chọn, gõ, sắp xếp, hoặc trả lời bằng lời của bạn. Phương án nào cũng nói vì sao đúng hay sai. Sai một câu thì cả vòng quay lại.",
        "Voice và Auto trên thẻ bật Voice Answer và Auto Flip cho thẻ đó. Khi Omnia đã có model văn bản, Teacher's Note đánh dấu những ý chính mà lời của bạn đã nêu; bạn đổi được từng dấu, hoặc tự đánh dấu. Nút (i) cạnh tên bài cho biết cách học thẻ này.",
        "Các thẻ Quiz và Self cũ của bạn giữ nguyên; note mới không tạo chúng nữa. Lần đồng bộ tới là đồng bộ toàn phần."
      ]
    },
    {
      "version": "1.5.0",
      "en": [
        "Four quick asks for the Assistant's panel: press 💬 while reviewing for a simple explanation, why the other options are wrong, when it matters in practice, or more questions on the same idea.",
        "They are yours to edit or delete in the Assistant, under Quick asks; an update never brings one back."
      ],
      "vi": [
        "Bốn câu hỏi nhanh cho bảng của Trợ lý: nhấn 💬 khi đang ôn để nghe giải thích dễ hiểu, xem vì sao các đáp án khác sai, kiến thức này dùng thật khi nào, hoặc để Trợ lý đố thêm về cùng ý đó.",
        "Bạn sửa hay xóa chúng tùy ý trong Trợ lý, mục Câu hỏi nhanh; bản cập nhật không thêm lại câu đã xóa."
      ]
    },
    {
      "version": "1.4.0",
      "en": [
        "A note tagged bar::hire or bar::strong-hire shows a Hire bar or Strong-hire bar chip in the top right corner of its card, front and back; it works without Omnia too."
      ],
      "vi": [
        "Note có tag bar::hire hoặc bar::strong-hire hiện một chip Hire bar hoặc Strong-hire bar ở góc trên bên phải của thẻ, cả mặt trước lẫn mặt sau; nó chạy được cả khi không có Omnia."
      ]
    },
    {
      "version": "1.3.1",
      "en": [
        "How long the Quiz card waits before it turns over after an answer now sits in one Settings block at the top of the card's script."
      ],
      "vi": [
        "Thời gian thẻ Quiz chờ trước khi lật sau một câu trả lời giờ nằm trong một khối Settings ở đầu script của thẻ."
      ]
    },
    {
      "version": "1.3.0",
      "en": [
        "A quiz result is now graded by Answer Grading's Choice section (turn Answer Grading on); Memory Stages is no longer needed for it.",
        "Every question has 10 seconds before an answer counts as slow, and a result under half right is Again."
      ],
      "vi": [
        "Kết quả quiz giờ do phần Chọn của Answer Grading chấm (hãy bật Answer Grading); không cần Memory Stages cho việc này nữa.",
        "Mỗi câu có 10 giây trước khi câu trả lời bị tính là chậm, và kết quả đúng dưới một nửa là Again."
      ]
    },
    {
      "version": "1.2.2",
      "en": [
        "Works the same; reads the card through Omnia's new card info."
      ],
      "vi": [
        "Hoạt động như cũ; đọc thông tin thẻ qua phần thông tin thẻ mới của Omnia."
      ]
    },
    {
      "version": "1.2.1",
      "en": [
        "A typed value written as Python prints a fraction, like Fraction(1, 4), counts as 0.25."
      ],
      "vi": [
        "Giá trị gõ theo cách Python in một phân số, như Fraction(1, 4), được tính là 0.25."
      ]
    },
    {
      "version": "1.2.0",
      "en": [
        "Answer a quiz card aloud: say the option, the value or the order; “zero” or “I don't know” counts as 0."
      ],
      "vi": [
        "Trả lời thẻ quiz bằng giọng nói: nói phương án, giá trị hoặc thứ tự; “zero” hay “I don't know” được tính là 0."
      ]
    },
    {
      "version": "1.1.1",
      "en": [
        "The “What to do” box now says correctly whether the card grades itself or you use the buttons.",
        "Clicking the folded box no longer takes the keyboard away from a typed answer."
      ],
      "vi": [
        "Ô What to do giờ nói đúng thẻ tự chấm điểm hay bạn dùng các nút.",
        "Bấm vào ô đã thu gọn không còn lấy mất bàn phím khỏi ô gõ câu trả lời."
      ]
    },
    {
      "version": "1.1.0",
      "en": [
        "Every card front has a short “What to do” box with the steps for its format; it folds away once the card is familiar.",
        "The guide explains how to study and grade these cards."
      ],
      "vi": [
        "Mặt trước mỗi thẻ có ô What to do ngắn với các bước của dạng câu hỏi đó; ô tự thu gọn khi bạn đã quen thẻ.",
        "Hướng dẫn giải thích cách học và chấm điểm các thẻ này."
      ]
    },
    {
      "version": "1.0.0",
      "en": [
        "First version: 13 quiz formats that grade themselves."
      ],
      "vi": [
        "Phiên bản đầu tiên: 13 dạng quiz tự chấm điểm."
      ]
    }
  ],
  "hidden": false,
  "smart_notes": "smart_notes.json",
  "guide": "guide.md",
  "guides": {
    "en": "guide.md",
    "vi": "guide.vi.md"
  },
  "recommended": [
    {
      "card": "Lesson",
      "feature": "Idea by Idea",
      "setting": "On (set up by Install)",
      "why": "Voice Answer and Auto Flip then work on each question of the round, and the card gets its lowest question's grade: one wrong answer brings the round back."
    },
    {
      "card": "Lesson",
      "feature": "Teacher's Note",
      "setting": "On (set up by Install), with Omnia's default text model; another model for this card under Cards with their own model",
      "why": "An open question has no key: a model ticks which key facts your answer states and says what is missing. With no model you tick them yourself."
    },
    {
      "card": "Lesson",
      "feature": "Answer Grading",
      "setting": "Good from 80%, Hard from 50% of the ticks; no question is too slow (set up by Install)",
      "why": "A right pick, value or order is Good and a wrong one Again; an open answer is graded by its ticks. Thinking takes the time it takes."
    },
    {
      "card": "Lesson",
      "feature": "Voice Answer",
      "setting": "Set up but off until you press Voice on the card: hands-free, 30 s to begin, an answer ends after a pause of 2.5 s",
      "why": "Say the option, the value or the order; a quiz is read, so typing and tapping are the usual way."
    },
    {
      "card": "Lesson",
      "feature": "Auto Flip",
      "setting": "Set up but off until you press Auto on the card: 90 s for a question, 20 s for its answer",
      "why": "It goes on to the next question by itself, for a round you know already."
    },
    {
      "card": "Lesson",
      "feature": "Smart Notes",
      "setting": "Generate for this note type: Opening audio",
      "why": "The teacher then says the opening aloud, with a free Edge voice."
    },
    {
      "card": "Lesson",
      "feature": "Overdue Guard",
      "setting": "On",
      "why": "After a long break it lowers a grade, unless you tick Choice under its Trusted answers."
    },
    {
      "card": "Lesson",
      "feature": "Deck options",
      "setting": "FSRS on, desired retention 0.90; new cards gathered by Deck, sorted Order gathered; a deck for each subject under 1 Learn",
      "why": "The order you add the rounds in is the order you learn them."
    }
  ],
  "settings": {
    "answer_grading": {
      "cards": {
        "Lesson": {
          "choice_good_from": 0.8,
          "choice_hard_from": 0.5,
          "choice_slow_seconds": 0
        }
      }
    },
    "voice_answer": {
      "cards": {
        "Lesson": {
          "mode": "auto",
          "end_silence_seconds": 2.5,
          "start_timeout_seconds": 30,
          "max_duration_seconds": 90,
          "say_verdict": false,
          "say_again_when_wrong": false,
          "move_on_when_right": false,
          "done_enabled": true,
          "grade_from_coverage": false,
          "hint_strength": "light"
        }
      },
      "off": [
        "Lesson"
      ]
    },
    "auto_flip": {
      "cards": {
        "Lesson": {
          "mode": "auto",
          "delay_question_seconds": 90,
          "delay_answer_seconds": 20
        }
      },
      "off": [
        "Lesson"
      ]
    }
  },
  "features": {
    "lesson_walk": {
      "default_on": true,
      "note_type": {
        "enabled": true
      },
      "unused": [
        "voice_answer.match_coverage",
        "voice_answer.say_again_tries",
        "audio_speed.rate"
      ]
    },
    "teacher_note": {
      "default_on": true,
      "note_type": {
        "enabled": true
      }
    }
  }
}
```

## Note type

```json note-type
{
  "name": "Learning Quiz",
  "fields": [
    "ID",
    "Track",
    "Module",
    "Round",
    "Title",
    "Context",
    "Opening",
    "Opening audio",
    "Ideas",
    "Figures",
    "Source",
    "Verified"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Lesson

````html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    LOOK: "dark",               // "auto": light while Anki is light
    OPENING_PAUSE_SECONDS: 3,   // the silence between the opening and the first question
    READ_SECONDS: 8,            // with no audio yet: at least this long to read the opening
    GOOD_SECONDS: [10, 40],     // how long a good answer in your own words is
    AUTO_QUESTION_SECONDS: 90,  // Auto without Omnia: an answer ends after this long,
    AUTO_ANSWER_SECONDS: 20,    // and the next question comes this long after it
    AV_LEAD_IN_MS: 300,         // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,           // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300       // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#Ideas}}
<div class="lc lc-desk lc-quiz" id="lc" lang="en" data-omnia-walk="quiz">
  <header class="lc-hero">
    <div class="lc-title"><span class="lc-kind" id="lc-kind">Learning Quiz{{#Track}} · {{Track}}{{/Track}}</span><h1>{{Title}}</h1><p class="lc-situation">{{Context}}</p><p class="lc-task" id="lc-task"></p></div>
  </header>
  <div class="lc-problems"></div>
  <details class="lc-foot"><summary>About this lesson</summary><p>Learning Quiz{{#Source}} · Source: {{Source}}{{/Source}}{{^Verified}} · Not checked yet{{/Verified}}</p></details>
</div>
<div id="lc-how" hidden>
  <h2>What it trains</h2>
  <ul><li>Recalling an idea and using it, one step at a time, with what you learned just before in view.</li></ul>
  <h2>How to do it</h2>
  <ul><li><b>Before:</b> read the title and the situation. Say what you already know about them.</li><li><b>While:</b> cover the options with your hand, or look away, and answer in your head first. Trace code line by line. Press “I don’t know” rather than guess. Press “Larger” when a picture or the code is small.</li><li><b>After:</b> read why, also for the options you did not pick. Say the line the card keeps of it in your own words.</li></ul>
  <h2>If you miss it</h2>
  <ul><li>Name the belief that led you there, then the one difference that decides.</li><li>The whole round comes back soon, so you meet the idea among the others again.</li></ul>
  <h2>Away from the card</h2>
  <ul><li>Explain the lesson aloud to somebody who does not know it, in one minute.</li><li>Run the code, change one line, and predict what happens before you run it again.</li></ul>
  <h2>Ready for the next step</h2>
  <ul><li>You answer every question before you read its options: take the next round.</li></ul>
</div>
<div class="lc-data" hidden><div id="lq-d-id">{{ID}}</div><div id="lq-d-track">{{Track}}</div><div id="lq-d-module">{{Module}}</div><div id="lq-d-round">{{Round}}</div><div id="lq-d-title">{{Title}}</div><div id="lq-d-context">{{Context}}</div><div id="lq-d-opening">{{Opening}}</div><div id="lq-d-ideas">{{Ideas}}</div><div id="lq-d-figures">{{Figures}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="opening">{{Opening audio}}</span></div>
<script>
/* ielts-audio:begin */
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
/* ielts-audio:end */
/* lesson-text:begin */
/* The words of a lesson: reading them from a note's fields, and comparing what was answered.
   Written in docs/samples/shared/lesson/text.js and copied into the templates by
   scripts/dev/sample_blocks.py: edit it there, never here. LessonCard has all of it.
   parse(node, keys) reads a field of idea blocks; pieces(text, needles) finds the words to hide;
   compare(key, said) says which words of an answer were said again; tone(mark), what one came to.
   Never write a field reference inside a script: Anki fills it in, even inside a comment. */
window.LessonText = (function () {
  var C = {}, LETTER = /[0-9A-Za-z\u00c0-\u024f]/;

  /* What mark m comes to: "g" right, "h" nearly, "a" missed, "o" not graded; "" not answered. */
  C.tone = function (m) {
    if (!m) return "";
    if (m.grade) return m.grade === "Again" ? "a" : m.grade === "Hard" ? "h" : "g";
    if (!m.free) return m.right ? "g" : "a";
    var ticks = m.ticks || [], share = ticks.filter(Boolean).length / ticks.length;
    return !ticks.length ? "o" : share >= 0.8 ? "g" : share >= 0.5 ? "h" : "a";
  };
  C.clean = function (text) { return String(text || "").replace(/\s+/g, " ").trim(); };
  /* A text of its own lines: the spaces of each tidied, one empty line at most between two. */
  C.tidy = function (text) {
    return String(text || "").split(/\r?\n/).map(C.clean).join("\n").replace(/\n{3,}/g, "\n\n").trim();
  };
  /* Text as answers are compared: case, quotes and spacing aside; loose: punctuation too. */
  C.fold = function (text, loose) {
    var s = C.clean(text).replace(/[\u2018\u2019\u02bc]/g, "'").replace(/[\u201c\u201d]/g, '"')
      .toLowerCase();
    return loose ? C.clean(s.replace(/'/g, "").replace(/[^0-9a-z\u00c0-\u024f ]+/g, " ")) : s;
  };
  /* A || list's parts. */
  C.parts = function (text) {
    return String(text || "").split("||").map(function (s) { return s.trim(); }).filter(Boolean);
  };
  /* A field's lines as text: one per <br>, <div>, <p> or <li>. */
  C.rows = function (node) {
    if (!node) return [];
    var box = document.createElement("div");
    box.innerHTML = String(node.innerHTML || "")
      .replace(/<\/(div|p|li)>|<br[^>]*>|<(div|p|li)[^>]*>/gi, "\n");
    return String(box.textContent).replace(/\u00a0/g, " ").split("\n")
      .map(C.clean).filter(Boolean);
  };
  /* The idea blocks of a field: {before: [line], values, ideas: [{label, rest, lines, values}]}.
     "## label | rest" opens an idea; "key: value" (key in keys, lower case) goes to values[key],
     a list; every other line is {sign, text}, sign "~" (between ideas), "*" (the sentence that
     counts) or "". What stands above the first idea is the lesson's own. */
  C.parse = function (node, keys) {
    var found = {before: [], values: {}, ideas: []}, now = null;
    C.rows(node).forEach(function (row) {
      var head = /^##\s*([^|]*)(?:\|\s*(.*))?$/.exec(row), pair = /^([a-z]+):\s*(.*)$/.exec(row);
      if (head) {
        now = {label: head[1].trim(), rest: (head[2] || "").trim(), lines: [], values: {}};
        found.ideas.push(now);
      } else if (pair && keys.indexOf(pair[1]) >= 0) {
        var values = (now || found).values;
        (values[pair[1]] = values[pair[1]] || []).push(pair[2]);
      } else {
        var sign = /^[~*]/.test(row) ? row.charAt(0) : "";
        (now ? now.lines : found.before).push({sign: sign, text: row.slice(sign.length).trim()});
      }
    });
    return found;
  };
  /* text cut into [{text, key}]: key where it says an answer. [[...]] marks such words; so does
     every needle found as whole words, a longer form of it (Saturdays), and a needle's word
     spelt out (M, A, R, L, O, W, E). */
  C.pieces = function (text, needles) {
    var plain = "", spans = [], words = {};
    String(text).split(/\[\[(.*?)\]\]/).forEach(function (part, i) {
      if (i % 2) spans.push([plain.length, plain.length + part.length]);
      plain += part;
    });
    var low = plain.replace(/[\u2018\u2019\u02bc]/g, "'").toLowerCase();
    needles.map(function (n) { return C.fold(n); }).filter(Boolean).forEach(function (needle) {
      needle.split(" ").concat(needle.replace(/ /g, "")).forEach(function (w) { words[w] = 1; });
      for (var at = low.indexOf(needle); at >= 0; at = low.indexOf(needle, at + 1)) {
        var end = at + needle.length;
        if (at && LETTER.test(low.charAt(at - 1)) && LETTER.test(needle.charAt(0))) continue;
        if (needle.length > 3) while (LETTER.test(low.charAt(end))) end++;
        else if (LETTER.test(low.charAt(end))) continue;
        spans.push([at, end]);
      }
    });
    var letters = /(^|[^0-9a-z'])([a-z](?:[\s,.\-\u2013]+[a-z](?![0-9a-z'])){2,})/g;
    low.replace(letters, function (all, lead, run, start) {
      var at = [];
      run.replace(/[a-z]/g, function (letter, place) { at.push(start + lead.length + place); });
      var spelt = run.replace(/[^a-z]/g, "");
      Object.keys(words).forEach(function (word) {
        var from = word.length > 2 ? spelt.indexOf(word) : -1;
        if (from >= 0) spans.push([at[from], at[from + word.length - 1] + 1]);
      });
      return all;
    });
    spans.sort(function (a, b) { return a[0] - b[0]; });
    var out = [], from = 0;
    spans.forEach(function (span) {
      if (span[1] <= from) return;
      var start = Math.max(span[0], from);
      if (start > from) out.push({text: plain.slice(from, start), key: false});
      out.push({text: plain.slice(start, span[1]), key: true});
      from = span[1];
    });
    if (from < plain.length) out.push({text: plain.slice(from), key: false});
    return out;
  };
  C.plain = function (text) { return String(text).replace(/\[\[|\]\]/g, ""); };
  /* said against key, word by word (case, punctuation and hyphens aside): {words: [{text, got}]
     of the key, a hyphen kept on the word before it, got, of}; of counts the words of the longer
     one, so extra words cost too. */
  C.compare = function (key, said) {
    function split(text) {
      return C.clean(text).replace(/-/g, "- ").split(" ").filter(function (w) {
        return C.fold(w, true);
      });
    }
    function folded(list) { return list.map(function (w) { return C.fold(w, true); }); }
    var words = split(key), a = folded(words), b = folded(split(said)), t = [], i, j;
    for (i = a.length; i >= 0; i--) {
      t[i] = [];
      for (j = b.length; j >= 0; j--) {
        t[i][j] = i === a.length || j === b.length ? 0 :
          a[i] === b[j] ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
      }
    }
    var out = words.map(function (w) { return {text: w, got: false}; });
    for (i = 0, j = 0; i < a.length && j < b.length;) {
      if (a[i] === b[j]) {
        out[i].got = true;
        i++;
        j++;
      } else if (t[i + 1][j] >= t[i][j + 1]) i++;
      else j++;
    }
    return {words: out, got: t[0][0], of: Math.max(a.length, b.length)};
  };
  /* A list in an order of its own for seed, the same each time it is asked for. */
  C.shuffled = function (list, seed) {
    var out = list.slice(), s = seed % 2147483646 + 1;
    for (var i = out.length - 1; i > 0; i--) {
      s = s * 16807 % 2147483647;
      var j = s % (i + 1), kept = out[i];
      out[i] = out[j];
      out[j] = kept;
    }
    return out;
  };
  return C;
})();
/* lesson-text:end */
/* lesson-attempt:begin */
/* What a lesson card keeps of each attempt, so that nothing the learner wrote is lost: its marks,
   what stands in each box, and where they are. Written in
   docs/samples/shared/lesson/attempt/attempt.js: edit it there; it comes before LessonCard.
   Anki may draw a card again at any moment (a note is added or edited), and leaving for the deck
   list closes it. Kept in the page and in its session storage, for the last few cards; an attempt
   is over once its back was drawn, or the card shows again (another showing).
   open(o) gives the attempt to go on with. o: key (whose it is), showing (the card and its review
   count, "" where nobody says them), ideas [{label}], print (what they ask), back.
     kept.again: "" a new one, "same" gone on with, "edited" the note asks other things now: only
     what was written is carried over, to the ideas of the same name.
   save(kept) keeps it as it is now.
   auto(on) is the page's own Auto, kept on this device; off until it is switched on. */
window.LessonAttempt = (function () {
  var STORE = "omnia-lesson", MOST = 6, A = {};

  /* The attempts kept, the last one last. */
  function all() {
    var list = window.__lessonAttempts;
    if (!list) {
      try { list = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { list = null; }
    }
    return window.__lessonAttempts = Array.isArray(list) ? list : [];
  }
  A.save = function (kept) {
    var list = all().filter(function (one) { return one.key !== kept.key; }).concat(kept).slice(-MOST);
    window.__lessonAttempts = list;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(list)); } catch (e) { /* none */ }
  };
  A.auto = function (on) {
    try {
      if (on !== undefined) window.localStorage.setItem(STORE + "-auto", on ? "1" : "");
      return window.localStorage.getItem(STORE + "-auto") === "1";
    } catch (e) { return !!on; }
  };
  /* What the learner wrote for each idea of kept: handed in, or still in its box. */
  function written(kept, ideas) {
    var found = {};
    ideas.forEach(function (idea, i) {
      var was = (kept.labels || []).indexOf(idea.label), m = (kept.marks || [])[was] || {};
      var text = was < 0 ? "" : (kept.typed || {})[was] || (typeof m.option === "number" ? "" : m.text);
      if (text) found[i] = text;
    });
    return found;
  }
  /* A short sign of a text: the same text, the same sign. */
  A.sign = function (text) {
    for (var i = 0, n = 5381; i < text.length; i++) n = (n * 33 ^ text.charCodeAt(i)) >>> 0;
    return n;
  };
  A.open = function (o) {
    var kept = all().filter(function (one) { return one.key === o.key; })[0], fits = kept && (kept.marks || []).length === o.ideas.length;
    if (o.back && fits) {
      kept.over = true;
      A.save(kept);
      return kept;
    }
    var other = !kept || o.back || kept.over || kept.showing && o.showing && kept.showing !== o.showing;
    if (!other && fits && kept.print === o.print) {
      kept.again = "same";
      return kept;
    }
    var typed = other ? {} : written(kept, o.ideas);
    return {key: o.key, showing: o.showing, print: o.print, labels: o.ideas.map(function (idea) { return idea.label; }),
      seed: Date.now() % 1000003, line: "", heard: {}, kept: other ? {} : kept.kept || {}, typed: typed, at: 0, asked: -1, begun: Object.keys(typed).length > 0,
      marks: o.ideas.map(function () { return null; }), again: other || !Object.keys(typed).length ? "" : "edited"};
  };
  return A;
})();
/* lesson-attempt:end */
/* lesson-keys:begin */
/* The keyboard of a lesson card. Written in docs/samples/shared/lesson/keys/keys.js: edit it there;
   it comes before LessonCard, whose lesson it answers for.
   A question that is asked takes every key: a number picks, Enter and Space are its main button, R
   plays it again, and with a box on screen any other sign is typed there, wherever the keyboard
   was. Anki has keys of its own for most of them and takes them before the page: told(on) has
   them held while a question is asked, a box has the keyboard or holds words, or something is open
   over the card, on either side; and only while the page has the keyboard: after a press in Anki's
   own bars, Space and Enter are Anki's again.
   of(o) -> the keys of one lesson. o: root; lesson; back; written, paragraphs, keyed:
     LessonCard's; field(): its answer box; asking(): a question is on screen, not answered; plays(): R has something to
     play there; press(), hide(), pick(k), draw(key), move(step): what keys do; told(on).
   keys: hold() (what is asked changed), own(box) (the text box on screen), clear() (none is),
     wrote() (it holds words), refocus() (what was over the card is closed). */
window.LessonKeys = (function () {
  /* One key listener for the page's life; it answers for the lesson on screen. */
  function listen(keys, o) {
    window.__lessonKeys = {root: o.root, run: keys.run, hold: keys.hold, over: function () { return !!o.lesson.over; }};
    if (window.__lessonKeysBound) return;
    window.__lessonKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var on = window.__lessonKeys, joined = ev.ctrlKey || ev.metaKey;
      if (!on || !on.root.isConnected || ev.altKey || joined && ev.key !== "Enter" || ev.isComposing) return;
      var over = on.over(), took = on.run(ev.key, ev.target, joined, ev.shiftKey);
      if (!took) return;
      if (took !== "typed") ev.preventDefault();
      /* What is read over the card takes its key alone: Esc closes it, and never the microphone. */
      if (over && ev.stopImmediatePropagation) ev.stopImmediatePropagation();
      else ev.stopPropagation();
    }, true);
    ["focus", "blur"].forEach(function (type) {
      if (window.addEventListener) window.addEventListener(type, function () { if (window.__lessonKeys.root.isConnected) window.__lessonKeys.hold(); });
    });
  }

  function of(o) {
    var keys = {}, lesson = o.lesson, box = null, held = false;
    keys.wrote = function () { return !!box && !!String(box.value || "").trim(); };
    keys.hold = function () {
      var on = document.activeElement, opener = !!on && !!on.classList && on.classList.contains("lc-opener") && o.root.contains(on);
      var want = !!lesson.over || opener || !!box && on === box || keys.wrote() || !o.back && o.asking();
      if (document.hasFocus && !document.hasFocus()) want = false;
      if (want === held || o.told(want) === false) return;
      held = want;
    };
    keys.clear = function () { box = null; };
    keys.own = function (one) {
      box = one;
      ["focus", "blur"].forEach(function (type) { one.addEventListener(type, keys.hold); });
    };
    keys.refocus = function () {
      var to = box || o.root.querySelector(".lc-body .lc-wide");
      if (to && typeof pycmd === "function") to.focus({preventScroll: true});
      keys.hold();
    };
    /* Whether the card used the key; "typed": it goes into the box, which has the keyboard now. */
    keys.run = function (key, target, joined, shifted) {
      var tag = target && target.tagName || "", button = tag === "BUTTON" && o.root.contains(target), go = key === "Enter" || key === " ";
      if (joined && !o.written) return false;
      if (lesson.over) {
        if (key === "Escape") lesson.over();
        return key === "Escape" || go && tag !== "BUTTON";
      }
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(tag)) {
        if (key === "Escape") target.blur();
        else if (key === "Enter" && target === o.field() && (joined || !o.paragraphs && !(shifted && o.written))) o.press();
        else return false;
        return true;
      }
      if (key === "Escape") {
        o.hide();
        return true;
      }
      if (joined || go && (o.back || button)) return false;
      /* Space goes on with words begun, and never hands them in. */
      if (box && key.length === 1 && o.asking() && (keys.wrote() || key !== " " && !(/^r$/i.test(key) && o.plays()))) {
        box.focus({preventScroll: true});
        return "typed";
      }
      if (go) {
        if (target && target.classList && target.classList.contains("lc-choose")) target.click();
        else o.press();
        return true;
      }
      if (o.asking() && o.draw(key)) return true;
      if (/^[1-9]$/.test(key)) return o.keyed !== false && o.asking() && o.pick(key - 1);
      return key === "ArrowLeft" || key === "ArrowRight" ? o.move(key === "ArrowRight" ? 1 : -1) : false;
    };
    ["focusin", "focusout"].forEach(function (type) { o.root.addEventListener(type, function () { setTimeout(keys.hold, 0); }); });
    listen(keys, o);
    return keys;
  }
  return {of: of};
})();
/* lesson-keys:end */
/* lesson-core:begin */
/* A lesson on one card: its ideas asked one after another, by hand or with Omnia. Written in
   docs/samples/shared/lesson/lesson.js and copied into the templates by
   scripts/dev/sample_blocks.py: edit it there, never here. Every pycmd call is behind typeof
   pycmd; with no Omnia the card works the same, and its last line says which button to press.
   It has all of LessonText (text.js, copied before it); its keyboard is LessonKeys (keys/keys.js);
   start(o) runs the card and returns the lesson its drawing uses. o:
     root, id (whose attempt it is), look ("auto" follows Anki's theme), readSeconds (before the
     first idea plays), questionSeconds and answerSeconds (Auto with no Omnia);
     ideas (at most 20): [{label (short: a tab, a grade's reason), answer, accepts, options, loose, context}];
       words: the answer is said again word for word; free: answered in the learner's own words, with
       the question, the role of the idea and the checks a good answer meets (facts: it states them);
       kind: "number" (one value, near: how far from it still counts) or "order" (lines, as shown;
       answer: their right places, "3 1 2");
     given(idea, answer, aloud, ticks, short) -> what a free or repeated answer comes to: {ticks, own, grade};
     wholeName: what the whole lesson's recording is called;
     quiet: an answer is followed by the next idea at once, and all is shown at the end;
     boxed: Check hands in words alone: that an answer was said with nobody listening is lesson.aloud();
     written: answers are written: an empty box is no answer, never one said aloud, Shift+Enter
       starts a new line and Ctrl+Enter is Check too; paragraphs: so does Enter alone;
     held: the drawing times one long answer itself (draw.held() once it is asked);
     short() -> whether that answer was far too short: it is Hard at most;
     counted(i, text) -> what the card counts in a free answer by itself: {short: Hard at most,
       whoever ticks it, unmet: [the checks it does not do, whatever a teacher says]};
     tabs: the last tab's name, or "" when the drawing has a list of its own to move by;
     unit: what an idea is called when its label is a number ("question");
     judge(idea, text) -> right or not (else: the text is the answer or a form it accepts);
     draw: {stage(box, lesson), whole(box, lesson) or null, peek(box, i, lesson)}, and if it has them:
       opening(box, lesson): what is on the stage until the first idea is reached, with soon(n), the
       seconds left before it; turn(now): whose turn it is, told at every change of {playing, asked,
       hearing, speaking, checking, voice, shown, closing}; aside(): the marks of the other ideas
       changed; score(box, lesson): the score line; pause(on): something is read over the card, or no more;
       key(key) -> whether the drawing used a key pressed while its idea is asked;
     player: {play(i, done, how), skip(), stop(), pause(), resume()}, or null. how: "" as idea i is
     reached, "again" (a replay), "on" (from i to the lesson's end), "all" (the whole lesson, for
     its last tab). It calls
     lesson.sounding() once it is heard, lesson.introducing(on) while what plays is read out before
     the first idea (the play control and Enter then call skip()), lesson.reached(i) as it
     comes to idea i by itself.
   An answered idea is locked: it is looked at and heard again, never answered again. Drawn again in
   the same showing, the card goes on where it was: what was handed in, what stands in each box
   (LessonAttempt, before it), and nothing read out twice (lesson.resumed). The back is
   the front with an element #lc-back before it: every answer shown, the score on top.
   With Omnia the note type's settings reach the card as it begins: whether what is said before the
   first idea plays by itself (lesson.hushed: it does not; its words stay to read, its play button
   plays it), the shares an answer is counted by (lesson.share(name, by default)), and once it is
   over what grades the card (lesson.result() -> {by: "lowest" | "average" | "share", grade}).
   With Omnia (plugin lesson_walk) Voice Answer and Auto Flip do for each idea what they do for a
   card. The page says begin, ask (the idea's audio is over; typed: its box is written in already),
   shown (its answer is), away, typing, focus, answer, count, tick, hold, reading, switch and finish; it hears window.omniaLesson.take({type:
   listening | speaking | checking | deaf | mark | note | again | tick | expire | next | pause | enter}).
   Never write a field reference inside a script:
   Anki fills it in, even inside a comment. */
window.LessonCard = (function () {
  var C = Object.assign({}, window.LessonText), T = window.LessonAttempt, MOST = 24, LOOK = 1500, NOTE = 5000;
  /* Seconds before the first idea where what is said first is not played: seen before, or new. */
  var HUSHED = [3, 8];
  var AGAIN = ["This lesson starts again.", "This lesson starts again. What you wrote is still in the boxes."];

  C.live = function () { return typeof pycmd === "function"; };
  C.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  /* A button of the card ("tappable": AnkiDroid leaves a tap on it to the card). */
  C.button = function (parent, cls, text, run) {
    var b = C.el(parent, "button", cls + " tappable", text);
    b.type = "button";
    b.addEventListener("click", function (ev) {
      if (ev.stopPropagation) ev.stopPropagation();
      run(ev);
      /* A press of the mouse leaves the keyboard to the question, not to the button. */
      if (ev.detail && document.activeElement === b) b.blur();
    });
    return b;
  };
  C.clear = function (node) {
    while (node.firstChild) node.removeChild(node.firstChild);
    return node;
  };
  /* Words not shown yet, blurred: other letters stand in the page, so nothing gives them away. */
  C.blur = function (parent, text) {
    var node = C.el(parent, "span", "lc-blur", C.plain(text).replace(/[0-9A-Za-z\u00c0-\u1ef9]/g, "x"));
    node.setAttribute("role", "img");
    node.setAttribute("aria-label", "hidden until you answer");
    return node;
  };
  /* Pieces drawn in parent: the answers marked, or blurred while not seen. */
  C.words = function (parent, pieces, seen) {
    pieces.forEach(function (p) {
      if (!p.key) parent.appendChild(document.createTextNode(p.text));
      else if (seen) C.el(parent, "mark", "", p.text);
      else C.blur(parent, p.text);
    });
    return parent;
  };

  C.start = function (o) {
    var root = o.root, ideas = o.ideas, draw = o.draw, player = o.player || null;
    var back = !!document.getElementById("lc-back"), facts = window.omniaCard;
    var card = facts && facts.card_id ? facts.card_id : null;
    /* What Omnia is told each idea asks. */
    var asked = ideas.map(function (idea) {
      var from = offset(idea);
      return {label: idea.label, answer: idea.answer, accepts: idea.accepts || [],
        options: (idea.lines || idea.options || []).slice(from, from + MOST), loose: !!idea.loose, context: idea.context || "",
        words: !!idea.words, free: !!idea.free, question: idea.question || "", role: idea.role || "",
        checks: idea.checks || [], facts: !!idea.facts, full: idea.full || "", kind: idea.kind || "", near: idea.near || 0};
    });
    var state = T.open({key: o.id, showing: card ? card + ":" + facts.reps : "", ideas: ideas, print: T.sign(JSON.stringify(asked)), back: back});
    var marks = state.marks, omnia = null, index = 0, ended = back, full = back && !!draw.whole;
    /* phase: what Omnia was last told of the idea on screen ("ask", "shown" or ""). */
    var turn = 0, phase = "", since = 0, spent = {}, moved = false, typed = false;
    var playing = -1, sounds = 0, paused = false, waiting = null, hearing = false, again = false, pressed = 0;
    var intro = false, skip = -1, field = null, given = "", check = null, status = null, line = null, tabs = [], rail = null;
    var voice = false, auto = false, taught = false, left = null, counting = null, buttons = {};
    var opening = !back && !!draw.opening, speaking = false, checking = false, closing = null, off = false, early = false;
    var notice = state.again === "edited" ? AGAIN[1] : "";
    /* kept: what a drawing keeps of this attempt for the back (a talk's notes, its seconds). */
    var lesson = {back: back, seed: state.seed, count: ideas.length, kept: state.kept = state.kept || {}, resumed: false, hushed: false};

    var keys = window.LessonKeys.of({root: root, lesson: lesson, back: back, written: o.written, paragraphs: o.paragraphs, keyed: o.keyed,
      asking: function () { return !full && !opening && !done(index); }, plays: function () { return !!line; },
      field: function () { return field; }, press: press, hide: hide, pick: pick, move: move,
      draw: function (key) { return !!draw.key && draw.key(key); },
      told: function (on) {
        if (!omnia || !root.isConnected) return false;
        post("focus", {held: on});
        return true;
      }});

    /* --- Omnia ----------------------------------------------------------------------- */
    function post(op, data, reply) {
      if (typeof pycmd !== "function" || !card) return;
      data.card_id = card;
      pycmd("omnia:" + JSON.stringify({plugin: "lesson_walk", op: op, data: data}),
        reply || function () { /* nothing to do */ });
    }
    function tell(op, data, reply) {
      if (omnia && !back) post(op, data || {}, reply);
    }
    /* The first of idea's options Omnia is told of: it takes MOST at a time, the answer among
       them (a passage has more sentences than that). */
    function offset(idea) {
      var list = idea.options || [], at = list.indexOf(idea.answer);
      return Math.max(0, Math.min(list.length - MOST, at - MOST / 2));
    }
    function begin() {
      post("begin", {ideas: asked}, function (r) {
        if (!r || !r.ok || !root.isConnected) {
          start();
          return;
        }
        omnia = r;
        taught = !!r.teacher;
        lesson.hushed = r.opening === false;
        if (r.card) state.card = r.card;
        var lost = reconcile(r.marks || []);
        if (r.line) state.line = String(r.line);
        switches(r);
        keys.hold();
        if (lost || !back && !moved && marks.some(Boolean)) {
          if (!lost) index = Math.max(0, unanswered());
          resume();
          return;
        }
        start();
        if (back) index = firstMissed();
        if (back || marks.some(Boolean)) paint();
        if (phase) heard();
      });
    }

    /* The marks are Omnia's. One it has not (it was started again meanwhile) is an answer to hand
       in once more: its words go back to the box. Whether there was one. */
    function reconcile(told) {
      var lost = false;
      if (!back) {
        marks.forEach(function (m, i) {
          if (!m || told.some(function (one) { return one && one.index === i; })) return;
          if (m.option === null && m.text) state.typed[i] = m.text;
          marks[i] = null;
          lost = true;
          index = Math.min(index, i);
        });
        if (lost) notice = AGAIN[Object.keys(state.typed).length ? 1 : 0];
      }
      told.forEach(function (m) { if (m) merge(m.index, m, true); });
      return lost;
    }

    /* --- where the lesson stands -------------------------------------------------------- */
    function done(i) { return back || !!marks[i]; }
    function unanswered() { return marks.findIndex(function (m) { return !m; }); }
    function firstMissed() {
      return Math.max(0, marks.findIndex(function (m) { return m && !m.right; }));
    }
    /* Off the idea on screen: its audio, its clock, Omnia's microphone and timer. */
    function leave() {
      turn += 1;
      clearTimeout(waiting);
      seconds(null);
      // First: stopping ends the introduction, and an idea left during it was not heard.
      playing = -1;
      if (player) player.stop();
      hearing = speaking = checking = false;
      if (phase === "ask") spent[index] = (spent[index] || 0) + Date.now() - since;
      if (phase) tell("away");
      phase = "";
    }
    /* The idea on screen is heard: ask for its answer, or say that the answer is there. */
    function heard() {
      if (full || !root.isConnected) return;
      phase = done(index) ? "shown" : "ask";
      since = Date.now();
      typed = false;
      at(index, true);
      if (o.held && phase === "ask") {
        phase = "";
        draw.held();
        return;
      }
      /* Nobody listens over words that stand in the box already: they are the answer begun. */
      tell(phase, phase === "ask" && voice && written() ? {index: index, typed: true} : {index: index});
      sound();
      count();
    }
    /* Where the learner is, kept: idea i, and whether it was asked (or its answer shown). */
    function at(i, asked) {
      if (back) return;
      T.save(Object.assign(state, {at: i, asked: asked ? i : -1, begun: state.begun || !!asked}));
    }
    /* Drawn again in the same showing: on where it was, with nothing read out before it. */
    function resume() {
      moved = lesson.resumed = true;
      opening = false;
      leave();
      paint();
      if (state.asked === index || done(index)) heard();
      else run(index);
    }
    /* The first idea is reached: what was read before it goes. */
    function reach() {
      if (!opening) return;
      opening = false;
      paint();
    }
    /* Play idea i (the one on screen, unless its line in the whole lesson is pressed). */
    function run(i, how) {
      leave();
      var mine = turn;
      if (!player) {
        reach();
        heard();
        return;
      }
      playing = i;
      sounds = 0;
      sound();
      player.play(i, function () {
        if (mine !== turn || !root.isConnected) return;
        state.heard[i] = true;
        playing = -1;
        if (full) paint();
        sound();
        heard();
      }, how || "");
    }
    function open(i) {
      moved = true;
      opening = false;
      leave();
      index = i;
      full = false;
      again = false;
      notice = "";
      at(i, false);
      paint();
      run(i);
    }
    function whole() {
      moved = true;
      opening = false;
      leave();
      full = true;
      paint();
      if (player) run(0, "all");
    }
    /* Omnia goes on: a right answer said aloud moves on at once, so the verdict is held on
       screen for LOOK ms first. A press meanwhile goes on by itself. */
    function goOn() {
      var mine = turn, left = phase === "shown" ? LOOK - (Date.now() - since) : 0;
      if (left <= 0) next();
      else setTimeout(function () { if (mine === turn && root.isConnected) next(); }, left);
    }
    /* The next idea with no answer yet; after the last one the card turns over. */
    function next() {
      moved = true;
      var i = unanswered();
      if (!back && i >= 0) {
        open(i);
        return;
      }
      if (back || ended && C.live()) return;
      if (closing !== null) return;
      if (!awaited()) end();
      else {
        closing = setTimeout(end, NOTE);
        sound();
      }
    }
    /* Whether a teacher's note is still on its way. */
    function awaited() { return marks.some(function (m) { return m && m.pending; }); }
    /* The lesson is over: its notes are there, or no longer waited for. */
    function end() {
      clearTimeout(closing);
      closing = null;
      if (!root.isConnected) return;
      leave();
      ended = true;
      if (!C.live()) {
        full = !!draw.whole;
        index = firstMissed();
        paint();
      } else if (!omnia) pycmd("ans");
      else {
        tell("finish", {}, function (r) {
          state.line = r && r.line || "";
          state.card = r && r.card || state.card;
          T.save(state);
          if (root.isConnected) pycmd("ans");
        });
      }
    }

    /* --- answers ------------------------------------------------------------------------ */
    function right(idea, text, option) {
      if (idea.options && idea.options.length) {
        return option !== null && C.fold(idea.options[option]) === C.fold(idea.answer);
      }
      if (o.judge) return o.judge(idea, text);
      return [idea.answer].concat(idea.accepts || []).some(function (form) {
        return C.fold(form, idea.loose) === C.fold(text, idea.loose);
      });
    }
    /* nobody: its time ran out with nobody listening, so it may have been said aloud; loud: the
       learner says that it was. */
    function answer(text, option, expired, nobody, loud) {
      var i = index, idea = ideas[i];
      if (full || opening || done(i)) return;
      var ms = (spent[i] || 0) + (phase === "ask" ? Date.now() - since : 0);
      var said = option === null ? tidy(text) : (idea.options || [])[option] || "", counts = counted(i, said);
      var short = !!(o.short && o.short()) || !!counts.short;
      phase = "";
      leave();
      moved = true;
      state.heard[i] = true;
      delete state.typed[i];
      marks[i] = {right: right(idea, said, option), text: said, option: option,
        expired: expired, short: short};
      /* Said with nobody listening: the learner says how it went. */
      var aloud = !!(idea.free || idea.words) && !said && !o.written &&
        (!!loud || expired && !!nobody || !expired && !o.boxed);
      if (o.given && (idea.free || idea.words)) Object.assign(marks[i], o.given(idea, said, aloud));
      if (omnia && idea.free && said) marks[i].pending = true;   /* until Omnia says who ticks it */
      at(i, true);
      if (!o.quiet) paint();
      var told = option === null ? -1 : option - offset(idea);
      tell("answer", {index: i, text: said, option: told < 0 || told >= MOST ? null : told, right: marks[i].right,
        elapsed_ms: Math.max(0, Math.round(ms)), expired: expired, aloud: aloud, short: short, unmet: counts.unmet || []}, function (r) {
        if (!r || !r.mark) return;
        merge(i, r.mark, r.ok === false);
        /* A sentence is as right as its grade: letters are measured there, whole words here. */
        var was = marks[i].right;
        if (idea.loose && r.mark.ease) marks[i].right = r.mark.ease > 2;
        if (idea.free || idea.words) {
          noted();
          return;
        }
        T.save(state);
        if (!root.isConnected || full || index !== i) return;
        if (was === marks[i].right) grade();
        else paint();
      });
      go();
    }
    /* What the card counts in answer i by itself. */
    function counted(i, text) { return ideas[i].free && text && o.counted ? o.counted(i, text) : {}; }
    /* An answer as it is kept: a text keeps its paragraphs. */
    function tidy(text) { return o.paragraphs ? C.tidy(text) : C.clean(text); }
    /* What the box holds; "" while it is as it was given (a sentence to correct). */
    function written() {
      var text = field ? tidy(field.value) : "";
      return C.clean(text) === given ? "" : text;
    }
    /* From an answer to what follows it: its own answer, or the next idea at once. */
    function go() {
      if (!o.quiet) heard();
      else next();
    }
    /* What Omnia says of idea i: its grade; for an answer it heard, right or wrong as well. */
    function merge(i, m, verdict) {
      if (!ideas[i]) return;
      var was = marks[i] || {text: "", option: null, expired: false, right: false};
      if (verdict) {
        was.right = !!m.right;
        was.said = m.spoken !== undefined ? !!m.spoken : m.option === null || m.option === undefined;
        was.text = tidy(m.heard);
        was.option = typeof m.option === "number" ? m.option + offset(ideas[i]) : null;
        if (was.option !== null) was.text = (ideas[i].options || [])[was.option] || was.text;
      }
      was.grade = m.grade || "";
      was.percent = typeof m.percent === "number" ? m.percent : null;
      ["free", "ticks", "own", "pending", "note", "short"].forEach(function (name) {
        if (m[name] !== undefined) was[name] = m[name];
      });
      if (was.free) was.right = !!m.right;
      marks[i] = was;
      state.heard[i] = true;
      T.save(state);
    }
    /* Enter, Space and the main button: Check, then Next. An empty box asks once more, as
       Skip: an answer is kept for good. While the introduction is read, they skip it. Two presses
       within 0.4 s are one. */
    function press() {
      if (Date.now() - pressed < 400) return;
      pressed = Date.now();
      if (lesson.over) {
        lesson.over();
        return;
      }
      if (intro && !written()) player.skip();
      else if (opening) {
        moved = true;
        run(index);
      } else if (closing !== null) end();
      else if (full || done(index)) {
        next();
      } else if (!o.written && !o.boxed && (ideas[index].free || ideas[index].words)) {
        var said = written();
        if (said || phase === "ask" && !(hearing || speaking || checking)) answer(said, null, false);
      } else if (field && !written() && skip !== index) {
        skip = index;
        check.textContent = given ? "Skip: nothing changed" : "Skip";
        field.placeholder = "No answer yet";
        focus();
      } else if (field) answer(written(), null, false);
    }
    /* To the idea step places on, or the whole lesson after the last; whether there is one. */
    function move(step) {
      var end = o.tabs || draw.aside ? ideas.length : ideas.length - 1, to = (full ? ideas.length : index) + step;
      if (to < 0 || to > end || opening) return false;
      if (o.inOrder && to < ideas.length && !done(to) && to !== unanswered()) return false;
      if (to === ideas.length) whole();
      else open(to);
      return true;
    }
    function pick(option) {
      if (!(ideas[index].options || [])[option]) return false;
      answer("", option, false);
      return true;
    }

    /* --- Voice and Auto: Voice Answer and Auto Flip on this card ----------------------------- */
    function switches(r) {
      voice = !!r.voice;
      auto = !!r.auto;
      [["voice", voice], ["auto", auto]].forEach(function (pair) {
        buttons[pair[0]].setAttribute("aria-pressed", String(pair[1]));
        buttons[pair[0]].classList.toggle("lc-hide", back ||
          pair[0] === "voice" && !omnia || pair[0] === "auto" && !!o.held);
      });
      seconds(auto ? left : null);
      if (field) field.placeholder = voice ? "Say it, or type" : hintText;
      sound();
    }
    function turnOn(what) {
      var on = !(what === "voice" ? voice : auto);
      if (omnia) {
        tell("switch", {what: what, on: on}, function (r) {
          if (r && r.ok && root.isConnected) switches(r);
        });
        return;
      }
      switches({voice: false, auto: T.auto(on)});
      count();
    }
    /* The seconds left, in the Auto switch; null: none are counted. */
    function seconds(n) {
      clearTimeout(counting);
      left = n;
      buttons.left.textContent = n === null ? "" : n + " s";
    }
    /* With no Omnia the page times each idea itself: the question, then its answer. */
    function count() {
      if (omnia || back || !auto || !phase || paused || full) return;
      (function tick(n) {
        seconds(n);
        counting = setTimeout(function () {
          if (!root.isConnected) return;
          if (n > 1) tick(n - 1);
          else if (done(index)) next();
          else answer(written(), null, true, true);
        }, 1000);
      })(phase === "ask" ? o.questionSeconds : o.answerSeconds);
    }

    /* --- drawing ------------------------------------------------------------------------- */
    var hintText = "";
    function paint() {
      hide();
      keys.clear();
      field = check = status = line = null;
      given = "";
      tabs.forEach(function (b, i) {
        var m = marks[i], now = full ? i === ideas.length : i === index;
        b.classList.toggle("lc-ok", !!m && m.right);
        b.classList.toggle("lc-no", !!m && !m.right);
        if (now) b.setAttribute("aria-current", "step");
        else b.removeAttribute("aria-current");
        if (i < ideas.length) {
          b.querySelector("span").textContent = m ? (m.right ? "\u2713 Correct" : "\u2717 Missed") :
            back ? "Not answered" : "To do";
        }
        if (now) rail.scrollLeft = (b.offsetLeft || 0) - (rail.clientWidth - b.offsetWidth) / 2;
      });
      C.clear(body);
      if (notice) C.el(body, "p", "lc-notice", notice);
      if (ended) score(body);
      root.classList.toggle("lc-begun", !opening);
      if (opening) draw.opening(C.el(body, "div", "lc-stage lc-opening"), lesson);
      else if (full) draw.whole(C.el(body, "div", "lc-whole"), lesson);
      else draw.stage(C.el(body, "div", "lc-stage"), lesson);
      sound();
      grade();
      focus();
      keys.hold();
    }
    /* The keyboard to the answer box on a computer; on a phone it would hide the task. */
    function focus() {
      if (field && C.live() && !lesson.over) field.focus({preventScroll: true});
    }
    /* The play line and the microphone as they stand. */
    function sound() {
      var on = playing >= 0 && sounds > 0;
      if (line) {
        line.disc.classList.toggle("lc-on", on && !paused && !intro);
        line.disc.classList.toggle("lc-skip", on && intro);
        line.disc.title = on && intro ? "Skip to the recording" : "";
        line.disc.setAttribute("aria-label", !on ? "Play" : intro ? "Skip to the recording" :
          paused ? "Go on" : "Pause");
        if (!on) {
          lesson.progress(0, full ? o.wholeName || "The whole recording" :
            state.heard[index] && playing < 0 ? "Replay" : "Listen");
        }
      }
      if (draw.turn && !full && !opening) {
        draw.turn({playing: on, asked: phase === "ask" || !player, hearing: hearing, speaking: speaking,
          checking: checking, voice: voice, shown: done(index), closing: closing !== null});
      }
      if (!status) return;
      status.classList.toggle("lc-mic", hearing || again);
      status.textContent = again ? "Say it again: " + ideas[index].answer :
        !hearing ? "" : done(index) ? "Say \u201cdone\u201d to go on" : "Listening";
    }
    /* The grade Omnia gave the idea on screen, beside its verdict. */
    function grade() {
      var m = marks[index], box = body.querySelector(".lc-grade");
      if (!box) return;
      box.textContent = m && m.grade ? m.grade +
        (m.percent === null ? "" : " \u00b7 " + m.percent + "%") : "";
    }
    /* How the lesson went: how many are right, which are not, and what that makes the card. */
    function score(parent) {
      if (draw.score && marks.some(Boolean)) {
        draw.score(C.el(parent, "div", "lc-score"), lesson);
        return;
      }
      var good = marks.filter(function (m) { return m && m.right; }).length;
      function names(want) {
        var some = ideas.filter(function (_, i) { return want(marks[i]); });
        return (o.unit && some.length ? o.unit + (some.length > 1 ? "s " : " ") : "") +
          some.map(function (idea) { return idea.label; }).join(", ");
      }
      var missed = names(function (m) { return m && !m.right; });
      var open = names(function (m) { return !m; }), row = C.el(parent, "div", "lc-score");
      if (!marks.some(Boolean)) {
        C.el(row, "span", "", "Not answered here: grade yourself.");
        return;
      }
      C.el(row, "b", "", good + " of " + ideas.length);
      C.el(row, "span", "", [missed && "Missed: " + missed, open && "Not answered: " + open]
        .filter(Boolean).join(" \u00b7 ") || "All correct");
      C.el(row, "small", "", state.line || (good === ideas.length ?
        "Every answer is right: press Good" : "Lowest result: press Again"));
    }

    /* --- what the drawing is made of -------------------------------------------------------- */
    lesson.index = function () { return index; };
    lesson.done = done;
    lesson.mark = function (i) { return marks[i]; };
    lesson.heard = function (i) { return done(i) || !!state.heard[i]; };
    lesson.open = open;
    lesson.whole = whole;
    lesson.redraw = paint;
    lesson.press = press;
    lesson.ended = function () { return ended; };
    /* Closes what is read over the card, while something is (LessonStudy). */
    lesson.over = null;
    lesson.pick = function (option) { answer("", option, false); };
    /* With o.boxed: the learner says that it was said aloud, with nobody listening. */
    lesson.aloud = function () { answer("", null, false, false, true); };
    /* An answer the drawing put together itself (an order), as it is written. */
    lesson.give = function (text) { answer(text, null, false); };
    lesson.ideas = ideas;
    lesson.written = !!o.written;
    lesson.voice = function () { return voice; };
    /* Whether Omnia runs the card, and whether somebody writes a note on a free answer. */
    lesson.omnia = function () { return !!omnia; };
    lesson.teacher = function () { return taught; };
    lesson.share = function (name, own) {
      var set = omnia ? (omnia["tuning"] || {})[name] : null;
      return typeof set === "number" ? set : own;
    };
    lesson.result = function () { return omnia && state.card || {by: "lowest", grade: ""}; };
    /* The learner's own ticks on idea i, their last word on it. */
    lesson.tick = function (i, ticks) {
      var m = marks[i];
      if (!m) return;
      Object.assign(m, o.given(ideas[i], m.text, true, ticks, m.short));
      T.save(state);
      paint();
      if (!omnia) return;
      post("tick", {index: i, ticks: ticks}, function (r) {
        if (!r || !r.mark) return;
        merge(i, r.mark, false);
        noted(r);
      });
    };
    /* The drawing times this answer: hear it from now (on), or no more; heard(ok): whether
       somebody listens. */
    lesson.hold = function (on, ok) {
      if (!omnia || !voice) ok(false);
      else tell("hold", {index: index, on: on, short: !on && !!(o.short && o.short())}, function (r) { ok(!!(r && r.ok)); });
    };
    /* The answer the drawing timed is over, and nobody heard it. */
    lesson.said = function () { answer("", null, false); };
    /* What stands in idea i's box, not handed in; and keeping what the drawing put in kept. */
    lesson.begun = function (i) { return state.typed[i] || ""; };
    lesson.keep = function () { T.save(state); };
    /* Something is read over the card (on), or no more: nothing moves meanwhile. */
    lesson.reading = function (on) {
      if (omnia) post("reading", {on: on});
      else pause(on);
      keys.hold();
    };
    /* Play on from idea i to the lesson's end (its line in the whole lesson is pressed). */
    lesson.play = function (i) {
      moved = true;
      run(i, "on");
    };
    /* What is on screen again: its idea, or the whole lesson. */
    lesson.replay = function () {
      var first = opening || early;   /* before the first idea: what is said first, from its start */
      if (first) lesson.hushed = early = false;
      moved = true;
      if (full) run(0, "all");
      else run(index, first ? "" : "again");
    };
    lesson.playing = function (i) { return playing === i; };
    /* The player: the audio really sounds now. An app may block it until a tap. */
    lesson.sounding = function () {
      if (playing < 0 || sounds) return;
      sounds = Date.now();
      begun();
      sound();
    };
    /* The idea is heard from when its own audio sounds, not while the introduction is read. */
    function begun() { if (playing >= 0 && sounds && !intro) state.heard[playing] = true; }
    /* The player: what plays is read out before the first idea (on), or no more. */
    lesson.introducing = function (on) {
      if (intro === on) return;
      intro = on;
      begun();
      if (on || playing < 0) sound();
      else if (opening) reach();
      else sound();
    };
    /* The player: the whole lesson has come to idea i, which has been heard now. */
    lesson.reached = function (i) {
      playing = i;
      state.heard[i] = true;
    };
    /* How far the audio is (0-1) and who is speaking. */
    lesson.progress = function (share, who) {
      if (!line) return;
      line.bar.style.width = Math.round(share * 100) + "%";
      if (who) line.who.textContent = who;
    };
    /* The round play button, who is speaking, and how far it is. */
    lesson.playRow = function (parent) {
      var row = C.el(parent, "div", "lc-play");
      var disc = C.button(row, "lc-disc", "", function () {
        if (playing < 0 || !sounds) {
          lesson.replay();
          return;
        }
        if (Date.now() - sounds < 400) return;   /* the tap that let the sound start */
        if (intro) {
          sounds = Date.now();
          player.skip();
          return;
        }
        paused = !paused;
        player[paused ? "pause" : "resume"]();
        sound();
      });
      disc.setAttribute("data-aud", "lesson");
      C.el(disc, "i");
      var side = C.el(row, "div", "lc-line"), who = C.el(side, "span", "lc-who");
      line = {disc: disc, who: who, bar: C.el(C.el(side, "div", "lc-track"), "i")};
    };
    /* A box the learner types in: the keyboard is its own while it has it, or holds their words. */
    lesson.owns = keys.own;
    lesson.refocus = keys.refocus;
    /* The answer box with Check beside it; long: a box for a whole sentence; start: the words it
       opens with, which are no answer until something in them is changed. What is typed is kept
       with every key. */
    lesson.box = function (parent, hint, long, start) {
      var row = C.el(parent, "div", "lc-ask" + (long ? " lc-long" : ""));
      field = C.el(row, long ? "textarea" : "input", "lc-field tappable");
      if (long) field.setAttribute("rows", "3");
      else field.type = "text";
      field.value = state.typed[index] || start || "";
      given = C.clean(start);
      hintText = hint;
      field.placeholder = voice ? "Say it, or type" : hint;
      field.setAttribute("aria-label", "Your answer");
      ["autocomplete", "autocapitalize", "autocorrect"].forEach(function (name) {
        field.setAttribute(name, "off");
      });
      field.setAttribute("spellcheck", "false");
      lesson.owns(field);
      var i = index;
      field.addEventListener("input", function () {
        state.typed[i] = field.value;
        T.save(state);
        check.textContent = "Check";
        skip = -1;
        if (typed) return;
        typed = true;
        hearing = speaking = checking = false;
        sound();
        tell("typing");
      });
      check = C.button(row, "lc-go", "Check", press);
      if (!draw.turn) lesson.status(parent);
      return row;
    };
    /* Where the card says that it listens; one per stage. */
    lesson.status = function (parent) {
      status = C.el(parent, "p", "lc-say");
      status.setAttribute("aria-live", "polite");
    };
    /* The verdict on idea i: key with a tick or a cross, and what was answered beside a miss. */
    lesson.verdict = function (parent, i, key) {
      var m = marks[i], p = C.el(parent, "p", "lc-verdict");
      p.setAttribute("aria-live", "polite");
      if (m) p.classList.add(m.right ? "lc-ok" : "lc-no");
      C.el(p, "b", "", (m ? (m.right ? "\u2713 " : "\u2717 ") : "") + key);
      C.el(p, "span", "lc-grade");
      if (!m) C.el(p, "small", "", "Not answered.");
      else if (!m.text) C.el(p, "small", "", "No answer.");
      else if (!m.right || C.fold(m.text) !== C.fold(key)) {
        C.el(p, "small", "", (m.said ? "You said " : "You wrote ") + m.text);
      }
      return p;
    };
    /* The main button of an answered idea. */
    lesson.next = function (parent) {
      if (ended) return;
      var b = C.button(parent, "lc-go lc-wide", unanswered() >= 0 ? "Next" : "See result", press);
      if (C.live()) b.focus({preventScroll: true});
      lesson.status(parent);
    };

    /* --- the panel that opens on hover, keyboard focus or a long press ------------------------ */
    var body = C.el(null, "div", "lc-body"), panel = null, holding = null;
    root.insertBefore(body, root.querySelector(".lc-foot"));
    function hide() {
      clearTimeout(holding);
      if (panel && panel.parentNode) panel.parentNode.removeChild(panel);
      panel = null;
    }
    /* Show fill(panel) by target while it is pointed at; tap: a tap opens it as well. Returns
       whether the last touch was a long press (its click then does nothing else). */
    lesson.hint = function (target, fill, tap) {
      var long = false;
      function show() {
        hide();
        panel = C.el(root, "div", "lc-peek");
        panel.setAttribute("role", "tooltip");
        fill(panel);
        if (!panel.firstChild) {
          hide();
          return;
        }
        var at = target.getBoundingClientRect(), box = root.getBoundingClientRect();
        var edge = Math.max(12, box.width - panel.offsetWidth - 12);
        panel.style.left = Math.max(12, Math.min(at.left - box.left, edge)) + "px";
        panel.style.top = at.top - box.top + (at.height || 0) + 6 + "px";
      }
      function touch(ev) { return ev.pointerType === "touch"; }
      target.addEventListener("pointerenter", function (ev) { if (!touch(ev)) show(); });
      target.addEventListener("pointerleave", function (ev) {
        clearTimeout(holding);
        if (!touch(ev)) hide();
      });
      target.addEventListener("focus", function () { if (!long) show(); });
      target.addEventListener("blur", hide);
      target.addEventListener("pointerdown", function (ev) {
        long = false;
        clearTimeout(holding);
        if (!touch(ev)) return;
        holding = setTimeout(function () {
          long = true;
          show();
        }, 450);
      });
      ["pointerup", "pointercancel"].forEach(function (type) {
        target.addEventListener(type, function () { if (!long) clearTimeout(holding); });
      });
      target.addEventListener("contextmenu", function (ev) { if (long) ev.preventDefault(); });
      if (tap) target.addEventListener("click", show);
      return function () { return long; };
    };
    if (o.tabs) {
      rail = C.el(null, "div", "lc-rail");
      root.insertBefore(rail, body);
      rail.setAttribute("role", "group");
      rail.setAttribute("aria-label", "Parts of the lesson");
      ideas.forEach(function (idea, i) {
        var pressing = null, b = C.button(rail, "lc-tab", "", function () {
          if (!pressing || !pressing()) open(i);
        });
        C.el(b, "b", "", idea.label);
        C.el(b, "span");
        pressing = lesson.hint(b, function (box) { draw.peek(box, i, lesson); });
        tabs.push(b);
      });
      tabs.push(C.button(rail, "lc-tab lc-full", o.tabs, whole));
    }
    var corner = C.el(root.querySelector(".lc-hero") || root, "div", "lc-switches");
    buttons.voice = C.button(corner, "lc-switch lc-hide", "Voice", function () { turnOn("voice"); });
    buttons.voice.title = "Voice Answer on this card";
    buttons.auto = C.button(corner, "lc-switch lc-hide", "Auto", function () { turnOn("auto"); });
    buttons.auto.title = "Auto Flip on this card";
    buttons.left = C.el(buttons.auto, "span", "lc-left");

    /* A teacher's note, or new ticks, on an answer that is on screen, or was. */
    function noted(told) {
      if (told && told.line) state.line = told.line;
      if (told && told.card) state.card = told.card;
      T.save(state);
      if (closing !== null && !awaited()) end();
      else if (!root.isConnected) return;
      else if (full || done(index)) paint();
      else if (draw.aside) draw.aside();
    }
    function pause(on) {
      paused = on;
      if (playing >= 0 && player) player[paused ? "pause" : "resume"]();
      if (paused) {
        clearTimeout(waiting);
        clearTimeout(counting);
      } else if (!moved && playing < 0 && !phase) read(1);
      else count();
      if (draw.pause) draw.pause(on);
      sound();
    }

    /* An answer said aloud: Omnia is told what the card counts in it. */
    function said(i) {
      var counts = counted(i, marks[i].text);
      delete state.typed[i];
      T.save(state);
      if (!counts.short) return;
      marks[i].short = true;
      tell("count", {index: i, short: true, unmet: counts.unmet || []}, function (r) {
        if (!r || !r.mark) return;
        merge(i, r.mark, false);
        noted();
      });
    }

    /* --- what Omnia says ------------------------------------------------------------------- */
    window.omniaLesson = {take: function (message) {
      var d = message || {}, here = d.index === index && !full;
      if (!root.isConnected || back && d.type !== "note") return;
      if (d.type === "listening") {
        hearing = here;
        speaking = checking = false;
        sound();
      } else if (d.type === "speaking" || d.type === "checking") {
        speaking = here && d.type === "speaking";
        checking = here && d.type === "checking";
        if (checking) hearing = false;
        sound();
      } else if (d.type === "note" && marks[d.index]) {
        merge(d.index, d, false);
        noted(d);
      } else if (d.type === "deaf") {
        if (here) hearing = again = speaking = checking = false;
        sound();
      } else if (d.type === "mark" && ideas[d.index]) {
        if (!marks[d.index]) {
          if (here) {
            phase = "";
            leave();
          }
          moved = true;
          merge(d.index, d, true);
          said(d.index);
          if (!here || !o.quiet) paint();
          if (here) go();
        } else {
          merge(d.index, d, false);
          grade();
        }
      } else if (d.type === "again") {
        again = here;
        hearing = false;
        sound();
      } else if (d.type === "tick") {
        seconds(phase && typeof d.seconds === "number" && d.seconds > 0 ? d.seconds : null);
      } else if (d.type === "expire") {
        if (here && !marks[index]) answer(written(), null, true, !d.listened);
      } else if (d.type === "next") {
        if (here) goOn();
      } else if (d.type === "pause") {
        pause(!!d.on);
      } else if (d.type === "enter") {
        var on = document.activeElement;   /* Anki took the key from what opens over the card */
        if (!lesson.over && on && on.classList && on.classList.contains("lc-opener")) on.click();
        else press();
      }
    }};

    /* --- off it goes ------------------------------------------------------------------------ */
    /* Seconds to read the title and the task, then the first idea. */
    function read(n) {
      if (!root.isConnected || moved || paused) return;
      if (n <= 0) {
        early = false;
        run(index);
        if (!intro) reach();
        return;
      }
      if (draw.soon) draw.soon(n);
      else if (player) lesson.progress(0, "Starts in " + n);
      waiting = setTimeout(function () { read(n - 1); }, 1000);
    }
    if (o.look === "auto") root.classList.add("lc-auto");
    if (back) root.classList.add("lc-turned");
    index = back ? firstMissed() : state.begun ? Math.min(state.at, ideas.length - 1) : 0;
    if (!back) T.save(state);
    switches({auto: T.auto()});
    if (!back && state.begun) resume();
    else paint();
    /* The lesson runs once Omnia has said how: the settings come first. Alone, or left without an
       answer for a second, it runs as it is. */
    function start() {
      if (off) return;
      off = true;
      if (back || moved || !root.isConnected) return;
      var wait = player && lesson.hushed && !o.readSeconds;
      early = wait;
      read(wait ? HUSHED[facts.reps ? 0 : 1] : player || opening ? o.readSeconds : 0);
    }
    if (card && C.live()) {
      setTimeout(start, 1000);
      begin();
    } else start();
    return lesson;
  };
  return C;
})();
/* lesson-core:end */
/* lesson-playlist:begin */
/* What a lesson plays, one thing after another: clips, and silences counted down. Written in
   docs/samples/shared/lesson/playing/playlist.js: edit it there. It comes after the player
   (IELTSAudio) and LessonCard, and before the skill's own script, which says what is played.
   of(o) runs one list at a time. o:
     root, lesson() -> the lesson (LessonCard's), once it draws;
     told: true when what is read out before the first idea is not to be read (again);
     started(item, items): an item starts;
     said(item, line, how): where the sound is: line is the last of the clip's lines that began, if
       it has any; told again and again while it plays;
     counting(n): the seconds left of a silence;
     failed(item): its clip cannot be played;
     stopped(): nothing plays any more.
   An item is {clip} (the player's; clip.lines: [{at (s, in its file), line: {who}}]) or {wait:
   seconds}, with who: who speaks; intro: it is read out before the first idea, and skipped as one;
   part [n, of]: its place in a bar of its own (else the bar is the whole list).
   Never write a field reference inside a script: Anki fills it in, even inside a comment. */
window.LessonPlaylist = (function () {
  var A = window.IELTSAudio, C = window.LessonCard;

  function of(o) {
    var media = document.getElementById("dynPlayer"), list = {}, broken = {}, told = !!o.told;
    /* run: which list plays; now: its item; live: the clip itself sounds, not the silence that
       wakes the headphones before it. */
    var run = 0, now = null, playing = null, live = false;

    /* Whether what comes before the first idea was heard, or skipped, before this drawing too,
       or is not to be played by itself (lesson.hushed). */
    list.told = function () { return told || !!(o.lesson() || {}).resumed || !!(o.lesson() || {}).hushed; };
    list.stop = function () {
      run += 1;
      if (now) clearTimeout(now.timer);
      if (playing) playing.stop();
      playing = now = null;
      if (o.stopped) o.stopped();
      if (o.lesson()) o.lesson().introducing(false);
    };
    /* Play items, then done(); how: what said is told of this list. */
    list.play = function (items, done, how) {
      list.stop();
      var mine = run, first = items[0] && items[0].clip, last = items.length && items[items.length - 1].clip;
      /* Stretches of one recording: the bar is its time. */
      var span = first && typeof first.start === "number" && items.every(function (item) {
        return item.clip && item.clip.file === first.file && typeof item.clip.start === "number";
      }) ? [first.start, last.end] : null;
      function begin(at) {
        var item = items[at];
        now = {item: item, at: at, of: items.length, span: span, how: how, skip: function () {
          told = true;
          list.play(items.filter(function (one) { return !one.intro; }), done, how);
        }};
        if (!item.intro) told = true;
        o.lesson().introducing(!!item.intro);
        if (o.started) o.started(item, items);
        if (item.clip) follow(true);
        else if (o.said) o.said(item, null, how);
      }
      (function from(at) {
        if (mine !== run) return;
        if (at >= items.length) {
          told = told || items.length > 0;
          list.stop();
          done();
          return;
        }
        live = false;
        begin(at);
        if (items[at].wait) {
          wait(items[at], function () { from(at + 1); });
          return;
        }
        /* The clips up to the next silence play as one, with no gap between them. */
        var to = at;
        while (to < items.length && items[to].clip) to += 1;
        playing = A.play(items.slice(at, to).map(function (item) { return item.clip; }), {
          started: function (n) {
            live = true;
            if (n) begin(at + n);
          },
          /* The rest is heard all the same. */
          failed: function (n, clip) {
            if (o.failed) o.failed(items[at + n]);
            if (broken[clip.file]) return;
            broken[clip.file] = true;
            C.el(o.root.querySelector(".lc-problems"), "p", "", "This audio cannot be played: " + clip.file);
          },
          done: function () { from(to); }
        });
      })(0);
    };
    function wait(item, done) {
      var mine = now;
      mine.wait = function (n) {
        o.lesson().sounding();
        if (o.counting) o.counting(n);
        o.lesson().progress(1, item.who);
        mine.left = n;
        mine.timer = setTimeout(function () { if (n > 1) mine.wait(n - 1); else done(); }, 1000);
      };
      mine.wait(item.wait);
    }
    /* Where the sound is: the bar, who is speaking, the line being said. */
    function follow(first) {
      var item = now.item, clip = item.clip, from = clip.start || 0, lines = clip.lines || [];
      var time = first ? from : Math.max(media.currentTime || 0, from);
      var long = (typeof clip.end === "number" ? clip.end : media.duration) - from;
      var share = long > 0 ? Math.max(0, Math.min(1, (time - from) / long)) : 0;
      var line = (lines.filter(function (mark) { return mark.at <= time + 0.05; }).pop() || lines[0] || {}).line;
      var end = now.span && (now.span[1] === null ? media.duration : now.span[1]);
      o.lesson().progress(end ? (time - now.span[0]) / (end - now.span[0]) :
        item.part ? (item.part[0] + share) / item.part[1] : (now.at + share) / now.of,
      line && line.who || item.who || "Playing");
      if (o.said) o.said(item, line || null, now.how);
    }
    if (media) {
      media.addEventListener("playing", function () { if (now && now.item.clip && live) o.lesson().sounding(); });
      media.addEventListener("timeupdate", function () { if (now && now.item.clip && live) follow(false); });
    }
    /* What LessonCard plays with; list_(i, how) is what idea i plays, as items. */
    list.player = function (list_) {
      return {
        play: function (i, done, how) { list.play(list_(i, how), done, how); },
        skip: function () { if (now) now.skip(); },
        stop: list.stop,
        pause: function () {
          if (now && now.timer) clearTimeout(now.timer);
          else if (media) media.pause();
        },
        resume: function () {
          if (now && now.timer) {
            now.wait(now.left);
            return;
          }
          var going = now && media && media.play();
          if (going && going.catch) going.catch(function () { /* the next press plays it */ });
        }
      };
    };
    return list;
  }
  return {of: of};
})();
/* lesson-playlist:end */
/* lesson-desk:begin */
/* What a lesson does that somebody opens: an examiner, or a teacher. Written in
   docs/samples/shared/lesson/desk/desk.js: edit it there. It comes after the player (IELTSAudio),
   LessonCard and LessonPlaylist, and before the skill's own drawing, which uses it.
   read(card, problems): the block of the Opening field headed by the card's name ("## Ask 1", then
   one sentence a line), and its clips among those of Opening audio (one a sentence, every block's
   in order). of(o): the opening on the card, lit as it is said, then a short silence before the
   first question. The play control or Enter skips it.
   Never write a field reference inside a script: Anki fills it in, even inside a comment. */
window.LessonDesk = (function () {
  var C = window.LessonCard, A = window.IELTSAudio, D = {};

  D.read = function (card, problems) {
    var before = 0, first = 0, lines = [];
    C.parse(document.getElementById("ie-d-opening"), []).ideas.forEach(function (block) {
      var said = block.lines.map(function (line) { return line.text; });
      if (C.fold(block.label) === C.fold(card)) {
        first = before;
        lines = said;
      }
      before += said.length;
    });
    if (!lines.length) problems.push("The Opening field has no \u201c## " + card + "\u201d: what is said first");
    return {lines: lines, clips: A.clips("opening").slice(first, first + lines.length)};
  };

  /* o: root, opening (from read), who (says it), first ("First question"), pause (the seconds of
     silence after it), and if somebody on the card is seen speaking, speaks(who): who does now, or "".
     failed(item): as LessonPlaylist's. */
  D.of = function (o) {
    var words = o.opening.clips, lesson = null, spans = [], soon = null, desk = {};
    /* The lesson, once it draws: LessonCard hands it over with the first thing drawn. */
    desk.use = function (one) { lesson = one; };
    /* Seconds to read the opening where nobody says it. */
    desk.seconds = function (least) {
      return words.length ? 0 : Math.max(least, Math.round(o.opening.lines.join(" ").split(" ").length / 2.5));
    };
    /* What the card plays (LessonPlaylist): the opening's items first, then whatever the skill
       puts after them. An item of an idea names it (idea). */
    desk.list = window.LessonPlaylist.of({
      root: o.root, lesson: function () { return lesson; }, told: !words.length, failed: o.failed,
      started: function (item, items) {
        if (o.speaks) o.speaks(item.clip ? item.who : "");
        if (item.intro) light(item.line);
        else if (items.length > 2) lesson.reached(item.idea);
      },
      counting: function (n) { desk.soon(n); },
      stopped: function () {
        if (o.speaks) o.speaks("");
        light(-1);
      }
    });
    /* The opening as items: none once it was heard. */
    desk.items = function () {
      var items = desk.list.told() ? [] : words.map(function (clip, line) {
        return {clip: clip, who: o.who, intro: true, line: line, part: [line, words.length]};
      });
      if (items.length) items.push({wait: o.pause, who: o.who, intro: true, line: words.length});
      return items;
    };
    desk.soon = function (n) {
      if (soon) soon.textContent = o.first + " in " + n;
    };
    /* The sentence being said, in the words on the card. */
    function light(at) {
      spans.forEach(function (span, i) {
        span.classList.toggle("lc-saying", i === at);
        span.classList.toggle("lc-after", at >= 0 && i > at);
      });
    }

    /* The opening in side: who says it, its sentences, then what to do, a line each. */
    desk.opening = function (side, todo) {
      if (words.length) lesson.playRow(side);
      else C.el(side, "p", "lc-label", o.who);
      var said = C.el(side, "p", "lc-said");
      spans = o.opening.lines.map(function (text) {
        var span = C.el(said, "span", "", text);
        said.appendChild(document.createTextNode(" "));
        return span;
      });
      var steps = C.el(side, "ol", "lc-todo");
      todo.forEach(function (text) { C.el(steps, "li", "", text); });
      soon = C.el(side, "p", "lc-soon", "\u00a0");
    };
    /* The two columns of a stage: the papers, and your turn. */
    desk.sides = function (box) {
      return {left: C.el(box, "div", "lc-left-side"), right: C.el(box, "div", "lc-right-side")};
    };
    /* Something else is drawn: the opening's words are gone. */
    desk.over = function () {
      spans = [];
      soon = null;
    };
    return desk;
  };
  return D;
})();
/* lesson-desk:end */
/* lesson-free:begin */
/* Answers in the learner's own words, on a lesson card (LessonCard, before it): what one comes to
   with no Omnia, the ticks, the teacher's note and the turn to speak. Written in
   docs/samples/shared/lesson/free/free.js: edit it there. No key marks such an answer: it is
   ticked for a few things a good one does, by a teacher's note (an AI model, with Omnia) or by the
   learner, who may change every tick. All of them is Good, half or more is Hard, fewer is Again.
   Better words are between ** **, key phrases between [[ ]]. */
window.LessonFree = (function () {
  var C = window.LessonCard, F = {};
  var SIGN = {g: "\u2713", h: "\u25d0", a: "\u2717", o: "\u25cb"};
  var GRADE = {g: "Good", h: "Hard", a: "Again", o: "not graded yet"};
  var MIC = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15a4 4 0 0 0 4-4V6a4 4 0 0 0-8 0v5a4 4 0 0 0 4 4z"/>' +
    '<path d="M5 11a7 7 0 0 0 14 0h-2a5 5 0 0 1-10 0H5zm6 7h2v4h-2z"/></svg>';

  function graded(share, good, hard) { return share >= good ? "Good" : share >= hard ? "Hard" : "Again"; }
  function met(ticks) { return ticks.filter(Boolean).length; }
  /* What an answer comes to on the page itself (LessonCard's given): aloud: said with nobody
     listening; ticks: the learner's, once they set one; short: too short to be Good. */
  F.given = function (idea, text, aloud, ticks, short) {
    if (ticks) {
      var grade = graded(met(ticks) / ticks.length, 0.8, 0.5);
      if (short && grade === "Good") grade = "Hard";
      return {free: true, own: true, ticks: ticks, grade: grade, right: grade === "Good"};
    }
    if (aloud || idea.free && text) return {free: true, own: true, ticks: [], grade: "", right: false};
    if (idea.free) {
      return {free: true, own: false, ticks: idea.checks.map(function () { return false; }), grade: "Again", right: false};
    }
    var said = C.compare(idea.answer, text), share = said.of ? said.got / said.of : 0;
    return {free: false, percent: Math.round(share * 100), grade: graded(share, 0.9, 0.7), right: share >= 0.9};
  };
  F.MIC = MIC;
  F.clock = function (s) { return Math.floor(s / 60) + ":" + ("0" + Math.floor(s) % 60).slice(-2); };
  F.small = function (parent, text, cls) { return C.el(parent, "p", "lc-small" + (cls ? " " + cls : ""), text); };
  /* Text with [[key phrases]] marked and **new words** strong. */
  F.rich = function (parent, text) {
    String(text).split(/(\[\[.*?\]\]|\*\*.*?\*\*)/).forEach(function (part) {
      var strong = /^\*\*/.test(part), key = /^\[\[/.test(part);
      if (strong || key) C.el(parent, strong ? "strong" : "mark", "", part.slice(2, -2));
      else if (part) parent.appendChild(document.createTextNode(part));
    });
    return parent;
  };
  /* A mark's sign, always with a word for who cannot see it. */
  F.sign = function (parent, tone) {
    var node = C.el(parent, "span", "lc-sign lc-t-" + tone, SIGN[tone]);
    node.setAttribute("role", "img");
    node.setAttribute("aria-label", GRADE[tone]);
    return node;
  };
  /* The verdict on mark m; words: {g, h, a, none, pending} in place of the usual, those that
     differ; more: after the grade. */
  F.verdict = function (parent, m, words, more) {
    var tone = C.tone(m), p = C.el(parent, "p", "lc-outcome"), none = !m.text && !m.own;
    p.setAttribute("aria-live", "polite");
    C.el(p, "b", "lc-t-" + tone, SIGN[tone] + " " + (m.pending ? words && words.pending || "Heard" : none ? words && words.none || "No answer" :
      tone === "o" ? (m.expired && !m.text ? "Time is up. If you said it, tick what it did" : "Compare, then tick what yours does") :
        words && words[tone] || {g: "Good answer", h: "Nearly there", a: "Not yet"}[tone]));
    var ticks = m.ticks || [];
    C.el(p, "small", "", m.pending ? "Your teacher is reading it" : tone === "o" ? "" : GRADE[tone] +
      (more ? " \u00b7 " + more : ticks.length && !none ? " \u00b7 " + met(ticks) + " of " + ticks.length : ""));
  };
  /* What the learner said, in quotes, or wrote (as it stands, line by line). */
  F.mine = function (parent, m, wrote) {
    if (m.text) C.el(parent, "p", "lc-mine" + (wrote ? " lc-lines" : ""), wrote ? m.text : "\u201c" + m.text + "\u201d");
    else if (m.own && !m.expired) F.small(parent, "You said it aloud.");
  };
  /* The checks of idea i, each a tick the learner may change, on either side. */
  F.checks = function (parent, i, lesson) {
    var idea = lesson.ideas[i], m = lesson.mark(i), box = C.el(parent, "div", "lc-checks");
    var set = (m.ticks || []).length > 0, ticks = idea.checks.map(function (_, k) { return !!(m.ticks || [])[k]; });
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", "What the answer does: press one to change it");
    idea.checks.forEach(function (check, k) {
      var b = C.button(box, "lc-check" + (ticks[k] ? " lc-met" : ""), "", function () {
        lesson.tick(i, ticks.map(function (on, at) { return at === k ? !on : on; }));
      });
      C.el(b, "span", "lc-sign lc-t-" + (ticks[k] ? "g" : set ? "a" : "o"), ticks[k] ? SIGN.g : set ? SIGN.a : SIGN.o);
      b.appendChild(document.createTextNode(check));
      b.setAttribute("aria-pressed", String(ticks[k]));
    });
  };
  /* Why the learner is to tick answer m, by what is missing; "": they are not. */
  F.why = function (lesson, m) {
    if (!m || !m.own || (m.ticks || []).length) return "";
    if (!lesson.omnia()) return "Tick each thing your answer does.";
    if (!lesson.teacher()) {
      return "Tick each thing your answer does. A teacher\u2019s note does it for you once Omnia has an AI model: Tools \u2192 Omnia \u2192 AI settings.";
    }
    if (m.note && m.note.error) return m.note.fix ? "The ticks are yours this time." : "No note this time. Tick it yourself.";
    return m.text ? "Tick each thing your answer does." : lesson.voice() ? "The microphone heard no words, so tick it yourself." :
      "Nobody heard it, so tick it yourself. With Voice on, your teacher hears it.";
  };
  /* The teacher's note on m: what was good, the one thing to fix, the learner's answer said
     better. more: attempt, with no answer, what to say next time; brief: what to change alone. */
  F.note = function (parent, m, lesson, more) {
    var note = m.note || {}, rows = [["Good", !more.brief && note.good], ["Fix", note.fix], ["Better", note.better]];
    if (!m.text && !m.own) rows = [["Try", more.attempt]];
    rows = rows.filter(function (row) { return row[1]; });
    if (rows.length) {
      var list = C.el(parent, "dl", "lc-note");
      rows.forEach(function (row) {
        C.el(list, "dt", "", row[0]);
        F.rich(C.el(list, "dd", row[0] === "Better" ? "lc-better" : ""), row[1]);
        if (row[0] === "Fix") (note.more || []).forEach(function (words) { F.rich(C.el(list, "dd", "lc-more"), words); });
      });
    }
    var why = m.pending ? "The note comes in a few seconds. Read the model answer meanwhile." : more.brief ? "" : F.why(lesson, m);
    if (why) F.small(parent, why);
  };
  /* The whole lesson looked at before its end: what is still open is not shown, and the way back. */
  F.halfway = function (parent, lesson, words) {
    var top = C.el(parent, "div", "lc-pairs");
    F.small(top, words || "What you have not answered yet stays hidden.");
    C.button(top, "lc-fullb", "Back", function () {
      lesson.open(Math.max(0, lesson.ideas.findIndex(function (_, i) { return !lesson.done(i); })));
    });
  };
  /* The whole lesson, answer by answer: a row of two, the learner's side and the better one. */
  F.pair = function (parent, first, second) {
    var row = C.el(parent, "div", "lc-pairs");
    first(C.el(row, "div"));
    second(C.el(row, "div"));
  };
  /* There, under the learner's own words on idea i: what they do, ticked, and what to change in
     them. hints: {} for each drawing: why the learner is to tick is said once. */
  F.under = function (parent, i, lesson, hints) {
    var m = lesson.mark(i);
    if (!m || !m.free || !m.text && !m.own) return;
    if (!(m.ticks || []).length && !m.pending) {
      F.small(parent, hints.said ? "Tick this one too." : F.why(lesson, m));
      hints.said = true;
    }
    if (!m.pending) F.checks(parent, i, lesson);
    F.note(parent, m, lesson, {brief: true});
  };
  /* A strong answer, its key phrases marked, and why it is better; hear: plays it. */
  F.model = function (parent, label, text, why, hear) {
    var box = C.el(parent, "div", "lc-model"), head = C.el(box, "p", "lc-label", label + " ");
    if (hear) C.button(head, "lc-hear", "\u25b6 Hear it", hear).setAttribute("data-aud", "model");
    F.rich(C.el(box, "p", "lc-strong"), text);
    if (why) F.small(box, "Why it is better: " + why);
  };
  /* The words of key that were said, the others marked as lost. */
  F.words = function (parent, key, said) {
    var p = C.el(parent, "p", "lc-strong");
    C.compare(key, said).words.forEach(function (w) {
      C.el(p, "span", w.got ? "lc-got" : "lc-lost", w.text);
      if (!/-$/.test(w.text)) p.appendChild(document.createTextNode(" "));
    });
  };
  /* The microphone and how long the answer is: goal [from, to] seconds is a good length (none: it
     has no length to keep to). */
  function live(parent, goal) {
    var row = C.el(parent, "div", "lc-live"), mic = C.el(row, "span", "lc-micro"), side = C.el(row, "div", "lc-meter");
    mic.innerHTML = MIC;
    var head = C.el(side, "div", "lc-meter-head"), word = C.el(head, "span"), time = C.el(head, "span");
    var track = goal ? C.el(side, "div", "lc-length") : null, top = goal ? goal[1] * 1.35 : 0, bar = null;
    word.setAttribute("aria-live", "polite");
    if (goal) {
      var good = C.el(track, "s");
      bar = C.el(track, "i");
      good.style.left = goal[0] / top * 100 + "%";
      good.style.width = (goal[1] - goal[0]) / top * 100 + "%";
    }
    return {row: row, mic: mic, show: function (now, secs) {
      word.textContent = now.checking ? "Checking" : !now.speaking ? "Listening. Take a moment, then speak" :
        !goal ? "Listening" : secs < goal[0] ? "Listening. Say a little more" : secs <= goal[1] ? "Listening. Good length" :
          "Listening. Bring it to an end";
      time.textContent = F.clock(secs);
      if (bar) bar.style.width = Math.min(100, secs / top * 100) + "%";
    }};
  }
  /* The clock of an answer starts with its first word (now.speaking) and stops with its last.
     The learner's turn in parent: the box to type in (or, with none, words that say to speak) with
     Check beside it, and in its place the microphone while it hears. Returns turn(now), which
     LessonCard's drawing is told at every change. o: {typed, goal, prompt}, and for an answer that is
     written hint, what an empty box says, and start, the words it opens with. */
  F.turn = function (parent, lesson, o) {
    var box = C.el(parent, "div", "lc-turn"), row, prompt = null;
    if (o.typed) {
      row = lesson.box(box, o.hint || "Type your answer, or say it aloud and press Check", true, o.start);
    } else {
      row = C.el(box, "div", "lc-ask");
      prompt = C.el(row, "b", "lc-prompt");
      C.button(row, "lc-go", "Check", lesson.press);
    }
    var meter = live(box, o.goal), tip = F.small(box, "", "lc-tip"), from = 0, secs = 0, spoke = false, now = {}, heard = false;
    var typed = o.typed ? box.querySelector(".lc-field") : null, go = box.querySelector(".lc-go");
    function tick() {
      if (!box.isConnected || !(now.hearing || now.speaking || now.checking)) return;
      show();
      setTimeout(tick, 250);
    }
    function show() {
      if (now.speaking) secs = (Date.now() - from) / 1000;
      else if (!now.checking) secs = 0;
      meter.show(now, secs);
    }
    /* Check does nothing before the question is over, unless something is typed. */
    function ready() { go.disabled = !now.asked && !(typed && C.clean(typed.value)); }
    if (typed) typed.addEventListener("input", ready);
    return function (next) {
      var was = now.hearing || now.speaking || now.checking, on = next.hearing || next.speaking || next.checking;
      now = next;
      if (now.speaking && !spoke) from = Date.now();
      spoke = !!now.speaking;
      heard = heard || on;
      box.classList.toggle("lc-hears", !!on);
      meter.mic.classList.toggle("lc-on", !!on && !now.checking);
      if (prompt) prompt.textContent = now.playing || !now.asked ? "Listen first" : o.prompt;
      ready();
      tip.textContent = on || !now.asked || !now.voice || !heard ? "" :
        "The microphone is closed. " + (o.hint || lesson.written ? "Type your answer." : o.typed ? "Type your answer, or say it aloud and press Check." : "Say it aloud, then press Check.");
      if (on && !was) tick();
      else if (on) show();
    };
  };
  /* Under the box of an answer in one's own words (LessonCard's boxed): that it was said aloud with
     nobody listening, or that it is not known. A guess teaches nothing: not knowing is an answer
     too. Returns what turn(now) is told: with Voice on it is heard, so nobody has to say so. */
  F.instead = function (parent, lesson) {
    var row = C.el(parent, "div", "lc-instead"), aloud = C.button(row, "lc-unsure", "I said it aloud", function () {
      /* Words in the box are the answer: they are never thrown away for it. */
      if (lesson.begun(lesson.index())) lesson.press();
      else lesson.aloud();
    });
    F.unsure(row, lesson);
    return function (now) { aloud.classList.toggle("lc-hide", now.voice); };
  };
  /* key: its key is shown; with a box on screen a 0 is typed there. */
  F.unsure = function (parent, lesson, key) {
    var b = C.button(parent, "lc-unsure", "", function () { lesson.pick(null); });
    if (key) C.el(b, "kbd", "", key);
    C.el(b, "span", "", "I don\u2019t know");
  };
  /* The score line: the result first, then how many answers came to what. names(i) is what
     idea i is called, what the results are of. As Omnia grades the card: the lowest one decides,
     one not answered is Again beside any other, and one not ticked leaves it to the learner while
     none is Again: it may be the lowest. Graded another way (lesson.result().by), Omnia says the
     grade, and one not ticked always leaves it to the learner. */
  F.score = function (parent, lesson, names, what) {
    var marks = lesson.ideas.map(function (_, i) { return lesson.mark(i); }), read = marks.some(function (m) { return m && m.pending; });
    var tones = marks.map(C.tone);
    function count(tone) { return tones.filter(function (t) { return t === tone; }).length; }
    var some = count("g") + count("h") + count("a"), graded = !lesson.omnia() || marks.some(function (m) { return m && m.grade; });
    var low = count("a") || count("") && some ? "a" : count("o") ? "o" : count("h") ? "h" : "g";
    var told = lesson.result(), other = {average: "The average of the " + what + "s", share: "The share of " + what + "s right"}[told.by];
    if (other) low = count("o") ? "o" : "";
    C.el(parent, "b", "", low === "o" ? "Not graded yet:" : (other ? told.grade || "Not graded" : GRADE[low]) + ":");
    C.el(parent, "span", "", [["a", "not yet"], ["h", "nearly there"], ["o", read ? "with your teacher" : "to tick"], ["", "not answered"], ["g", "good"]].map(function (pair) {
      var those = tones.map(function (t, i) { return t === pair[0] ? names(i) : ""; }).filter(Boolean);
      return !those.length ? "" : those.length + " " + pair[1] +
        (pair[0] === "g" || those.length === tones.length ? "" : " (" + those.join(", ") + ")");
    }).filter(Boolean).join(" \u00b7 "));
    C.el(parent, "small", "", low === "o" ? read ? "The note is on its way" : "Tick " + (count("o") > 1 ? "them" : "it") + ", or press a button yourself" :
      !C.live() ? "Press " + GRADE[low] : !graded || other && !told.grade ? "You press the button" : other ? other + " grades the card" : tones.length > 1 ? "The lowest " + what + " grades the card" : "");
  };
  return F;
})();
/* lesson-free:end */
/* lesson-study:begin */
/* What is read over a lesson card: how to study this exercise, behind the small (i) beside the
   title, and whatever else a card opens large (a figure). Written in
   docs/samples/shared/lesson/study/study.js: edit it there. The words of the (i) are the
   template's own, in a hidden element #lc-how: sections of a heading (h2) and a short list. While
   something is open nothing plays, is timed or listens (LessonCard's reading), and Esc, Enter, a
   tap beside it or its button closes it, and only it: the learner goes on typing where they were.
   A button that opens something has the class lc-opener. */
window.LessonStudy = (function () {
  var C = window.LessonCard, S = {};
  /* Open over the card what fill(box) draws; label: what it is; cls: a look of its own; closed():
     told once it is shut. False: something is open already. */
  S.show = function (lesson, root, label, cls, fill, closed) {
    if (!lesson || lesson.over) return false;
    var veil = C.el(root, "div", "lc-veil"), box = C.el(veil, "div", "lc-how" + (cls ? " " + cls : ""));
    function shut() {
      if (!veil) return;
      root.removeChild(veil);
      veil = null;
      lesson.over = null;
      if (closed) closed();
      lesson.reading(false);
      lesson.refocus();
    }
    veil.addEventListener("click", function (ev) { if (ev.target === veil) shut(); });
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", label);
    fill(C.el(box, "div", "lc-how-words"));
    var close = C.button(box, "lc-go", "Close", shut);
    lesson.over = shut;
    lesson.reading(true);
    close.focus({preventScroll: true});
    return true;
  };
  S.attach = function (lesson, root) {
    var words = document.getElementById("lc-how"), title = root.querySelector("h1"), says = "How to study this";
    if (!words || !title || !lesson) return;
    var button = C.button(title, "lc-info lc-opener", "i", function () {
      var open = S.show(lesson, root, says, "", function (box) { box.innerHTML = words.innerHTML; },
        function () { button.setAttribute("aria-expanded", "false"); });
      if (open) button.setAttribute("aria-expanded", "true");
    });
    button.setAttribute("aria-label", says);
    button.title = says;
    button.setAttribute("aria-expanded", "false");
  };
  return S;
})();
/* lesson-study:end */
/* lesson-figure:begin */
/* A figure, or code, on a lesson card: as wide as its place, and large over the card when it is
   pressed (Esc closes only that). Written in docs/samples/shared/lesson/figure/figure.js: edit it
   there; it comes after LessonStudy, which opens things over the card, and before the skill's own
   drawing. o: root, lesson(). */
window.LessonFigure = (function () {
  var C = window.LessonCard;
  /* Its own size, in its own units: small letters need the room the figure was drawn in. */
  function drawn(picture) {
    var box = String(picture.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
    return box.length === 4 && box[2] > 0 ? [box[2], box[3]] : [picture.naturalWidth || 0, picture.naturalHeight || 0];
  }
  /* Large: all of it at once where it can be read so, else scrolled to. A drawing is never smaller
     than a quarter over its own size; a picture file is made for a sharp screen, so two thirds of
     its own is enough. */
  function large(box) {
    box.querySelectorAll("svg, img").forEach(function (picture) {
      var size = drawn(picture);
      if (!size[0] || !size[1]) return;
      var fits = Math.min((box.clientWidth - 40) / size[0], (window.innerHeight - 170) / size[1]);
      picture.style.width = Math.round(size[0] * Math.max(picture.tagName.toLowerCase() === "svg" ? 1.25 : 0.65, Math.min(fits, 2))) + "px";
    });
  }
  return {
    /* The note's pictures in parent: those of node (a field that holds some) which the text says,
       by their place there ("1, 2"). o as of()'s; cls: a class for each; above(parent): what
       stands over one. */
    pictures: function (parent, node, says, o) {
      var all = node ? node.querySelectorAll("img, svg") : [];
      (String(says || "").match(/\d+/g) || []).map(Number).forEach(function (n) {
        var one = all[n - 1];
        if (!one) {
          C.el(parent, "p", "lc-small", "Figure " + n + " is not in the Figures field.");
          return;
        }
        if (o.above) o.above(parent);
        var box = C.el(parent, "div", "lc-figure" + (o.cls ? " " + o.cls : ""));
        if (one.tagName.toLowerCase() === "svg") box.innerHTML = one.outerHTML;
        else {
          var img = C.el(box, "img");
          ["src", "alt"].forEach(function (name) { img.setAttribute(name, one.getAttribute(name) || ""); });
        }
        window.LessonFigure.of(box, o);
      });
    },
    /* node (what holds the note's figure, or null) ready to stand on the card. */
    of: function (node, o) {
      if (!node) return null;
      var figure = node.innerHTML;
      function open() {
        window.LessonStudy.show(o.lesson(), o.root, "The figure, larger", "lc-large", function (box) {
          C.el(box, "div", "lc-figure").innerHTML = figure;
          setTimeout(function () { large(box); }, 0);
        });
      }
      node.classList.add("tappable");
      node.addEventListener("click", open);
      C.button(node, "lc-larger lc-opener", "Larger", open);
      return node;
    },
    /* pre (code already on the card): with lines longer than its place, a button under it opens
       all of it, its long lines wrapped. */
    code: function (pre, o) {
      var button = C.button(pre.parentNode, "lc-larger lc-opener lc-hide", "Larger", function () {
        window.LessonStudy.show(o.lesson(), o.root, "The code, larger", "lc-large", function (box) {
          C.el(box, "pre", pre.className).innerHTML = pre.innerHTML;
        });
      });
      setTimeout(function () { button.classList.toggle("lc-hide", !(pre.scrollWidth > pre.clientWidth + 2)); }, 0);
      return button;
    }
  };
})();
/* lesson-figure:end */
/* lesson-quiz:begin */
/* A quiz lesson on the code board: a round of questions of one lesson, asked in order.
   Written in docs/samples/shared/lesson/quiz/quiz.js: edit it there. It uses the player
   (IELTSAudio), LessonCard, LessonDesk, LessonFree, LessonStudy and LessonFigure, which come before it.
   The teacher opens the round, a short silence follows, then the first question. What each
   answered question taught stays on the left. Fields (elements lq-d-<name>): Opening: sentences,
   a || b, with one clip each in Opening audio; Figures: pictures, named by their place; Ideas:
     before: what an earlier round taught (above the first question, any number)
     linked: yes, there too, when each question uses the one before it: the card then says so
     ## label | question          then code between two lines of ```, and
     step: label | text           a worked step, any number; "?" for its text: left out
     figure: 1    after: 2        pictures of the question, of the answer ("1, 2": both)
     why: ...    recap: ...       why the answer is right; what to keep of it, one line
   and how it is answered, one of:
     * the right option    - another one    because: why that one is right, or wrong (under it)
     answer: about 8 GB    value: 8    near: 5% or 0.5    also: 8.0 || eight    one value, typed
     1. first line    2. second line                                            lines to order
     say: a full answer    check: a fact it states (one a line, at most 8)      an open question
   A line may hold <b>, <i>, <sub>, <sup>, `code` and \( maths \); \u21b5 is a new line in code. */
window.QuizLesson = (function () {
  var C = window.LessonCard, D = window.LessonDesk, F = window.LessonFree, L = window.LessonFigure, A = window.IELTSAudio, Q = {};
  var LINE = /^(before|linked|step|figure|after|why|recap|because|answer|value|near|also|say|check):\s*(.*)$/;
  var MANY = /^(before|step|check)$/, NUMBERS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"];

  function node(name) { return document.getElementById("lq-d-" + name); }
  function raw(name) { return node(name) ? C.clean(node(name).textContent.replace(/\u00a0/g, " ")) : ""; }
  /* The words of a line's HTML. */
  function plain(html) {
    var box = document.createElement("div");
    box.innerHTML = html;
    return C.clean(box.textContent.replace(/\u00a0/g, " ").replace(/`/g, "").replace(/\u21b5/g, " "));
  }
  /* A line's HTML in parent, `code` as code. */
  function rich(parent, html) {
    parent.innerHTML = html.replace(/`([^`]+)`/g, function (_, code) {
      return "<code>" + code.replace(/ ?\u21b5/g, "\n") + "</code>";
    }).replace(/\s*\u21b5\s*/g, "<br>");
    return parent;
  }
  var setting = Promise.resolve();
  /* Maths drawn after the card was: Anki sets only what is there when the card is shown. */
  function maths(box) {
    var M = window.MathJax;
    if (!M || !M.typesetPromise || !/\\[(\[]/.test(box.textContent)) return;
    setting = setting.then(function () { return M.typesetPromise([box]); }).catch(function () { /* left as text */ });
  }

  /* The lines of the field: {text, html}, or {code} for what stands between two ```. */
  function rows(box) {
    var code = null, found = [];
    String(box ? box.innerHTML : "").replace(/<\/(div|p|li|pre)>|<br[^>]*>|<(div|p|li|pre)[^>]*>/gi, "\n").split("\n").forEach(function (line) {
      var text = plain(line);
      if (/^\s*```/.test(line.replace(/<[^>]*>|&nbsp;/g, ""))) {
        if (code) found.push({code: code.join("\n")});
        code = code ? null : [];
      } else if (code) code.push(line.replace(/&nbsp;/g, " "));
      else if (text) {
        var html = line.replace(/&nbsp;/g, " ").trim();
        /* A line that opens with a tag is read by its words where its first sign matters. */
        found.push({text: text, html: /^</.test(html) && /^(##|[*-] |\d+[.)] |[a-z]+: )/.test(text) ?
          text.replace(/&/g, "&amp;").replace(/</g, "&lt;") : html});
      }
    });
    if (code) found.push({code: code.join("\n")});
    return found;
  }
  function places(text) {
    return (String(text || "").match(/\d+/g) || []).map(Number);
  }
  /* A value as it is written: {n, percent}, or null. Units and thousands are read over; a comma is
     a decimal point (0,25), or parts thousands (1,000); a fraction is 1/4 or Fraction(1, 4). */
  function value(text) {
    var s = C.clean(text).toLowerCase().replace(/\u2212/g, "-").replace(/^[\u2248~=$\u20ac\u00a3 ]+/, "");
    var two = /^([-+]?[\d.]+)\s*\/\s*([\d.]+)$/.exec(s) || /^fraction\(\s*([-+]?\d+)\s*,\s*(\d+)\s*\)$/.exec(s);
    if (two) return Number(two[2]) ? {n: two[1] / two[2]} : null;
    s = s.replace(/^([-+]?[1-9]\d{0,2})((?:,\d{3})+)(?!\d)/, function (_, first, rest) { return first + rest.replace(/,/g, ""); })
      .replace(/^([-+]?\d*),(?=\d)/, "$1.");
    var one = /^([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)\s*(%?)\D*$/.exec(s);
    return one ? {n: parseFloat(one[1]), percent: !!one[2]} : null;
  }
  function squash(text) { return C.fold(text).replace(/ /g, ""); }

  /* The round as the note holds it: {questions, before, problems}. */
  Q.read = function () {
    var now = null, before = [], linked = false, problems = [], questions = [];
    rows(node("ideas")).forEach(function (row) {
      var head = row.text && /^##\s*([^|]*)(?:\|\s*(.*))?$/.exec(row.html), pair = row.text && LINE.exec(row.html);
      var option = row.text && /^([*-])\s+(.*)$/.exec(row.html), line = row.text && /^\d+[.)]\s+(.*)$/.exec(row.html);
      if (head) {
        now = {label: plain(head[1]), html: head[2] || head[1], code: [], options: [], lines: [], step: [], check: []};
        questions.push(now);
      } else if (pair && pair[1] === "before") before.push(pair[2]);
      else if (pair && pair[1] === "linked") linked = /^yes/i.test(pair[2]);
      else if (!now) problems.push("Ideas: \u201c" + (row.text || "code").slice(0, 40) + "\u201d stands before the first ##");
      else if (row.code !== undefined) now.code.push(row.code);
      else if (pair && pair[1] === "because") (now.options[now.options.length - 1] || {}).because = pair[2];
      else if (pair && MANY.test(pair[1])) now[pair[1]].push(pair[2]);
      else if (pair) now[pair[1]] = pair[2];
      else if (option) now.options.push({html: option[2], text: plain(option[2]), right: option[1] === "*"});
      else if (line) now.lines.push(line[1]);
      else now.html += " " + row.html;
    });
    questions.forEach(function (q, i) {
      function wrong(what) { problems.push("\u201c" + (q.label || i + 1) + "\u201d " + what); }
      q.label = q.label || String(i + 1);
      q.question = plain(q.html);
      if (/^(true|false)$/i.test(q.answer || "") && !q.options.length) {
        q.options = ["True", "False"].map(function (word) {
          return {html: word, text: word, right: word.toLowerCase() === q.answer.toLowerCase(), stays: true};
        });
      }
      if (q.options.length) {
        q.kind = "choice";
        var texts = q.options.map(function (one) { return C.fold(one.text); });
        if (q.options.filter(function (one) { return one.right; }).length !== 1) wrong("needs one right option, marked *");
        if (texts.some(function (text, k) { return texts.indexOf(text) !== k; })) wrong("has two options that read the same");
      } else if (q.lines.length > 1) q.kind = "order";
      else if (q.check.length) {
        q.kind = "open";
        if (!q.say) wrong("has no say: line, a full answer");
      } else if (q.answer) {
        var key = value(q.value || plain(q.answer));
        q.kind = key ? "number" : "text";
        q.key = key ? key.n : null;
        q.near = !key || !q.near ? 0 : /%/.test(q.near) ? Math.abs(key.n) * parseFloat(q.near) / 100 : parseFloat(q.near) || 0;
      } else wrong("has nothing to answer: options, answer:, lines or check:");
    });
    if (!questions.length) problems.push("No questions in Ideas: each starts with ## label | question");
    [["title", "Title", "what this lesson is"], ["context", "Context", "the situation"], ["opening", "Opening", "what the teacher says first"]].forEach(function (one) {
      if (!raw(one[0])) problems.push("The " + one[1] + " field is empty: " + one[2]);
    });
    return {questions: questions.filter(function (q) { return q.kind; }).slice(0, 20), before: before, linked: linked, problems: problems};
  };

  /* Code with the number of each line at its left, when the question's words speak of a line
     ("line 7"). Counted from 1, or from where the code's own comments (# line 7) say; none at all
     where the numbers would not be the ones meant. */
  function numbered(code, words) {
    var spoken = (words.match(/\blines?\s+\d+/gi) || []).map(function (one) { return Number(/\d+/.exec(one)[0]); });
    var lines = code.split("\n"), first = null, open = [];
    lines.forEach(function (line, k) {
      var own = /(?:#|\/\/|--)\s*line\s+(\d+)\b/i.exec(line.replace(/<[^>]*>/g, ""));
      if (own) first = first === null || first === own[1] - k ? own[1] - k : NaN;
    });
    if (first === null) first = 1;
    var last = first + lines.length - 1;
    if (!spoken.length || !(first > 0) || spoken.some(function (n) { return n < first || n > last; })) return code;
    return '<span class="lc-numbered">' + lines.map(function (line, k) {
      /* A colour that runs over the end of a line is closed there, and goes on in the next. */
      var before = open.join("");
      (line.match(/<[^>]*>/g) || []).forEach(function (tag) { if (/^<\//.test(tag)) open.pop(); else if (!/\/>$/.test(tag)) open.push(tag); });
      var after = open.slice().reverse().map(function (tag) { return "</" + /^<([a-z0-9]+)/i.exec(tag)[1] + ">"; }).join("");
      return '<span class="lc-code-line" data-n="' + (first + k) + '">' + before + line + after + (k < lines.length - 1 ? "\n" : "") + "</span>";
    }).join("") + "</span>";
  }

  /* A number of its own for text, to shuffle by. */
  function seed(text) {
    return text.split("").reduce(function (sum, c) { return (sum * 31 + c.charCodeAt(0)) % 1000003; }, 7);
  }

  /* o: card (its name) and its settings, cfg. */
  Q.start = function (o) {
    var root = document.getElementById("lc");
    if (!root || !C || !D || !F || !L || !A) return null;
    var cfg = o.cfg, round = Q.read(), questions = round.questions, problems = round.problems;
    var card = window.omniaCard && window.omniaCard.card_id ? window.omniaCard : null;
    var whose = card ? "card:" + card.card_id : "note:" + raw("id");
    /* The options in another order at each review, and the same on both sides of one. */
    questions.forEach(function (q, i) {
      var all = q.options.length ? q.options : q.lines.map(function (_, k) { return k; });
      var by = seed(whose + ":" + (card && card.reps || 0) + ":" + i);
      q.shown = q.options[0] && q.options[0].stays ? all : C.shuffled(all, by);
      if (q.kind === "order" && q.shown.every(function (k, at) { return k === at; })) q.shown.push(q.shown.shift());
    });
    var opening = {lines: C.parts(raw("opening")), clips: A.clips("opening")};
    if (opening.lines.length && opening.clips.length !== opening.lines.length) {
      problems.push(opening.clips.length ? "Opening audio has not one clip for each sentence: clear it and generate it again" :
        "No audio yet (Opening audio): make it with Smart Notes");
      opening.clips = [];
    }
    problems.forEach(function (text) { C.el(root.querySelector(".lc-problems"), "p", "", text); });
    if (!questions.length) return null;
    heading();
    var lesson = null, turn = null, left = null, large = {root: root, lesson: function () { return lesson; }};
    var path = C.el(root.querySelector(".lc-hero"), "ol", "lc-path");
    path.setAttribute("aria-label", "Your way through the round");

    /* A lesson's name as it stands in a sentence: up to its colon, its first The small. */
    function subject(name) {
      return name.replace(/:\s.*$/, "").replace(/[:.\s]+$/, "").replace(/^(The|An?) /, function (word) { return word.toLowerCase(); });
    }
    /* Which lesson and round this is, and what is asked, in the card's own words. */
    function heading() {
      var kind = document.getElementById("lc-kind"), number = /^0*(\d+)\b[.: ]*(.*)$/.exec(raw("module")), where = /(\d+)\D+(\d+)/.exec(raw("round"));
      if (number || raw("module")) kind.textContent += " \u00b7 " + (number ? "Lesson " + number[1] : raw("module"));
      if (where && where[2] > 1) kind.textContent += " \u00b7 Round " + where[1] + " of " + where[2];
      var n = questions.length, long = questions.reduce(function (sum, q) {
        return sum + ({choice: 35, text: 45, number: 60, order: 50, open: 90})[q.kind] + (q.code.length ? 20 : 0);
      }, 20), minutes = Math.max(1, Math.round(long / 60));
      document.getElementById("lc-task").textContent = (NUMBERS[n] || n) + (n > 1 ? " questions" : " question") +
        (n > 1 && round.linked ? ", each built on the last." : number && number[2] ? " about " + subject(number[2]) + "." : ".") +
        " About " + minutes + (minutes > 1 ? " minutes." : " minute.");
    }
    /* All that the learner sees of a question, in words: its code, its steps, what its pictures show. */
    function asked(q) {
      return [q.question].concat(q.code.map(function (code) { return plain(code.replace(/\n/g, " \u21b5 ")); }),
        q.step.map(function (step, k) { return "Step " + (k + 1) + ": " + plain(step.replace(/\s*\|\s*/, ": ")); }),
        places(q.figure).map(function (n) {
          return "Picture: " + ((drawings()[n - 1] || {getAttribute: function () { return ""; }}).getAttribute("alt") || "not described");
        })).join("\n");
    }
    function drawings() { return node("figures") ? node("figures").querySelectorAll("img, svg") : []; }
    var ideas = questions.map(function (q) {
      var idea = {label: q.label, question: asked(q), context: raw("title") + ". " + q.question, role: "Learning Quiz: " + raw("track")};
      if (q.kind === "choice") {
        idea.options = q.shown.map(function (one) { return one.text; });
        idea.answer = (q.options.filter(function (one) { return one.right; })[0] || {}).text || "";
      } else if (q.kind === "order") {
        idea.kind = "order";
        idea.lines = q.shown.map(function (k) { return plain(q.lines[k]); });
        idea.answer = q.lines.map(function (_, k) { return q.shown.indexOf(k) + 1; }).join(" ");
      } else if (q.kind === "open") {
        idea.free = idea.facts = true;
        idea.checks = q.check.map(plain).slice(0, 8);
        idea.full = plain(q.say || "");
      } else {
        idea.answer = q.kind === "number" ? String(q.key) : plain(q.answer);
        idea.accepts = C.parts(plain(q.also || "")).concat(q.kind === "number" ? [plain(q.answer)] : []);
        if (q.kind === "number") {
          idea.kind = "number";
          idea.near = q.near;
        }
      }
      return idea;
    });
    function judge(idea, text) {
      if (idea.kind === "order") return text === idea.answer;
      if ([idea.answer].concat(idea.accepts || []).some(function (form) { return squash(form) === squash(text); })) return !!text;
      var said = idea.kind === "number" ? value(text) : null, key = Number(idea.answer);
      function near(n) { return Math.abs(n - key) <= Math.max(idea.near, 1e-9 * Math.max(Math.abs(n), Math.abs(key))); }
      return !!said && (near(said.n) || !!said.percent && near(said.n / 100));
    }

    /* --- the board at the left: what was learned -------------------------------------------- */
    function board(title) {
      C.clear(left);
      if (round.before.length) {
        C.el(left, "p", "lc-label", "From the rounds before");
        var old = C.el(left, "ul", "lc-before");
        round.before.forEach(function (line) { rich(C.el(old, "li"), line); });
      }
      C.el(left, "p", "lc-label", title);
      var list = C.el(left, "ol", "lc-known"), begun = root.classList.contains("lc-begun");
      questions.forEach(function (q, i) {
        var m = lesson.mark(i), done = lesson.done(i) && begun, here = begun && i === lesson.index();
        var row = C.el(list, "li", here ? "lc-now" : done ? "" : "lc-wait");
        if (here) row.setAttribute("aria-current", "step");
        if (!done) {
          row.textContent = q.label;
          return;
        }
        var b = C.button(row, "lc-row", "", function () { lesson.open(i); });
        F.sign(b, m ? C.tone(m) : "a");
        C.el(b, "b", "", q.label);
        if (q.recap) rich(C.el(b, "span", "lc-brief"), q.recap);
        lesson.hint(b, function (box) {
          rich(C.el(box, "p"), q.html);
          answer(C.el(box, "div"), q);
        });
      });
      C.button(left, "lc-fullb", "Full lesson", lesson.whole);
      steps();
      maths(left);
    }
    /* The way through the round, on the board at the top. */
    function steps() {
      C.clear(path);
      questions.forEach(function (_, i) {
        var m = lesson.mark(i), tone = m ? C.tone(m) : "", begun = root.classList.contains("lc-begun");
        var step = C.el(path, "li", tone ? "lc-t-" + tone : begun && i === lesson.index() && !lesson.ended() ? "lc-now" : "");
        if (m) F.sign(step, tone);
        else step.textContent = String(i + 1);
      });
    }

    /* --- the question ---------------------------------------------------------------------- */
    function pictures(parent, which) {
      L.pictures(parent, node("figures"), which, large);
    }
    function prompt(side, i, q) {
      C.el(side, "p", "lc-label", "Question " + (i + 1) + " of " + questions.length + (lesson.done(i) ? " \u00b7 " + q.label : ""));
      rich(C.el(side, "p", "lc-question" + (q.question.length > 160 ? " lc-long-q" : "")), q.html);
      given(side, q);
    }
    /* What the question is asked about: its code, its worked steps, its pictures. */
    function given(side, q) {
      var words = plain([q.html, q.why, q.say, q.answer].concat(q.check, q.step, q.options.map(function (one) { return one.html + " " + (one.because || ""); })).join(" "));
      q.code.forEach(function (code) {
        var pre = C.el(side, "pre", "lc-code");
        pre.innerHTML = numbered(code, words);
        L.code(pre, large);
      });
      if (q.step.length) {
        var list = C.el(side, "ol", "lc-worked");
        q.step.forEach(function (step) {
          var part = /^([^|]*)\|\s*(.*)$/.exec(step), row = C.el(list, "li");
          if (part) rich(C.el(row, "b"), part[1]);
          var text = part ? part[2] : step;
          if (text.trim() === "?") C.el(row, "span", "lc-gap", "?");
          else rich(C.el(row, "span"), text);
        });
      }
      pictures(side, q.figure);
    }
    function options(side, i, q, m) {
      var box = C.el(side, "div", "lc-options");
      q.shown.forEach(function (one, k) {
        var picked = m && m.option === k, b = C.button(box, "lc-option" + (!m ? "" : one.right ? " lc-right" : picked ? " lc-wrong" : " lc-rest"), "",
          function () { if (!m) lesson.pick(k); });
        if (m) b.disabled = true;
        if (m && (one.right || picked)) F.sign(b, one.right ? "g" : "a");
        else C.el(b, "kbd", "", String(k + 1));
        var words = C.el(b, "span");
        rich(C.el(words, "span"), one.html);
        if (m && one.because) rich(C.el(words, "small"), one.because);
      });
      if (!m) F.unsure(box, lesson, "0");
    }
    /* What the learner did beside a wrong pick, for the whole lesson: why it is not right. */
    function reason(parent, q, m) {
      var one = q.kind === "choice" && !m.right ? q.shown[m.option] : null;
      if (one && one.because) rich(F.small(parent, ""), one.because);
    }
    /* The lines tapped so far, kept with the attempt: the card may be drawn again at any moment. */
    function tapped(i, now) {
      var taps = lesson.kept.taps = lesson.kept.taps || {};
      if (now) {
        taps[i] = now;
        lesson.keep();
      }
      return taps[i] || [];
    }
    /* Lines tapped in the order they go; the last one is the answer. */
    function lines(side, i, q) {
      var box = C.el(side, "div", "lc-options"), sofar = tapped(i);
      q.shown.forEach(function (k, at) {
        var place = sofar.indexOf(at), b = C.button(box, "lc-option" + (place < 0 ? "" : " lc-tapped"), "", function () { tap(i, q, at); });
        C.el(b, "kbd", "", String(at + 1));
        rich(C.el(b, "span"), q.lines[k]);
        if (place >= 0) C.el(b, "b", "lc-nth", String(place + 1));
      });
      if (sofar.length) {
        C.button(box, "lc-unsure", "Start over", function () {
          tapped(i, []);
          lesson.redraw();
        });
      } else F.unsure(box, lesson, "0");
    }
    function tap(i, q, at) {
      var sofar = tapped(i);
      if (sofar.indexOf(at) >= 0 || at >= q.shown.length) return;
      sofar = tapped(i, sofar.concat(at));
      if (sofar.length < q.shown.length) lesson.redraw();
      else lesson.give(sofar.map(function (one) { return one + 1; }).join(" "));
    }
    function ask(side, i, q) {
      prompt(side, i, q);
      if (q.kind === "choice") options(side, i, q, null);
      else if (q.kind === "order") {
        F.small(side, "Tap the lines in the order they go, or press their numbers.");
        lines(side, i, q);
      } else if (q.kind === "open") {
        var show = F.turn(side, lesson, {typed: true, goal: cfg.GOOD_SECONDS, hint: "Type your answer"}), instead = F.instead(side, lesson);
        turn = function (state) {
          instead(state);
          show(state);
        };
        return;
      } else {
        lesson.box(side, q.kind === "number" ? "Type one value" : "Type your answer");
        F.unsure(side, lesson);
      }
      lesson.status(side);
    }

    /* --- its answer --------------------------------------------------------------------------- */
    /* The right answer of q, as short as it goes. */
    function answer(parent, q) {
      if (q.kind === "order") {
        var list = C.el(parent, "ol", "lc-ordered");
        q.lines.forEach(function (line) { rich(C.el(list, "li"), line); });
      } else rich(C.el(parent, "p", "lc-strong"), q.kind === "choice" ? q.options.filter(function (one) { return one.right; })[0].html : q.kind === "open" ? q.say || "" : q.answer);
    }
    /* What the learner answered beside it: words, or the lines in their order. */
    function mine(parent, q, m) {
      if (q.kind !== "order" || !m.text) {
        F.mine(parent, m, !m.said && q.kind !== "choice");
        return;
      }
      var list = C.el(parent, "ol", "lc-ordered lc-mine");
      places(m.text).forEach(function (at, k) {
        var row = C.el(list, "li"), line = q.shown[at - 1];
        F.sign(row, line === k ? "g" : "a");
        rich(C.el(row, "span"), q.lines[line] || "");
      });
    }
    function shown(side, i, q) {
      var m = lesson.mark(i) || {free: q.kind === "open", ticks: [], text: ""};
      prompt(side, i, q);
      if (q.kind === "choice") options(side, i, q, m);
      F.verdict(side, m, q.kind === "open" ? {g: "All that matters is there", h: "Nearly there", a: "Not yet", pending: m.said ? "Heard" : "Handed in"} :
        {g: "Right", h: "Right, but slow", a: {choice: "Not this one", order: "Not this order", text: "Not this word"}[q.kind] || "Not this value"});
      if (q.kind === "open") {
        F.mine(side, m, !m.said);
        F.checks(side, i, lesson);
        F.note(side, m, lesson, {attempt: "Say one thing you are sure of first, then add to it."});
        var model = C.el(side, "div", "lc-model");
        C.el(model, "p", "lc-label", "A full answer");
        answer(model, q);
      } else if (q.kind !== "choice") {
        if (m.text && !m.right) mine(side, q, m);
        C.el(side, "p", "lc-label", q.kind === "order" ? "The right order" : "The answer");
        answer(side, q);
      }
      if (q.why) rich(C.el(side, "p", "lc-why"), q.why);
      pictures(side, q.after);
      lesson.next(C.el(side, "div", "lc-onward"));
    }

    /* --- what is on the board --------------------------------------------------------------- */
    var desk = D.of({root: root, opening: opening, who: "Your teacher", first: "First question", pause: cfg.OPENING_PAUSE_SECONDS});
    function first(box) {
      var sides = desk.sides(box), picks = questions.every(function (q) { return q.kind === "choice"; });
      left = sides.left;
      board("What you will know at the end");
      desk.opening(sides.right, ["Read the question. Answer it in your head first.",
        picks ? "Pick an answer: click it, press its number, or say it." : "Then pick it, type it or say it, as the question asks.",
        "Read why, then go on. What you learned stays on the card."]);
    }
    function stage(box) {
      var sides = desk.sides(box), i = lesson.index(), q = questions[i];
      desk.over();
      turn = null;
      left = sides.left;
      board("What you know so far");
      if (lesson.done(i)) shown(sides.right, i, q);
      else ask(sides.right, i, q);
      maths(sides.right);
    }
    function whole(box) {
      steps();
      var hints = {};
      if (!lesson.ended()) F.halfway(box, lesson);
      F.pair(box, function (at) { C.el(at, "b", "", "The lesson"); }, function (at) { C.el(at, "p", "lc-strong", opening.lines.join(" ")); });
      questions.forEach(function (q, i) {
        var m = lesson.mark(i);
        F.pair(box, function (at) {
          if (!lesson.done(i)) {
            C.el(at, "b", "lc-small", "Question " + (i + 1) + ": " + q.label);
            return;
          }
          var b = C.button(at, "lc-row", "", function () { lesson.open(i); });
          if (m) F.sign(b, C.tone(m));
          rich(C.el(b, "b"), q.html);
          given(at, q);
          if (!m) return;
          if (m.text || m.own) mine(at, q, m);
          else F.small(at, "No answer");
          reason(at, q, m);
          F.under(at, i, lesson, hints);
        }, function (at) {
          if (!lesson.done(i)) {
            F.small(at, "Not answered yet");
            return;
          }
          C.el(at, "p", "lc-label", q.kind === "open" ? "A full answer" : q.kind === "order" ? "The right order" : "The answer");
          answer(at, q);
          if (q.why) rich(F.small(at, ""), q.why);
        });
      });
      maths(box);
    }
    function taken(draw) {
      return function (box, now) {
        lesson = now;
        desk.use(now);
        draw(box);
      };
    }
    lesson = C.start({
      root: root, id: whose + ":" + o.card, look: cfg.LOOK, inOrder: true, boxed: true, unit: "question",
      readSeconds: desk.seconds(cfg.READ_SECONDS), questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: ideas, judge: judge, given: F.given, tabs: "",
      draw: {opening: taken(first), stage: taken(stage), whole: taken(whole), soon: desk.soon,
        score: taken(function (parent) { F.score(parent, lesson, function (i) { return questions[i].label; }, "question"); }),
        aside: function () { board("What you know so far"); },
        key: function (key) {
          var i = lesson.index(), q = questions[i];
          if (key === "0" && /^(choice|order)$/.test(q.kind)) lesson.pick(null);
          else if (q.kind === "order" && /^[1-9]$/.test(key) && key <= q.shown.length) tap(i, q, key - 1);
          else return false;
          return true;
        },
        turn: function (state) {
          root.classList.toggle("lc-hearing", !!(state.hearing || state.speaking));
          if (turn) turn(state);
          var b = root.querySelector(".lc-onward .lc-wide");
          if (b && state.closing) b.textContent = "Waiting for the teacher\u2019s note";
        }},
      player: opening.clips.length ? desk.list.player(function (i) { return i ? [] : desk.items(); }) : null
    });
    A.replayWith(function () { if (!root.classList.contains("lc-begun")) lesson.replay(); });
    if (window.LessonStudy) window.LessonStudy.attach(lesson, root);
    return lesson;
  };
  return Q;
})();
/* lesson-quiz:end */
</script>
<script>
/* Lesson. A round of questions, each answered, then explained; what was learned stays on the left. */
if (window.QuizLesson) window.QuizLesson.start({card: "Lesson", cfg: CFG});
</script>
{{/Ideas}}
````

```html back
<div id="lc-back" hidden></div>
{{FrontSide}}
```

## Styling

```css
/* The Quiz and Self cards of versions 1.x, which installed copies keep: light and night mode (Anki's .nightMode / .night_mode), phone widths, and the
   Pygments token classes of highlighted code. Every class starts with lq-. */
.card {
  --lq-bg: #f3f4f7; --lq-card: #ffffff; --lq-ink: #1c1f26; --lq-ink-2: #5b6170; --lq-ink-3: #8a90a0;
  --lq-line: #e3e6ee; --lq-accent: #2f6fed; --lq-accent-ink: #ffffff; --lq-chip: #eef1f7; --lq-soft: #f7f9ff;
  --lq-code-bg: #f6f8fa; --lq-ok: #1f8a4c; --lq-ok-bg: #e8f7ee; --lq-bad: #c93636; --lq-bad-bg: #fdecec;
  --lq-warn: #a86f00; --lq-warn-bg: #fff6e0;
  --lq-bar-hire: #0b5e8a; --lq-bar-hire-bg: #e1f1fb; --lq-bar-strong: #6b2bb8; --lq-bar-strong-bg: #f1e9fe;
  --lq-shadow: 0 10px 30px rgba(20, 30, 60, .10), 0 1px 3px rgba(20, 30, 60, .06);
  --lq-k: #a626a4; --lq-nb: #0e7c86; --lq-nf: #3a5fcd; --lq-s: #3f8a3a; --lq-m: #b35c00; --lq-c: #8a8f99;
  --lq-mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
  font-family: -apple-system, "SF Pro Text", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 18px; line-height: 1.45; color: var(--lq-ink); background: var(--lq-bg);
  margin: 0; padding: 14px 10px; text-align: left;
}
.card.nightMode, .card.night_mode, .nightMode .card, .night_mode .card {
  --lq-bg: #121419; --lq-card: #1b1e26; --lq-ink: #eceff5; --lq-ink-2: #aab0bf; --lq-ink-3: #7c8291;
  --lq-line: #2a2f3b; --lq-accent: #6f9bff; --lq-accent-ink: #0f1420; --lq-chip: #262b37; --lq-soft: #202534;
  --lq-code-bg: #161a22; --lq-ok: #4ccb84; --lq-ok-bg: #163322; --lq-bad: #ff7b7b; --lq-bad-bg: #3a1d1d;
  --lq-warn: #f2b84b; --lq-warn-bg: #3a2e12;
  --lq-bar-hire: #8fd0f5; --lq-bar-hire-bg: #15303f; --lq-bar-strong: #d2b8ff; --lq-bar-strong-bg: #2f2350;
  --lq-shadow: 0 10px 30px rgba(0, 0, 0, .45), 0 1px 3px rgba(0, 0, 0, .4);
  --lq-k: #c678dd; --lq-nb: #56b6c2; --lq-nf: #61afef; --lq-s: #98c379; --lq-m: #d19a66; --lq-c: #7f848e;
}
.lq { max-width: 720px; margin: 0 auto; background: var(--lq-card); border-radius: 18px; box-shadow: var(--lq-shadow); padding: 18px 20px 14px; }
.mobile .lq { padding: 14px 12px 10px; border-radius: 14px; }
.lq-hide, .lq-data { display: none !important; }

/* chips */
.lq-top { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 12px; }
.lq-chip { font-size: 12px; font-weight: 600; letter-spacing: .02em; color: var(--lq-ink-2); background: var(--lq-chip); border-radius: 999px; padding: 3px 10px; }
.lq-fmt { color: var(--lq-accent); text-transform: uppercase; }
.lq-verify { color: var(--lq-bad); background: var(--lq-bad-bg); }
.lq-spacer { flex: 1; }
/* the hiring bar, from a bar:: tag: text on its tint, AA in both modes */
.lq-bar { display: inline-flex; align-items: center; gap: 6px; text-transform: uppercase; color: var(--lq-bar-hire); background: var(--lq-bar-hire-bg); animation: lq-bar-in 220ms cubic-bezier(.2, .7, .3, 1) both; }
.lq-bar::before { content: ""; flex: none; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.lq-bar.lq-bar-strong-hire { color: var(--lq-bar-strong); background: var(--lq-bar-strong-bg); }
.lq-bar.lq-bar-strong-hire::before { box-shadow: 0 0 0 2px var(--lq-bar-strong-bg), 0 0 0 3px currentColor; }
@keyframes lq-bar-in { from { opacity: 0; transform: scale(.85); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .lq-bar { animation: none; } }

/* question */
.lq-prompt { font-size: 20px; font-weight: 500; line-height: 1.4; margin: 4px 0 12px; }
.lq-prompt.lq-small { font-size: 15px; font-weight: 400; color: var(--lq-ink-2); margin-bottom: 8px; }
.mobile .lq-prompt { font-size: 18px; }
.lq code, .lq-pre { font-family: var(--lq-mono); }
.lq-prompt code, .lq-expl code, .lq-model code, .lq-text code, .lq-why code, .lq-step code, .lq-point code { font-size: .88em; background: var(--lq-chip); border-radius: 5px; padding: 1px 5px; }
.lq-code { font-family: var(--lq-mono); font-size: 15px; line-height: 1.5; white-space: pre; overflow-x: auto; background: var(--lq-code-bg); border: 1px solid var(--lq-line); border-radius: 12px; padding: 12px 14px; margin: 0 0 12px; }
.lq-code pre, .lq-code .highlight { margin: 0; padding: 0; background: none; border: 0; font: inherit; }
.lq-code pre { white-space: pre; }
/* highlighted HTML ends in a newline after its block, which white-space: pre would draw as an
   empty last line; code typed in the editor has no block and keeps pre */
.lq-code:has(> pre, > .highlight) { white-space: normal; }
.lq-code.lq-small { font-size: 13px; padding: 8px 12px; }

/* Pygments token classes, for code highlighted before it was put in the field */
.lq-code .k, .lq-code .kc, .lq-code .kd, .lq-code .kn, .lq-code .kp, .lq-code .kr, .lq-code .kt, .lq-code .ow { color: var(--lq-k); }
.lq-code .nb, .lq-code .bp { color: var(--lq-nb); }
.lq-code .nf, .lq-code .fm, .lq-code .nc { color: var(--lq-nf); }
.lq-code .s, .lq-code .s1, .lq-code .s2, .lq-code .sa, .lq-code .sb, .lq-code .sc, .lq-code .sd, .lq-code .se, .lq-code .sh, .lq-code .si, .lq-code .sr, .lq-code .ss, .lq-code .sx, .lq-code .dl { color: var(--lq-s); }
.lq-code .m, .lq-code .mb, .lq-code .mf, .lq-code .mh, .lq-code .mi, .lq-code .mo, .lq-code .il { color: var(--lq-m); }
.lq-code .c, .lq-code .c1, .lq-code .ch, .lq-code .cm, .lq-code .cp, .lq-code .cpf, .lq-code .cs { color: var(--lq-c); font-style: italic; }
.lq-code .err { color: var(--lq-bad); }

/* worked steps; a blank step shows ? */
.lq-steps { margin: 0 0 12px; padding-left: 26px; }
.lq-step { margin: 5px 0; font-size: 17px; }
.lq-step-label { font-weight: 700; margin-right: 6px; }
.lq-step-label::after { content: ":"; }
.lq-blank .lq-step-text { display: inline-block; min-width: 3em; text-align: center; font-weight: 700; color: var(--lq-accent); border-bottom: 2px solid var(--lq-accent); }

/* what to do: a quiet box under the question, folded to one line on a familiar card */
.lq-todo { margin: 0 0 12px; }
.lq-todo:empty { display: none; }
.lq-todo-box { background: var(--lq-soft); border: 1px solid var(--lq-line); border-radius: 12px; padding: 7px 12px; font-size: 14.5px; line-height: 1.4; color: var(--lq-ink-2); }
.lq-todo-head { display: flex; gap: 8px; align-items: baseline; cursor: pointer; list-style: none; }
.lq-todo-head::-webkit-details-marker { display: none; }
.lq-todo-head::before { content: "▸"; flex: none; font-size: 11px; color: var(--lq-ink-3); }
.lq-todo-box[open] > .lq-todo-head::before { content: "▾"; }
.lq-todo-label { flex: none; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: var(--lq-ink-3); }
.lq-todo-hint { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.lq-todo-box[open] .lq-todo-hint { display: none; }
.lq-todo-steps { margin: 6px 0 2px; padding-left: 22px; }
.lq-todo-steps li { margin: 3px 0; }
.lq-todo-steps li::marker { color: var(--lq-ink-3); font-weight: 600; }

/* figures */
.lq-fig { margin: 8px 0 12px; text-align: center; }
.lq-fig img { max-width: 100%; height: auto; border-radius: 12px; }

/* options, lines to order, and the back's review */
.lq-opts, .lq-review { display: flex; flex-direction: column; gap: 8px; margin: 6px 0; }
.lq-opt { display: flex; gap: 10px; align-items: flex-start; width: 100%; box-sizing: border-box; text-align: left; font: inherit; font-size: 17px; color: var(--lq-ink); background: var(--lq-card); border: 1.5px solid var(--lq-line); border-radius: 12px; padding: 9px 12px; cursor: pointer; }
.lq-opt:hover:not([disabled]):not(.lq-static) { border-color: var(--lq-accent); }
.lq-opt[disabled], .lq-static { cursor: default; }
.lq-n { flex: none; width: 26px; height: 26px; border-radius: 50%; background: var(--lq-chip); color: var(--lq-ink-2); font-size: 13px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; margin-top: 1px; }
.lq-body { flex: 1; min-width: 0; }
.lq-pre { margin: 0; font-size: 15px; line-height: 1.45; white-space: pre; overflow-x: auto; }
.lq-why { display: block; margin-top: 6px; font-size: 14.5px; line-height: 1.4; color: var(--lq-ink-2); }
.lq-mark, .lq-place { flex: none; font-size: 15px; font-weight: 700; color: var(--lq-ink-3); white-space: nowrap; }
.lq-place { color: var(--lq-accent); }
.lq-tapped { border-color: var(--lq-accent); }
.lq-ok { border-color: var(--lq-ok); background: var(--lq-ok-bg); }
.lq-ok .lq-n { background: var(--lq-ok); color: var(--lq-card); }
.lq-ok .lq-mark, .lq-ok .lq-place { color: var(--lq-ok); }
.lq-bad { border-color: var(--lq-bad); background: var(--lq-bad-bg); }
.lq-bad .lq-n { background: var(--lq-bad); color: var(--lq-card); }
.lq-bad .lq-mark, .lq-bad .lq-place { color: var(--lq-bad); }
.lq-missed { border-color: var(--lq-warn); background: var(--lq-warn-bg); }
.lq-missed .lq-place { color: var(--lq-warn); }
.lq-off { opacity: .85; }
.lq-picked { box-shadow: inset 0 0 0 1.5px var(--lq-accent); }

/* buttons */
.lq-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.lq-done .lq-row { display: none; }
.lq-btn { font: inherit; font-size: 14px; font-weight: 600; color: var(--lq-ink-2); background: var(--lq-chip); border: 1px solid var(--lq-line); border-radius: 999px; padding: 6px 14px; cursor: pointer; }
.lq-primary { color: var(--lq-accent-ink); background: var(--lq-accent); border-color: var(--lq-accent); }
.lq-btn[disabled] { opacity: .5; cursor: default; }

/* typed */
.lq-typed { display: flex; gap: 8px; margin: 6px 0; }
.lq-input { flex: 1; min-width: 0; font-family: var(--lq-mono); font-size: 18px; padding: 9px 12px; border: 1.5px solid var(--lq-line); border-radius: 10px; background: var(--lq-soft); color: var(--lq-ink); }
.lq-input:focus { outline: none; border-color: var(--lq-accent); }
.lq-input.lq-ok { color: var(--lq-ok); border-color: var(--lq-ok); }
.lq-input.lq-bad { color: var(--lq-bad); border-color: var(--lq-bad); }

/* results */
.lq-result { margin: 10px 0 6px; font-weight: 700; }
.lq-result:empty { display: none; }
.lq-good { color: var(--lq-ok); }
.lq-wrong { color: var(--lq-bad); }
.lq-none { color: var(--lq-warn); }
.lq-problem { color: var(--lq-warn); background: var(--lq-warn-bg); border-radius: 10px; padding: 8px 12px; font-size: 15px; }
.lq-value { display: flex; align-items: baseline; flex-wrap: wrap; gap: 12px; background: var(--lq-ok-bg); border: 1.5px solid var(--lq-ok); border-radius: 12px; padding: 10px 14px; }
.lq-value-main { font-family: var(--lq-mono); font-size: 22px; font-weight: 700; color: var(--lq-ok); }
.lq-value-rule { font-size: 14px; color: var(--lq-ink-2); }
.lq-label { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: var(--lq-ink-3); margin: 12px 0 4px; }
.lq-model { background: var(--lq-soft); border: 1px solid var(--lq-line); border-left: 4px solid var(--lq-ok); border-radius: 12px; padding: 10px 14px; margin: 8px 0; font-size: 17px; }
.lq-expl { background: var(--lq-soft); border: 1px solid var(--lq-line); border-left: 4px solid var(--lq-accent); border-radius: 12px; padding: 10px 14px; margin: 8px 0; font-size: 16.5px; }
.lq-grade { margin-top: 10px; font-size: 14px; color: var(--lq-ink-2); }
.lq-grade:empty { display: none; }

/* the self checklist */
.lq-check { display: flex; flex-direction: column; gap: 6px; }
.lq-point { display: flex; gap: 10px; align-items: flex-start; width: 100%; box-sizing: border-box; text-align: left; font: inherit; font-size: 16.5px; color: var(--lq-ink-2); background: var(--lq-card); border: 1.5px dashed var(--lq-bad); border-radius: 10px; padding: 8px 12px; cursor: pointer; }
.lq-tick { flex: none; width: 1.2em; font-weight: 700; color: var(--lq-bad); }
.lq-point.lq-on { color: var(--lq-ink); border-style: solid; border-color: var(--lq-ok); background: var(--lq-ok-bg); }
.lq-point.lq-on .lq-tick { color: var(--lq-ok); }
.lq-hint { margin: 6px 0; font-size: 14px; color: var(--lq-ink-3); }

/* footer */
.lq-foot { display: flex; justify-content: space-between; gap: 8px; margin-top: 14px; padding-top: 8px; border-top: 1px solid var(--lq-line); font-size: 13px; color: var(--lq-ink-3); }
.lq-meta { margin-top: 14px; padding-top: 8px; border-top: 1px solid var(--lq-line); font-size: 12px; color: var(--lq-ink-3); }
.lq-meta span + span::before { content: " · "; }
.lq-id { font-family: var(--lq-mono); }

/* The lesson card: the shared look, then the quiz's own board. */
/* lesson-css:begin */
/* A lesson card: a scene with the title, the situation and the task on it, then the ideas. Dark
   in both Anki themes, one colour per skill (.lc-listening coral, .lc-reading green);
   CFG.LOOK "auto" (.lc-auto) follows Anki's theme. Written in
   docs/samples/shared/lesson/lesson.css: edit it there. Every class starts with lc-. */
.lc {
  --lc-bg: #101012; --lc-panel: #1b1b1f; --lc-raise: #26262c; --lc-ink: #f6f3ef; --lc-soft: #b3aea8;
  --lc-line: #3a3941; --lc-edge: #74717d; --lc-a: #ff6a4d; --lc-on: #1a0803; --lc-ok: #62dc99; --lc-no: #ff9a9a;
  --lc-mark: #ffe27a; --lc-mark-ink: #17171a; --lc-sky: linear-gradient(120deg, #451a14, #a8432f 60%, #f08a5d);
  --lc-serif: Charter, "Bitstream Charter", "Iowan Old Style", Georgia, "Noto Serif", serif;
  color-scheme: dark; position: relative; max-width: 1120px; margin: 0 auto; border-radius: 20px;
  background: var(--lc-bg); color: var(--lc-ink); box-shadow: 0 24px 60px -24px rgba(0, 0, 0, .6);
  font: 17px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; text-align: left;
}
.lc-reading {
  --lc-bg: #111613; --lc-panel: #1a211d; --lc-raise: #243029; --lc-ink: #f1f4ee; --lc-soft: #adb8b0;
  --lc-line: #344039; --lc-edge: #6d7d73; --lc-a: #7fd1a8; --lc-on: #06180f; --lc-ok: #8be0a4;
  --lc-sky: linear-gradient(120deg, #12302a, #2c6a57 60%, #8fc7a6);
}
.card:has(.lc) { background: #0a0a0b; padding: 14px 10px; }
.lc, .lc * { box-sizing: border-box; min-width: 0; }
.lc button, .lc input, .lc textarea { font: inherit; color: inherit; margin: 0; text-align: left; }
/* Anki draws every button of a card as its own: what it adds is taken off. */
.lc button { cursor: pointer; box-shadow: none; background-image: none; -webkit-tap-highlight-color: transparent; touch-action: manipulation; }
.lc p { margin: 0; }
.lc :focus-visible { outline: 3px solid #6aa8ff; outline-offset: 2px; }
.lc .lc-hide { display: none !important; }

/* the scene: the title at the lower left, over the drawing */
.lc-hero, .lc-scene, .lc-hero::after { border-radius: 20px 20px 0 0; }
.lc-hero { position: relative; isolation: isolate; display: flex; align-items: flex-end; min-height: 196px; color: #fff; background: var(--lc-sky); }
.lc-scene { position: absolute; inset: 0; z-index: -2; background-repeat: no-repeat; background-size: cover; background-position: 74% 25%; }
.lc-hero::after { content: ""; position: absolute; inset: 0; z-index: -1; background: linear-gradient(to top, var(--lc-bg) 0, transparent 46%), linear-gradient(78deg, var(--lc-bg) 4%, color-mix(in srgb, var(--lc-bg) 74%, transparent) 36%, transparent 68%); }
.lc-title { padding: 54px clamp(16px, 3vw, 30px) 14px; max-width: 800px; }
.lc-kind { display: block; font-size: 14px; font-weight: 600; }
.lc-title h1 { font-size: clamp(27px, 4.2vw, 40px); line-height: 1.08; font-weight: 800; letter-spacing: -.022em; margin: 3px 0 7px; text-wrap: balance; }
.lc-title .lc-task { font-weight: 650; margin-top: 8px; }
/* while the narrator reads: what is being read is lit, the rest waits */
.lc-title h1, .lc-situation, .lc-task { transition: opacity .3s, background .3s, box-shadow .3s; }
.lc-told-scene .lc-task, .lc-told-task h1, .lc-told-task .lc-situation { opacity: .5; }
.lc-situation, .lc-task { width: fit-content; border-radius: 4px; }
.lc-told-scene .lc-situation, .lc-told-task .lc-task { background: color-mix(in srgb, var(--lc-a) 42%, transparent); box-shadow: 0 0 0 4px color-mix(in srgb, var(--lc-a) 42%, transparent); }
.lc-switches { position: absolute; top: 12px; right: 14px; display: flex; gap: 8px; }
.lc .lc-switch { display: flex; align-items: center; gap: 8px; min-height: 42px; padding: 0 14px 0 11px; border-radius: 99px; border: 1px solid rgba(255, 255, 255, .38); background: rgba(8, 8, 10, .62); color: #fff; font-size: 15px; font-weight: 600; }
.lc-switch::before { content: ""; flex: none; width: 30px; height: 18px; border-radius: 9px; background: radial-gradient(circle at 9px 9px, #fff 6px, transparent 6.5px) rgba(255, 255, 255, .28); }
.lc-switch[aria-pressed="true"] { border-color: var(--lc-a); }
.lc-switch[aria-pressed="true"]::before { background: radial-gradient(circle at 21px 9px, var(--lc-on) 6px, transparent 6.5px) var(--lc-a); }
.lc-left { font-size: 14px; font-variant-numeric: tabular-nums; }
.lc-left:empty { display: none; }
.lc-problems:empty { display: none; }
.lc-notice { padding: 12px clamp(16px, 3vw, 30px); background: color-mix(in srgb, var(--lc-a) 14%, var(--lc-panel)); font-size: 16px; font-weight: 600; }
.lc-problems { padding: 12px clamp(16px, 3vw, 30px) 0; color: #ffd27d; font-size: 15px; font-weight: 600; }

/* the tabs */
.lc-rail { position: relative; display: flex; gap: 6px; overflow-x: auto; padding: 12px clamp(16px, 3vw, 30px) 14px; scrollbar-width: thin; scrollbar-color: var(--lc-line) transparent; }
.lc .lc-tab { flex: 1 0 108px; min-width: min-content; min-height: 58px; border: 0; border-radius: 10px; padding: 9px 12px; background: var(--lc-panel); color: var(--lc-soft); font-size: 14px; line-height: 1.35; box-shadow: inset 0 -3px 0 var(--lc-line); }
.lc-tab b { display: block; color: var(--lc-ink); font-size: 15px; font-weight: 600; overflow-wrap: break-word; }
.lc-tab:hover { background: var(--lc-raise); }
.lc-tab.lc-ok { box-shadow: inset 0 -3px 0 var(--lc-ok); }
.lc-tab.lc-no { box-shadow: inset 0 -3px 0 var(--lc-no); }
.lc-tab.lc-ok span { color: var(--lc-ok); }
.lc-tab.lc-no span { color: var(--lc-no); }
.lc-tab[aria-current] { background: var(--lc-raise); box-shadow: inset 0 0 0 2px var(--lc-a); }
.lc .lc-full { flex: 0 0 auto; padding-inline: 16px; font-weight: 600; font-size: 15px; color: var(--lc-ink); }

/* two columns: the sheet, and the idea on screen, which is the larger and the brighter */
.lc:not(.lc-turned) .lc-body { border-radius: 0 0 20px 20px; overflow: clip; }
.lc-stage { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.08fr); border-top: 1px solid var(--lc-line); }
.lc-left-side, .lc-right-side { padding: 22px clamp(16px, 3vw, 30px) 26px; }
.lc-right-side { border-left: 1px solid var(--lc-line); background: var(--lc-panel); }
.lc-sheet { list-style: none; margin: 0; padding: 0; display: grid; gap: 4px; align-content: start; }
.lc-sheet li { display: flex; flex-wrap: wrap; gap: 2px 12px; padding: 10px 12px; border-radius: 9px; color: var(--lc-soft); font-size: 16px; }
.lc-sheet li > span:last-child { flex: 1; min-width: 9em; }
.lc-name { flex: 0 0 92px; overflow-wrap: anywhere; }
.lc-sheet .lc-now, .lc .lc-sentence.lc-now { color: var(--lc-ink); background: var(--lc-panel); box-shadow: inset 0 0 0 1.5px var(--lc-a); }
.lc-gap { display: inline-block; min-width: 88px; font-weight: 650; border-bottom: 2px dashed var(--lc-edge); }
.lc-gap.lc-ok { color: var(--lc-ok); border-color: var(--lc-ok); }
.lc-gap.lc-no { color: var(--lc-no); border-color: var(--lc-no); }
.lc-question { font-size: clamp(21px, 2.4vw, 25px); font-weight: 700; line-height: 1.35; }
.lc-question em { font-style: normal; display: inline-block; min-width: 90px; text-align: center; border-bottom: 3px solid var(--lc-a); }
.lc-verdict { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 12px; }
.lc-verdict b { font-size: clamp(21px, 2.4vw, 25px); line-height: 1.35; }
.lc-verdict.lc-ok b { color: var(--lc-ok); }
.lc-verdict.lc-no b { color: var(--lc-no); }
.lc-verdict small { flex-basis: 100%; font-size: 16px; color: var(--lc-soft); }
.lc-grade { font-size: 14px; font-weight: 600; color: var(--lc-soft); }
.lc-grade:empty, .lc-say:empty { display: none; }
.lc-play { display: flex; align-items: center; gap: 16px; margin: 18px 0; }
.lc .lc-disc { flex: none; width: 60px; height: 60px; border: 0; border-radius: 50%; background: var(--lc-a); display: grid; place-items: center; }
.lc-disc i { width: 0; height: 0; margin-left: 4px; border-left: 17px solid var(--lc-on); border-block: 11px solid transparent; }
.lc-disc.lc-on i { width: 17px; height: 20px; margin: 0; border: 0; background: linear-gradient(90deg, var(--lc-on) 6px, transparent 6px 11px, var(--lc-on) 11px); }
.lc-disc.lc-skip i { width: 20px; height: 20px; margin: 0; border: 0; background: var(--lc-on); clip-path: polygon(0 0, 74% 46%, 74% 0, 100% 0, 100% 100%, 74% 100%, 74% 54%, 0 100%); }
.lc-disc.avTap { outline: 3px solid #f59e0b; outline-offset: 3px; }
.lc-line { flex: 1; }
.lc-who { display: block; min-height: 23px; font-size: 15px; color: var(--lc-soft); }
.lc-track { height: 6px; margin-top: 6px; border-radius: 3px; overflow: hidden; background: var(--lc-line); }
.lc-track i { display: block; width: 0; height: 100%; background: var(--lc-a); transition: width .25s linear; }
.lc-ask { display: flex; gap: 8px; }
.lc .lc-field { flex: 1; min-height: 52px; padding: 0 14px; border-radius: 10px; border: 1.5px solid var(--lc-edge); background: var(--lc-bg); font-size: 18px; }
.lc-field::placeholder { color: var(--lc-soft); opacity: 1; }
.lc .lc-field:focus { outline: 0; border-color: var(--lc-a); box-shadow: 0 0 0 3px color-mix(in srgb, var(--lc-a) 26%, transparent); }
.lc-long { flex-direction: column; }
.lc .lc-long .lc-field { flex: none; width: 100%; min-height: 104px; padding: 12px 14px; line-height: 1.45; resize: vertical; }
.lc .lc-go { min-height: 52px; padding: 0 22px; border: 0; border-radius: 10px; background: var(--lc-a); color: var(--lc-on); font-weight: 700; text-align: center; }
.lc-go:hover, .lc-disc:hover { filter: brightness(1.08); }
.lc .lc-go:disabled { background: var(--lc-raise); color: var(--lc-soft); filter: none; cursor: default; }
.lc .lc-wide { width: 100%; margin-top: 18px; }
.lc-why { font-size: 16px; }
.lc-say { margin-top: 14px !important; font-size: 16px; font-weight: 600; color: var(--lc-a); }
.lc-mic { display: flex; align-items: center; gap: 14px; }
.lc-mic::before { content: ""; flex: none; width: 12px; height: 12px; margin: 6px; border-radius: 50%; background: var(--lc-a); box-shadow: 0 0 0 6px color-mix(in srgb, var(--lc-a) 28%, transparent); }

/* Dictation's sentences */
.lc-sentences { display: grid; gap: 4px; align-content: start; }
.lc .lc-sentence { display: grid; grid-template-columns: 26px minmax(0, 1fr); width: 100%; padding: 10px 12px; border: 0; border-radius: 9px; background: none; color: var(--lc-soft); font-size: 16px; }
.lc-sentence:hover { background: var(--lc-panel); }
.lc-dots { letter-spacing: -.02em; word-spacing: .1em; overflow: hidden; }
.lc-got { color: var(--lc-ink); }
.lc-lost { color: var(--lc-no); text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 3px; }

/* the whole conversation, the score above it */
.lc-score { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 18px; padding: 16px clamp(16px, 3vw, 30px); border-top: 1px solid var(--lc-line); }
.lc-score b { font-size: 28px; line-height: 1.2; }
.lc-score small { margin-left: auto; font-size: 15px; color: var(--lc-soft); }
.lc-whole { display: grid; gap: 4px; padding: 16px clamp(8px, 2vw, 20px) 24px; border-top: 1px solid var(--lc-line); }
.lc .lc-part { display: grid; grid-template-columns: 112px minmax(0, 1fr); gap: 2px 14px; width: 100%; padding: 9px 10px; border: 0; border-radius: 10px; background: none; }
.lc-part:hover { background: var(--lc-panel); }
.lc-part > small { font-size: 14px; line-height: 1.8; color: var(--lc-soft); overflow-wrap: anywhere; }
.lc-part > small.lc-ok { color: var(--lc-ok); }
.lc-part > small.lc-no { color: var(--lc-no); }
.lc-spoken b { font-weight: 650; }
.lc-between { color: var(--lc-soft); }
.lc-whole > .lc-play { position: sticky; top: 0; z-index: 2; margin: 0; padding: 8px 10px; border-radius: 12px; background: var(--lc-bg); }
.lc-whole .lc-spoken { padding: 1px 8px; margin-inline: -8px; border-radius: 7px; }
.lc-whole .lc-saying { color: var(--lc-ink); background: var(--lc-raise); box-shadow: inset 3px 0 0 var(--lc-a); }
.lc-yours { font-size: 15px; color: var(--lc-no); }
.lc mark { padding: 0 3px; border-radius: 3px; background: color-mix(in srgb, var(--lc-a) 34%, transparent); color: inherit; font-weight: 650; }
.lc-blur { filter: blur(5px); user-select: none; -webkit-user-select: none; }

/* the panel on hover */
.lc-peek { position: absolute; z-index: 9; width: max-content; max-width: min(400px, calc(100% - 24px)); padding: 12px 16px; border-radius: 12px; background: var(--lc-ink); color: var(--lc-bg); box-shadow: 0 18px 40px -10px rgba(0, 0, 0, .8); font-size: 16px; line-height: 1.5; pointer-events: none; animation: lc-in .15s ease-out; }
.lc-peek p + p { margin-top: 5px; }
.lc .lc-peek mark { background: var(--lc-a); color: var(--lc-on); }
.lc-peek .lc-vi:not(:first-child) { margin-top: 9px; padding-top: 8px; border-top: 1px solid color-mix(in srgb, var(--lc-bg) 22%, transparent); }
@keyframes lc-in { from { opacity: 0; } }

/* Reading: the passage, and the questions beside it, always in view */
.lc-stage.lc-spread { grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); align-items: start; background: linear-gradient(var(--lc-panel), var(--lc-panel)) right / 44.445% 100% no-repeat; }
.lc-text { padding: 20px clamp(16px, 3.2vw, 36px) 30px; font: 18px/1.72 var(--lc-serif); color: #e6ebe4; }
.lc-paragraph { position: relative; padding: 8px 0 8px 36px; scroll-margin: 20px; }
.lc-letter { position: absolute; left: 0; top: 11px; width: 25px; height: 25px; border-radius: 50%; font: 700 15px/25px system-ui, -apple-system, "Segoe UI", sans-serif; text-align: center; color: var(--lc-soft); }
.lc-letter[tabindex] { cursor: help; text-decoration: underline dotted; text-underline-offset: 4px; }
.lc-now > .lc-letter { background: var(--lc-a); color: var(--lc-on); text-decoration: none; }
.lc-heading { display: block; font: 650 16px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; color: var(--lc-a); }
.lc .lc-evidence { background: var(--lc-mark); color: var(--lc-mark-ink); font-weight: inherit; -webkit-box-decoration-break: clone; box-decoration-break: clone; scroll-margin: 90px; }
.lc .lc-evidence.lc-other { background: color-mix(in srgb, var(--lc-mark) 22%, transparent); color: inherit; }
.lc-picked { text-decoration: underline var(--lc-no) 2px; text-underline-offset: 5px; }
.lc-word { text-decoration: underline dotted var(--lc-a); text-decoration-thickness: 2px; text-underline-offset: 5px; cursor: help; }
.lc-evidence .lc-word { text-decoration-color: currentColor; }
.lc-text sup { margin-right: 2px; font: 600 11px/1 system-ui, -apple-system, "Segoe UI", sans-serif; opacity: .62; }
.lc-choose { cursor: pointer; border-radius: 4px; }
.lc-choose:hover { background: color-mix(in srgb, var(--lc-a) 24%, transparent); }
.lc-questions { position: sticky; top: 0; max-height: 100vh; overflow-y: auto; padding: 10px clamp(16px, 2.4vw, 26px) 24px; background: var(--lc-panel); scrollbar-width: thin; scrollbar-color: var(--lc-line) transparent; }
.lc-questions ol { list-style: none; margin: 0; padding: 0; }
.lc-item { padding: 14px 0; border-bottom: 1px solid var(--lc-line); }
.lc-item:last-child { border-bottom: 0; }
.lc .lc-head-q { display: grid; grid-template-columns: 30px minmax(0, 1fr); gap: 2px 4px; width: 100%; min-height: 30px; padding: 0; border: 0; background: none; font-size: 16px; line-height: 1.5; }
.lc-head-q > b { color: var(--lc-soft); font-variant-numeric: tabular-nums; }
.lc-item.lc-now .lc-head-q { font-size: 18px; font-weight: 650; }
.lc-item.lc-now .lc-head-q > b { color: var(--lc-a); }
.lc-result { grid-column: 2; font-size: 15px; font-weight: 500; color: var(--lc-soft); }
.lc-result.lc-ok, .lc-result.lc-no { font-weight: 650; }
.lc-result.lc-ok { color: var(--lc-ok); }
.lc-result.lc-no { color: var(--lc-no); }
.lc-three, .lc-options { display: grid; gap: 8px; margin: 14px 0 4px 34px; }
.lc-three { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.lc .lc-option { display: flex; align-items: center; gap: 10px; min-height: 48px; padding: 8px 12px; border: 1.5px solid var(--lc-edge); border-radius: 10px; background: var(--lc-bg); font-size: 16px; line-height: 1.35; font-weight: 550; }
.lc .lc-three .lc-option { justify-content: center; text-align: center; font-weight: 650; gap: 8px; }
.lc-option:hover { border-color: var(--lc-a); background: var(--lc-raise); }
.lc-option.lc-used { opacity: .58; }
.lc-option kbd { flex: none; font: 600 13px/1 system-ui, sans-serif; color: var(--lc-soft); }
.lc-item .lc-say { margin-left: 34px; }
.lc-more { margin: 8px 0 4px 34px; font-size: 16px; }
.lc-more .lc-say { margin-left: 0; }
.lc-pair { display: flex; flex-wrap: wrap; gap: 0 8px; align-items: baseline; margin-top: 8px !important; }
.lc-pair i { font-style: normal; font-weight: 650; color: var(--lc-a); }
/* where the lesson is from: closed, and on the back only */
.lc-foot { display: none; padding: 8px clamp(16px, 3vw, 30px) 12px; border-top: 1px solid var(--lc-line); font-size: 14px; color: var(--lc-soft); }
.lc-turned .lc-foot { display: block; }
.lc-foot summary { cursor: pointer; }
.lc-foot #ie-band::before { content: " \00b7 "; }

/* a phone: one column, a lower scene, the questions docked under the passage */
@media (max-width: 720px) {
  .card:has(.lc) { padding: 0; }
  .lc, .lc-hero, .lc-scene, .lc-hero::after, .lc:not(.lc-turned) .lc-body { border-radius: 0; }
  .lc { font-size: 16px; }
  .lc-hero { min-height: 176px; }
  .lc-hero::after { background: linear-gradient(to top, var(--lc-bg) 0, color-mix(in srgb, var(--lc-bg) 62%, transparent) 52%, transparent 92%); }
  .lc-title { padding-top: 64px; }
  .lc-stage, .lc-stage.lc-spread { grid-template-columns: minmax(0, 1fr); background: none; }
  .lc-stage .lc-right-side { order: -1; border-left: 0; border-bottom: 1px solid var(--lc-line); padding-block: 18px 22px; }
  .lc-play { margin: 14px 0; }
  .lc .lc-part { grid-template-columns: minmax(0, 1fr); }
  .lc-score small { margin-left: 0; flex-basis: 100%; }
  .lc-text { font-size: 17px; padding-bottom: 18px; }
  .lc-questions { top: auto; bottom: 0; z-index: 3; max-height: 45vh; border-top: 2px solid var(--lc-a); box-shadow: 0 -16px 30px -12px rgba(0, 0, 0, .8); }
  .lc-item:not(.lc-now) { padding: 10px 0; }
  .lc .lc-evidence, .lc-paragraph p { scroll-margin-bottom: 52vh; }
  .lc-three, .lc-options, .lc-more, .lc-item .lc-say { margin-left: 0; }
  .lc .lc-three .lc-option { padding-inline: 4px; font-size: 15px; }
  .lc-option kbd { display: none; }
}
@media (prefers-reduced-motion: reduce) { .lc *, .lc *::before { animation: none !important; transition: none !important; scroll-behavior: auto !important; } }
/* CFG.LOOK "auto": light when Anki is */
.card:not(.nightMode):not(.night_mode):has(.lc-auto) { background: #f3f4f7; }
.card:not(.nightMode):not(.night_mode) .lc-auto { --lc-bg: #ffffff; --lc-panel: #f6f4f2; --lc-raise: #ece9e6; --lc-ink: #17171a; --lc-soft: #5d5a62; --lc-line: #dcd9d6; --lc-edge: #8b8790; --lc-a: #d8401f; --lc-on: #ffffff; --lc-ok: #1b7f45; --lc-no: #c12f2f; color-scheme: light; }
.card:not(.nightMode):not(.night_mode) .lc-reading.lc-auto { --lc-a: #1b7f55; }
.card:not(.nightMode):not(.night_mode) .lc-auto .lc-text { color: #202420; }
.card:not(.nightMode):not(.night_mode) .lc-auto .lc-hero { color: #17171a; }
/* lesson-css:end */
/* lesson-desk-css:begin */
/* A lesson at a desk, somebody across it or beside you (.lc-desk): the head with its title at the
   left and the place at the right, papers on the left, your turn on the right. The skill's own
   sheet (.lc-speaking, .lc-writing) sets the colours and lies after this one. Written in
   docs/samples/shared/lesson/desk/desk.css: edit it there. */

/* the head: the title at the left, the place at the right */
.lc-desk .lc-hero { min-height: 204px; overflow: hidden; color: var(--lc-ink); }
.lc-desk .lc-hero::after { background: linear-gradient(90deg, var(--lc-bg) 34%, color-mix(in srgb, var(--lc-bg) 86%, transparent) 48%, transparent 60%); }
.lc-desk .lc-scene { overflow: hidden; }
.lc-place { position: absolute; top: 50%; right: -25%; width: 125%; min-height: 100%; aspect-ratio: 1500 / 260; transform: translateY(-50%); background-size: 100% 100%; }
.lc-desk .lc-title { max-width: 640px; padding-top: 24px; }
.lc-desk .lc-title h1 { font-size: clamp(26px, 3.5vw, 36px); }
.lc-desk .lc-title .lc-task { margin-top: 3px; }
.lc-desk :is(.lc-situation, .lc-task) { text-wrap: pretty; }
.lc-desk .lc-kind { color: var(--lc-a); font-size: 15px; }
.lc-desk .lc-problems { color: var(--lc-no); }
.lc-desk .lc-switch { background: color-mix(in srgb, var(--lc-panel) 93%, transparent); color: var(--lc-ink); border-color: var(--lc-edge); }
.lc-desk .lc-switch::before { background: radial-gradient(circle at 9px 9px, #fff 6px, transparent 6.5px) var(--lc-edge); }
.lc-desk .lc-switch[aria-pressed="true"]::before { background: radial-gradient(circle at 21px 9px, #fff 6px, transparent 6.5px) var(--lc-a); }

/* the desk, and the papers on it */
.lc-desk .lc-stage { grid-template-columns: minmax(0, .92fr) minmax(0, 1.08fr); min-height: 440px; }
.lc-desk .lc-left-side { padding-top: 18px; }
.lc-desk .lc-right-side { display: flex; flex-direction: column; gap: 12px; padding-top: 18px; }
.lc-desk .lc-play { margin: 0; }
.lc .lc-desk .lc-disc, .lc-desk .lc-disc { width: 50px !important; height: 50px !important; }
.lc-desk .lc-disc i { border-left-width: 14px; border-block-width: 9px; }
.lc-paper { --lc-ok: #14713f; --lc-mid: #8a5200; --lc-no: #b42323; --lc-soft: #565b61; padding: 14px 10px; border-radius: 3px; background: var(--lc-sheet-paper); color: #1b1a1f; box-shadow: 0 10px 26px -14px rgba(20, 10, 0, .65); }
.lc-paper h2 { margin: 0; padding: 0 12px 6px; font-size: 18px; line-height: 1.35; }
.lc .lc-fullb { width: fit-content; min-height: 42px; margin-top: 12px; padding: 0 16px; border: 1.5px solid var(--lc-edge); border-radius: 9px; background: var(--lc-panel); font-size: 15px; font-weight: 600; }

/* the opening: what is said, what to do */
.lc .lc-said { font: 500 clamp(20px, 2.2vw, 24px)/1.42 var(--lc-serif); }
.lc-said .lc-after { color: var(--lc-soft); }
.lc-said .lc-saying { text-decoration: underline 2px var(--lc-a); text-underline-offset: 6px; }
.lc-todo { list-style: none; counter-reset: lc-n; margin: 2px 0 0; padding: 14px 0 0; border-top: 1px solid var(--lc-line); display: grid; gap: 9px; }
.lc-todo li { counter-increment: lc-n; display: grid; grid-template-columns: 30px minmax(0, 1fr); font-size: 17px; }
.lc-todo li::before { content: counter(lc-n); font-weight: 700; color: var(--lc-a); }
.lc-soon { font-weight: 650; color: var(--lc-a); }

/* the whole lesson */
.lc-desk .lc-score { background: var(--lc-panel); }
.lc-desk .lc-whole { gap: 0; padding: 6px clamp(16px, 3vw, 30px) 24px; background: var(--lc-panel); border-radius: 0 0 20px 20px; }
.lc-desk .lc-whole > .lc-play { margin: 8px 0; background: var(--lc-panel); }
.lc-desk mark { background: color-mix(in srgb, var(--lc-a) 22%, transparent); }
.lc-desk .lc-peek mark { background: none; color: inherit; text-decoration: underline 2px; }

@media (min-width: 721px) {
  /* once the first question is there, the head makes room */
  .lc-desk.lc-begun .lc-hero { min-height: 158px; }
  .lc-desk.lc-begun .lc-title { padding-block: 12px; }
  .lc-desk.lc-begun .lc-title h1 { font-size: 30px; margin: 0 0 3px; }
  .lc-desk.lc-begun .lc-place { top: auto; bottom: 0; right: -7px; width: 912px; min-height: 0; transform: none; }
  .lc-desk.lc-begun .lc-stage { min-height: 486px; }
  .lc-desk:not(.lc-turned) .lc-left-side { border-radius: 0 0 0 20px; }
}
/* a narrower window: the words end where the desk begins, never over the drawing */
@media (min-width: 721px) and (max-width: 1180px) {
  .lc-desk .lc-title { max-width: 60%; }
  .lc-desk.lc-begun .lc-title { max-width: calc(100% - 372px); }
  .lc-desk.lc-begun .lc-place { right: -107px; }
}
@media (max-width: 720px) {
  .lc-desk .lc-hero { min-height: 0; }
  .lc-desk .lc-scene { bottom: auto; height: 118px; }
  .lc-desk .lc-hero::after { background: linear-gradient(to bottom, transparent 34px, var(--lc-bg) 122px); }
  .lc-place { left: -251px; right: auto; width: 681px; height: 118px; min-height: 0; }
  .lc-desk .lc-title { padding: 84px 16px 10px; }
  .lc-desk .lc-situation, .lc-desk .lc-task { font-size: 16px; line-height: 1.4; }
  .lc-desk .lc-switches { top: 8px; right: 8px; gap: 5px; }
  .lc-desk .lc-switch { min-height: 40px; padding: 0 10px 0 8px; font-size: 14px; }
  .lc-desk .lc-stage { grid-template-columns: minmax(0, 1fr); min-height: 0; }
  .lc-desk .lc-right-side { padding: 14px 16px 16px; gap: 10px; }
  .lc-desk .lc-left-side { padding: 14px 16px; }
  .lc-desk.lc-begun .lc-hero::after { background: none; }
  /* the exercise and the switches on one line, the title under them: nothing lies over it */
  .lc-desk.lc-begun .lc-hero { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 2px 8px; padding: 6px 10px 8px 16px; }
  .lc-desk.lc-begun .lc-title { display: contents; }
  .lc-desk.lc-begun .lc-switches { position: static; grid-area: 1 / 2; }
  .lc-desk.lc-begun .lc-kind { grid-area: 1 / 1; font-size: 14px; line-height: 1.25; }
  .lc-desk.lc-begun .lc-title h1 { grid-area: 2 / 1 / auto / -1; position: relative; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; min-height: 30px; margin: 0; padding: 2px 42px 0 0; font-size: 19px; line-height: 1.25; }
  .lc-desk.lc-begun h1 .lc-info { position: absolute; top: 0; right: 4px; margin: 0; }
  .lc-desk.lc-begun :is(.lc-situation, .lc-task, .lc-scene) { display: none; }
  .lc .lc-said { font-size: 19px; }
  .lc-todo { gap: 5px; padding-top: 10px; }
  .lc-todo li { font-size: 16px; }
  .lc-desk .lc-whole { border-radius: 0; }
}
/* lesson-desk-css:end */
/* lesson-free-css:begin */
/* Answers in the learner's own words, on a lesson card: the turn to speak, the ticks, the
   teacher's note, the model answer. In the card's own colours. Written in
   docs/samples/shared/lesson/free/free.css: edit it there. */
.lc { --lc-mid: #ffcf80; --lc-sheet: var(--lc-bg); }
.lc-small { font-size: 15px; color: var(--lc-soft); }
.lc-small:empty { display: none; }
.lc-label { font-size: 15px; font-weight: 650; color: var(--lc-soft); }
.lc-sign { flex: none; font-weight: 700; margin-right: 6px; }
.lc-t-g { color: var(--lc-ok); } .lc-t-h { color: var(--lc-mid); } .lc-t-a { color: var(--lc-no); } .lc-t-o { color: var(--lc-soft); }

/* whose turn it is: the box, or the microphone in its place */
.lc-turn { display: grid; gap: 10px; margin-top: 8px; }
.lc-turn .lc-ask { flex-direction: row; align-items: center; }
.lc .lc-turn .lc-field { flex: 1; min-height: 78px; background: var(--lc-sheet); }
.lc-prompt { flex: 1; font-size: 18px; }
.lc-live { display: flex; align-items: center; gap: 14px; }
.lc-turn .lc-live { display: none; }
.lc-hears .lc-live { display: flex; }
/* still there while the microphone hears: a key pressed goes on as typing */
.lc-hears .lc-ask { position: absolute; width: 1px; height: 1px; overflow: hidden; opacity: 0; }
.lc-micro { flex: none; width: 54px; height: 54px; border-radius: 50%; border: 2px solid var(--lc-edge); background: var(--lc-sheet); display: grid; place-items: center; }
.lc-micro svg { width: 22px; height: 22px; fill: var(--lc-ink); }
.lc-micro.lc-on { background: var(--lc-a); border-color: var(--lc-a); box-shadow: 0 0 0 6px color-mix(in srgb, var(--lc-a) 26%, transparent); }
.lc-micro.lc-on svg { fill: var(--lc-on); }
.lc-meter { flex: 1; display: grid; gap: 5px; }
.lc-meter-head { display: flex; justify-content: space-between; gap: 12px; font-size: 16px; font-weight: 600; font-variant-numeric: tabular-nums; }
.lc-length { position: relative; height: 12px; border-radius: 6px; background: var(--lc-line); overflow: hidden; }
.lc-length i, .lc-length s { position: absolute; top: 0; bottom: 0; left: 0; }
.lc-length s { background: color-mix(in srgb, var(--lc-ok) 36%, transparent); }
.lc-length i { width: 0; background: var(--lc-a); transition: width .25s linear; }

/* in place of an answer */
.lc-instead { display: flex; flex-wrap: wrap; gap: 0 10px; }
.lc .lc-unsure { display: flex; gap: 10px; width: fit-content; min-height: 40px; padding: 6px 14px; border: 0; border-radius: 8px; background: none; color: var(--lc-soft); font-size: 16px; }
.lc .lc-unsure:hover { color: var(--lc-ink); text-decoration: underline; text-underline-offset: 4px; }
.lc-unsure kbd { font: 600 13px/1.8 system-ui, sans-serif; }

/* what it came to */
.lc-outcome { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 12px; font-size: 22px; line-height: 1.3; }
.lc-outcome b { font-weight: 700; }
.lc-outcome small { font-size: 15px; font-weight: 600; color: var(--lc-soft); }
.lc .lc-mine { padding-left: 14px; border-left: 3px solid var(--lc-edge); font: 17px/1.5 var(--lc-serif); }
.lc-lines { white-space: pre-line; }
.lc-checks { display: flex; flex-wrap: wrap; gap: 0 18px; }
.lc .lc-check { min-height: 34px; padding: 4px 0; border: 0; background: none; font-size: 16px; color: var(--lc-soft); }
.lc .lc-check.lc-met { color: var(--lc-ink); }
.lc .lc-check:hover { text-decoration: underline; text-underline-offset: 4px; }
.lc-note { display: grid; grid-template-columns: 58px minmax(0, 1fr); gap: 6px 12px; margin: 0; padding: 12px 14px; border-radius: 8px; background: color-mix(in srgb, var(--lc-a) 9%, var(--lc-panel)); font-size: 16px; }
.lc-note dt { font-weight: 650; }
.lc-note dd { margin: 0; }
.lc-note .lc-more { grid-column: 2; }
.lc-note strong { color: var(--lc-ok); font-weight: 650; }
.lc-better { font: 17px/1.5 var(--lc-serif); }
.lc-model .lc-label { display: flex; align-items: center; gap: 10px; margin-bottom: 4px; }
.lc .lc-strong { font: 17px/1.55 var(--lc-serif); }
.lc-model .lc-small { margin-top: 6px; }
.lc .lc-hear { width: fit-content; min-height: 34px; padding: 0 12px; border: 1px solid var(--lc-edge); border-radius: 99px; background: none; font-size: 15px; font-weight: 600; color: var(--lc-ink); }
.lc .lc-hear:hover { border-color: var(--lc-a); }
.lc-onward { position: sticky; bottom: 0; margin-top: auto; padding: 14px 0 0; background: linear-gradient(transparent, var(--lc-panel) 24%); }
.lc .lc-onward .lc-wide { margin: 0; }

/* the whole lesson: each answer beside a better one */
.lc-pairs { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr); gap: 6px 28px; padding: 14px 0; border-bottom: 1px solid var(--lc-line); }
.lc-pairs:last-child { border-bottom: 0; }
.lc-pairs b { font-size: 17px; }
.lc-pairs .lc-mine, .lc-pairs .lc-small { margin-top: 6px; }
.lc .lc-row { width: 100%; padding: 0; border: 0; background: none; font-size: inherit; }
.lc .lc-row:hover { text-decoration: underline; text-underline-offset: 4px; }
@media (max-width: 720px) {
  .lc-pairs { grid-template-columns: minmax(0, 1fr); }
  .lc-turn .lc-ask { flex-direction: column; align-items: stretch; }
  .lc-unsure kbd { display: none; }
}
/* lesson-free-css:end */
/* lesson-study-css:begin */
/* "How to study this": the (i) beside a lesson card's title, and what it opens over the card.
   Written in docs/samples/shared/lesson/study/study.css: edit it there. */
.lc h1 .lc-info { display: inline-grid; place-items: center; width: 30px; height: 30px; margin-left: 12px; padding: 0; border: 2px solid currentColor; border-radius: 50%; background: none; color: var(--lc-a); font: 700 17px/1 Georgia, "Noto Serif", serif; letter-spacing: 0; vertical-align: .18em; }
.lc h1 .lc-info:hover { background: var(--lc-a); color: var(--lc-on); }
.lc-veil { position: absolute; inset: 0; z-index: 20; display: flex; justify-content: center; align-items: flex-start; padding: 28px 16px; border-radius: inherit; background: rgba(8, 12, 16, .62); animation: lc-in .15s ease-out; }
.lc-how { position: sticky; top: 16px; width: min(680px, 100%); max-height: calc(100vh - 48px); display: flex; flex-direction: column; border-radius: 14px; background: var(--lc-panel); color: var(--lc-ink); box-shadow: 0 30px 70px -20px rgba(0, 0, 0, .7); overflow: hidden; }
.lc-how-words { overflow-y: auto; padding: 20px 26px 8px; font-size: 16px; }
.lc-how-words h2 { margin: 14px 0 4px; font-size: 17px; line-height: 1.3; color: var(--lc-a); }
.lc-how-words h2:first-child { margin-top: 0; }
.lc-how-words ul { margin: 0; padding-left: 20px; }
.lc-how-words li { margin: 3px 0; }
.lc .lc-how .lc-go { flex: none; margin: 12px 26px 20px; min-height: 46px; }
/* a figure opened large, on its paper */
.lc-how.lc-large { width: min(1080px, 100%); }
.lc-large .lc-how-words { overflow: auto; padding: 18px 20px; background: var(--lc-sheet-paper, #fff); color: #1b1a1f; color-scheme: light; }
#lc-how { display: none; }
@media (max-width: 720px) { .lc-veil { padding: 10px; } .lc-how-words { padding: 16px 18px 6px; } .lc .lc-how .lc-go { margin: 10px 18px 14px; } }
/* lesson-study-css:end */
/* lesson-figure-css:begin */
/* A figure or code that opens large over a lesson card. Written in
   docs/samples/shared/lesson/figure/figure.css: edit it there; the skill's own sheet lies after it. */
.lc-figure { overflow-x: auto; cursor: zoom-in; }
.lc-figure :is(svg, img) { display: block; width: 100%; height: auto; object-fit: contain; }
.lc-large .lc-figure { overflow: visible; cursor: auto; }
.lc-large .lc-figure :is(svg, img) { max-width: none; margin: 0 auto; }
.lc .lc-larger { display: block; position: sticky; left: 0; min-height: 32px; margin: 4px 0 0 auto; padding: 0 4px; border: 0; background: none; font-size: 14px; font-weight: 600; color: var(--lc-a); }
.lc .lc-larger:hover { text-decoration: underline; text-underline-offset: 4px; }
.lc-large .lc-code { margin: 0; font-size: 16px; white-space: pre-wrap; overflow-wrap: anywhere; }
/* lesson-figure-css:end */
/* lesson-quiz-css:begin */
/* A quiz lesson: a code board, dark in both Anki themes; CFG.LOOK "auto" (.lc-auto) follows them.
   It lies after the desk's sheet (.lc-desk), which draws the head and the two columns. Written in
   docs/samples/shared/lesson/quiz/quiz.css: edit it there. */
.lc-quiz {
  --lc-bg: #0d1415; --lc-panel: #152022; --lc-raise: #1f2e31; --lc-ink: #edf5f4; --lc-soft: #a5b7b7; --lc-line: #2a3c3f;
  --lc-edge: #688082; --lc-a: #5fd3cb; --lc-on: #032220; --lc-ok: #8fe08f; --lc-no: #ff9f9f; --lc-mid: #ffcf80; --lc-code: #081011;
  --lc-c-k: #d7a6f2; --lc-c-n: #8fd3ff; --lc-c-s: #a9dc8e; --lc-c-m: #f3bd84; --lc-c-c: #8ba0a1;
  --lc-sky: linear-gradient(100deg, #0d1415 36%, #17383a); --lc-mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
}
.card:not(.nightMode):not(.night_mode) .lc-quiz.lc-auto {
  --lc-bg: #f2f7f6; --lc-panel: #ffffff; --lc-raise: #e2ecea; --lc-ink: #13211f; --lc-soft: #4d6260; --lc-line: #d0dedb;
  --lc-edge: #75898a; --lc-a: #0b6f69; --lc-on: #ffffff; --lc-ok: #14713f; --lc-no: #b42323; --lc-mid: #8a5200; --lc-code: #eef4f3;
  --lc-c-k: #8b2fb0; --lc-c-n: #1c62b9; --lc-c-s: #357a2c; --lc-c-m: #9a5200; --lc-c-c: #5f7271;
  --lc-sky: linear-gradient(100deg, #f2f7f6 36%, #cfe6e2);
}

/* the head: the way through the round, in place of a drawing */
.lc-quiz .lc-hero::after { display: none; }
.lc-path { position: absolute; right: 26px; bottom: 26px; display: flex; margin: 0; padding: 0; list-style: none; }
.lc-path li { position: relative; display: grid; place-items: center; width: 38px; height: 38px; margin-left: 24px; border: 2px solid var(--lc-edge); border-radius: 50%; background: var(--lc-bg); color: var(--lc-soft); font-size: 16px; font-weight: 700; }
.lc-path li + li::before { content: ""; position: absolute; right: calc(100% + 2px); top: 50%; width: 24px; height: 2px; background: var(--lc-edge); }
.lc-path .lc-now { background: var(--lc-a); border-color: var(--lc-a); color: var(--lc-on); }
.lc-path li[class*="lc-t-"] { border-color: currentColor; }
.lc-path .lc-t-g { color: var(--lc-ok); } .lc-path .lc-t-h { color: var(--lc-mid); } .lc-path .lc-t-a { color: var(--lc-no); }
.lc-path .lc-sign { margin: 0; }

/* the board: what was learned */
.lc-quiz .lc-stage { grid-template-columns: minmax(0, .72fr) minmax(0, 1.28fr); }
.lc-known, .lc-before { list-style: none; margin: 4px 0 0; padding: 0; display: grid; gap: 2px; }
.lc-known li { padding: 8px 12px; border-radius: 8px; font-size: 16px; }
.lc-known .lc-now { box-shadow: inset 0 0 0 2px var(--lc-a); font-weight: 650; }
.lc-quiz :is(.lc-wait, .lc-brief) { color: var(--lc-soft); }
.lc-quiz .lc-brief { display: block; white-space: normal; font-size: 15px; font-weight: 400; }
.lc-before { margin-bottom: 14px; }
.lc-before li { padding: 5px 12px; border-left: 2px solid var(--lc-line); font-size: 15px; color: var(--lc-soft); }

/* the question */
.lc-quiz .lc-long-q { font-size: 19px; font-weight: 600; line-height: 1.45; }
.lc-quiz code { padding: 1px 5px; border-radius: 5px; background: var(--lc-raise); font: .92em/1.5 var(--lc-mono); white-space: pre-wrap; overflow-wrap: anywhere; }
.lc-quiz .lc-code { margin: 0; padding: 12px 14px; border: 1px solid var(--lc-line); border-radius: 8px; background: var(--lc-code); font: 15px/1.55 var(--lc-mono); white-space: pre; overflow-x: auto; tab-size: 4; scrollbar-width: thin; scrollbar-color: var(--lc-edge) transparent; }
/* the number of each line: it stays in sight when long lines are scrolled, and is not copied */
.lc-quiz .lc-code:has(.lc-numbered) { padding-left: 0; }
.lc-numbered { display: block; width: max-content; min-width: 100%; }
.lc-code-line { display: block; padding-left: 46px; }
.lc-code-line::before { content: attr(data-n); position: sticky; left: 0; display: inline-block; box-sizing: border-box; width: 46px; margin-left: -46px; padding-right: 14px; background: var(--lc-code); color: var(--lc-soft); text-align: right; -webkit-user-select: none; user-select: none; }
.lc-large .lc-numbered { width: auto; }
/* Pygments' short classes, for code highlighted before it was put in the field */
.lc-code :is(.k, .kc, .kd, .kn, .kr, .kt, .ow) { color: var(--lc-c-k); }
.lc-code :is(.nb, .bp, .nf, .fm, .nc) { color: var(--lc-c-n); }
.lc-code :is(.s, .s1, .s2, .sa, .sb, .sd, .se, .sh, .si, .sr) { color: var(--lc-c-s); }
.lc-code :is(.m, .mb, .mf, .mh, .mi, .mo) { color: var(--lc-c-m); }
.lc-code :is(.c, .c1, .ch, .cm, .cp) { color: var(--lc-c-c); font-style: italic; }
.lc-worked { list-style: none; counter-reset: lc-w; margin: 0; padding: 0; display: grid; gap: 6px; font-size: 16px; }
.lc-worked li { counter-increment: lc-w; padding-left: 28px; position: relative; }
.lc-worked li::before { content: counter(lc-w); position: absolute; left: 4px; font-weight: 700; color: var(--lc-a); }
.lc-worked b { margin-right: 8px; font-weight: 650; }
.lc-worked .lc-gap { text-align: center; }
.lc-quiz .lc-figure :is(img, svg) { border-radius: 10px; }
.lc-quiz .lc-code { color: var(--lc-ink); }
.lc-quiz .lc-large .lc-how-words:has(.lc-code) { padding: 0; background: var(--lc-code); }
.lc-quiz .lc-large .lc-code { border: 0; font-size: 16px; white-space: pre-wrap; }
.lc-quiz table { border-collapse: collapse; font-size: 15px; }
.lc-quiz :is(td, th) { padding: 4px 10px; border: 1px solid var(--lc-line); }

/* the options, and what became of them */
.lc-quiz .lc-options { margin: 0; }
.lc-quiz .lc-option { align-items: baseline; padding: 10px 14px; border-width: 1px; font-size: 17px; font-weight: 550; overflow-wrap: anywhere; }
.lc-option > span:not(.lc-sign) { flex: 1; }
.lc-quiz .lc-option :is(kbd, .lc-sign) { flex: none; width: 15px; margin: 0; }
.lc-option small { display: block; margin-top: 2px; font-size: 15px; font-weight: 400; line-height: 1.45; color: var(--lc-soft); }
.lc-quiz .lc-option:disabled { cursor: default; background: none; }
.lc-quiz .lc-option.lc-right { border-color: var(--lc-ok); background: color-mix(in srgb, var(--lc-ok) 9%, transparent); }
.lc-quiz .lc-option.lc-wrong { border-color: var(--lc-no); background: color-mix(in srgb, var(--lc-no) 9%, transparent); }
.lc-quiz .lc-option.lc-rest > span { color: var(--lc-soft); }
.lc-quiz .lc-option.lc-tapped { border-color: var(--lc-a); }
.lc-nth { flex: none; width: 26px; height: 26px; border-radius: 50%; background: var(--lc-a); color: var(--lc-on); font-size: 15px; line-height: 26px; text-align: center; }
.lc-ordered { margin: 0; padding-left: 26px; display: grid; gap: 4px; font-size: 16px; }
.lc .lc-ordered.lc-mine { padding-left: 34px; font: inherit; font-size: 16px; }
.lc-quiz .lc-why { font-size: 17px; }
.lc-pairs :is(.lc-code, .lc-worked, .lc-figure) { margin-top: 8px; }
.lc-quiz .lc-pairs { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }

@media (max-width: 720px) {
  .lc-quiz .lc-title { padding: 104px 16px 12px; }
  .lc-path { left: 16px; right: auto; top: 58px; bottom: auto; }
  .lc-path li { width: 32px; height: 32px; margin-left: 16px; }
  .lc-path li:first-child { margin-left: 0; }
  .lc-path li + li::before { width: 16px; }
  .lc-quiz.lc-begun .lc-path { display: none; }
  .lc-quiz .lc-stage, .lc-quiz .lc-pairs { grid-template-columns: minmax(0, 1fr); }
  .lc-quiz .lc-code { font-size: 14px; }
  .lc-quiz .lc-question { font-size: 20px; }
  .lc-quiz .lc-long-q { font-size: 17px; }
}
/* lesson-quiz-css:end */
```
