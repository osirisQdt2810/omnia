# IELTS Reading

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "ielts-reading",
  "title": "IELTS Reading",
  "summary": "IELTS Academic Reading in one note type. A paragraph note makes three cards that open one after another: Gist (which heading fits the paragraph), Spot (tap the words that say what a statement says) and Judge (TRUE, FALSE or NOT GIVEN). An exam note makes one Exam card: a whole passage and its questions on a clock, laid out like the computer-delivered test, marked for you. No notes are included: add your own. Not affiliated with or endorsed by the IELTS partners.",
  "summaries": {
    "vi": "IELTS Academic Reading trong một note type. Một note đoạn văn tạo ba thẻ lần lượt mở ra: Gist (tiêu đề nào hợp với đoạn văn), Spot (chạm vào những từ nói cùng ý với một câu) và Judge (TRUE, FALSE hay NOT GIVEN). Một note bài thi tạo một thẻ Exam: cả một bài đọc cùng các câu hỏi, có đồng hồ đếm giờ, trình bày như bài thi trên máy tính, và được chấm sẵn cho bạn. Mẫu không kèm note nào: hãy thêm note của bạn. Không liên kết với, cũng không được các đối tác IELTS chứng thực."
  },
  "version": "1.1.0",
  "quick_asks": [
    {
      "id": "why_heading",
      "name": {
        "en": "Why this heading",
        "vi": "Vì sao là tiêu đề này"
      },
      "text": "This is an IELTS Reading paragraph: {{Text}}. Its heading is “{{Heading}}”. In short bullets, tell me: the paragraph's main idea in one sentence of at most ten words; which sentence carries it and why; which words in the paragraph could pull a reader towards a wrong heading; and how to tell a main idea from a detail here. Keep it short: a list, not an essay.",
      "cards": [
        "Gist"
      ]
    },
    {
      "id": "how_paraphrased",
      "name": {
        "en": "How it is paraphrased",
        "vi": "Diễn đạt lại thế nào"
      },
      "text": "The IELTS Reading paragraph says: {{Text}}. The paraphrase says: {{Paraphrase}}. For each matching pair of phrases, give a bullet with the two phrases, what changed (a synonym, another word form, active to passive, a general word for a precise one), and one more way to say the same thing. End with the change that is hardest to spot. Keep it short.",
      "cards": [
        "Spot"
      ]
    },
    {
      "id": "why_answer",
      "name": {
        "en": "Why not the other answers",
        "vi": "Vì sao không phải đáp án khác"
      },
      "text": "In IELTS Reading, the statement is “{{Statement}}” and the answer is {{Answer}}. The paragraph: {{Text}}. The evidence: {{Evidence}}. In short bullets, tell me which words of the statement to check against the paragraph, why the answer is right, in one sentence, and why each of the other two answers is wrong. Then change the statement as little as possible to make each of those other answers right.",
      "cards": [
        "Judge"
      ]
    },
    {
      "id": "quiz_me",
      "name": {
        "en": "Quiz me on this paragraph",
        "vi": "Đố tôi về đoạn này"
      },
      "text": "Quiz me on this IELTS Reading paragraph: {{Text}}. Write one new statement about it for me to judge TRUE, FALSE or NOT GIVEN, in other words than the paragraph's, and mix the three answers from one question to the next. Do not reuse this statement: {{Statement}}. Ask only that one question and do not give its solution. When I reply, tell me in one sentence whether I am right, and which words of the paragraph show it, then give the next one, a little harder.",
      "cards": [
        "Gist",
        "Spot",
        "Judge"
      ],
      "remember": false
    }
  ],
  "changes": [
    {
      "version": "1.1.0",
      "en": [
        "Four quick asks for the Assistant's panel: press 💬 while reviewing to see why a heading fits, how a phrase is paraphrased, why the other answers are wrong, or to be quizzed on the paragraph.",
        "They are yours to edit or delete in the Assistant, under Quick asks; an update never brings one back."
      ],
      "vi": [
        "Bốn câu hỏi nhanh cho bảng của Trợ lý: nhấn 💬 khi đang ôn để xem vì sao tiêu đề đó hợp, một cụm được diễn đạt lại thế nào, vì sao các đáp án khác sai, hoặc để Trợ lý đố bạn về đoạn văn.",
        "Bạn sửa hay xóa chúng tùy ý trong Trợ lý, mục Câu hỏi nhanh; bản cập nhật không thêm lại câu đã xóa."
      ]
    },
    {
      "version": "1.0.1",
      "en": [
        "Internal rename; nothing to do."
      ],
      "vi": [
        "Đổi tên nội bộ; bạn không cần làm gì."
      ]
    },
    {
      "version": "1.0.0",
      "en": [
        "First version: Gist, Spot and Judge cards train one paragraph at a time, and an Exam card sits a whole passage on a clock, as on the computer test."
      ],
      "vi": [
        "Phiên bản đầu tiên: các thẻ Gist, Spot và Judge luyện từng đoạn văn một, và thẻ Exam cho bạn làm cả một bài đọc có tính giờ, như khi thi trên máy tính."
      ]
    }
  ],
  "memory_stage": {
    "unlock_stability_days": 10,
    "unlock_retrievability": 0.85,
    "daily_unlock_cap": 10,
    "templates": {
      "Gist": {
        "answer_field": "Heading",
        "group_field": "Passage",
        "distinct_field": "Para",
        "forms": {
          "choice": true,
          "cue": false,
          "type": false
        }
      },
      "Spot": {
        "unlocks_after": "Gist"
      },
      "Judge": {
        "unlocks_after": "Spot"
      }
    }
  },
  "settings": {
    "answer_grading": {
      "cards": {
        "Gist": {
          "choice_slow_seconds": 45
        },
        "Spot": {
          "choice_slow_seconds": 30
        },
        "Judge": {
          "choice_slow_seconds": 60
        },
        "Exam": {
          "choice_good_from": 0.8,
          "choice_hard_from": 0.65,
          "choice_slow_seconds": 0
        }
      }
    },
    "voice_answer": {
      "off": [
        ""
      ]
    },
    "auto_flip": {
      "off": [
        ""
      ]
    }
  },
  "recommended": [
    {
      "card": "Gist, Spot, Judge",
      "feature": "Memory Stages",
      "setting": "On (set up by Install): Gist asks a pick among the passage's other headings; Spot opens after Gist, Judge after Spot. For this note type: secure at 10 days and 85%, 10 notes unlocked a day",
      "why": "It asks Gist as a choice and opens each paragraph's next card once the one before is secure."
    },
    {
      "card": "Gist, Spot, Judge",
      "feature": "Answer Grading",
      "setting": "On; Slower than 45 s on Gist, 30 s on Spot, 60 s on Judge",
      "why": "Its Choice section grades the heading picked, the pairs found and the TRUE / FALSE / NOT GIVEN answer."
    },
    {
      "card": "Exam",
      "feature": "Answer Grading",
      "setting": "For the Exam card: Good from 80%, Hard from 65%, Slower than 0 (off)",
      "why": "A passage is graded by the share it got right; twenty minutes is never slow."
    },
    {
      "card": "All cards",
      "feature": "Voice Answer",
      "setting": "Off for this note type",
      "why": "Reading cards are answered by tap or key, at a desk."
    },
    {
      "card": "All cards",
      "feature": "Auto Flip",
      "setting": "Off for this note type",
      "why": "A passage needs its reading time; the quiz cards turn over by themselves."
    },
    {
      "card": "All cards",
      "feature": "Overdue Guard",
      "setting": "On",
      "why": "After a long break it lowers a grade, unless it came from a trusted answer (a pick or a quiz)."
    },
    {
      "card": "All cards",
      "feature": "Grading Status",
      "setting": "Label shown",
      "why": "It shows who set each grade."
    },
    {
      "card": "All cards",
      "feature": "Deck options",
      "setting": "FSRS on, desired retention 0.85; Gist, Spot and Judge in IELTS::2 Reading::1 Learning, the Exam in IELTS::2 Reading::2 Exam",
      "why": "The IELTS bundle's Study Path opens an Exam once most of its section's Gist cards are secure."
    }
  ]
}
```

## Note type

```json note-type
{
  "name": "IELTS Reading",
  "fields": [
    "ID",
    "Kind",
    "Passage",
    "Title",
    "Para",
    "Text",
    "Heading",
    "KeySentence",
    "Paraphrase",
    "Pairs",
    "Statement",
    "Scale",
    "Answer",
    "Evidence",
    "Why",
    "ExamCard",
    "Test",
    "Section",
    "Paragraphs",
    "Figure",
    "Questions",
    "Answers",
    "VI",
    "Source",
    "Verified"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Gist

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    SOFT_SECONDS: 45   // the clock turns amber after this long (the test leaves about a minute a question)
  };
  /* ===== end of settings ===== */
</script>
{{#Heading}}
<div class="ie ie-reading" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Reading</span><span class="ie-chip ie-kind">Matching headings</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  {{#Title}}<div class="ie-title">{{Title}}</div>{{/Title}}
  <div class="ie-para"><span class="ie-letter">{{Para}}</span><div class="ie-passage ie-text">{{Text}}</div></div>
  <div class="ie-ask">{{#Para}}Which heading fits paragraph {{Para}}?{{/Para}}{{^Para}}Which heading fits this paragraph?{{/Para}}</div>
  <div class="ie-foot"><span>Say its main idea in a few words, then pick a heading or flip.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div></div>
<script>
/* ielts-kit:begin */
/* IELTS card kit: what every IELTS card side does the same way. Copy this block byte for byte
   into every side of every IELTS card template, before any other IELTS script (a side shown
   alone, in a preview or another app, still has it). It works without Omnia: every pycmd call
   is behind typeof pycmd, and window.omniaCard (Omnia's card facts) is optional.
   Fields are read from the side's hidden data block, one element per field with the id
   ie-d-<name> (lower case): raw() is its text, html() its HTML (for a field whose lines or
   inline tags matter). Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.IELTSKit = (function () {
  var K = {onKey: null};
  var STORE = "ielts.last";

  K.live = function () {
    return typeof pycmd === "function";
  };
  K.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  K.button = function (parent, cls, text, onClick) {
    var b = K.el(parent, "button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* A field's text, the editor's non-breaking spaces as plain ones. */
  K.raw = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.textContent).replace(/\u00a0/g, " ").trim() : "";
  };
  /* A field's HTML as the browser holds it. A ">" in its text comes back as "&gt;"; it is put
     back, so a flow-chart's " > " reads as stored. */
  K.html = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.innerHTML || "").replace(/&gt;/g, ">") : "";
  };
  /* A || list field's parts, trimmed; blanks kept when keepBlank (an Exam's per-question list). */
  K.parts = function (text, keepBlank) {
    var parts = String(text || "").split("||").map(function (s) { return s.trim(); });
    return keepBlank ? parts : parts.filter(Boolean);
  };
  /* What Omnia tells the template about the card on screen, or null (no Omnia, a preview). */
  K.card = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note (its ID field). */
  K.key = function () {
    var m = K.card();
    return m ? "card:" + m.card_id : "note:" + K.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page), with
     sessionStorage for apps that load the back as a new page. */
  K.save = function (state) {
    window.__ieLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  K.load = function () {
    var key = K.key(), state = window.__ieLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* What lasts between reviews on this device (an Exam's last time), keyed by the card. */
  K.remember = function (name, value) {
    var key = "ielts." + name + "." + K.key();
    try {
      var before = window.localStorage.getItem(key);
      if (value !== undefined) window.localStorage.setItem(key, String(value));
      return before;
    } catch (e) { return null; }
  };
  /* The score to Omnia's answer events (Answer Grading grades the card from it), sent as the
     compact quiz message whose name the caller passes. Omnia tells a card that runs its own
     quiz by that name in the card's template, so the name stands only in a template that
     reports, never in this kit (Memory Stages would leave a card that only shares the kit to
     a quiz it does not have). The message names the card, so a late report never grades
     another. done(ease) is told the grade Omnia gave (0: none). */
  K.report = function (message, correct, total, elapsedMs, done) {
    if (!K.live()) return false;
    var m = K.card();
    message += ":" + correct + ":" + total + ":" + Math.max(0, Math.round(elapsedMs)) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        if (done) done(reply && reply.ok ? reply.ease || 0 : 0);
      });
    } catch (e) { return false; }
    return true;
  };
  /* Turn the card over after ms, unless it has left the screen (root). */
  K.flip = function (root, ms) {
    if (!K.live()) return;
    setTimeout(function () {
      if (root.isConnected) pycmd("ans");
    }, ms || 0);
  };
  K.EASE = ["", "Again", "Hard", "Good", "Easy"];
  /* m:ss of a duration in ms (negative: "+m:ss" over). */
  K.fmt = function (ms) {
    var over = ms < 0, s = Math.floor(Math.abs(ms) / 1000);
    var text = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    return over ? "+" + text : text;
  };
  /* A countdown in el from seconds. Soft: past zero it counts on in amber ("+0:07"). Hard: amber
     from amberMs left, then up() at zero. Stops when el leaves the screen. */
  K.clock = function (el, seconds, opts) {
    var o = opts || {}, started = Date.now(), total = seconds * 1000, stopped = false;
    function tick() {
      if (stopped || !el.isConnected) return;
      var left = total - (Date.now() - started);
      if (!o.soft && left <= 0) {
        el.textContent = (o.prefix || "") + "0:00";
        el.classList.add("ie-time-up");
        stopped = true;
        if (o.up) o.up();
        return;
      }
      el.textContent = (o.prefix || "") + K.fmt(left);
      el.classList.toggle("ie-amber", left <= (o.soft ? 0 : o.amberMs || 0));
      setTimeout(tick, 1000);
    }
    tick();
    return {
      stop: function () { stopped = true; },
      elapsed: function () { return Date.now() - started; }
    };
  };
  /* Keys for the card in root: fn(key, event) returns true when it used the key. One listener
     for the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, and leaves a key typed into a box alone unless boxes is set. */
  K.keys = function (root, fn, boxes) {
    K.onKey = fn ? {root: root, fn: fn, boxes: !!boxes} : null;
  };
  if (!window.__ieKeysBound) {
    window.__ieKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.IELTSKit && window.IELTSKit.onKey;
      var tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (!hook.boxes && (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT")) return;
      if (hook.fn(ev.key, ev)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what the card declares
     (kind "choice": options as shown) and posts an "omnia-voice" event, applied as a tap or a
     key would be. One listener per page, pointed at the card on screen. */
  K.voice = function (root, kind, options, apply) {
    if (!K.live()) return;
    var m = K.card(), card = m ? m.card_id : null, data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.ieVoice = function (d) {
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && d.understood) apply(d);
    };
    if (!window.ieVoiceListening) {
      window.ieVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ieVoice) window.ieVoice(ev.detail || {});
      });
    }
  };
  /* The band chip from a band::7.5 tag (none: no chip). */
  K.band = function (chip) {
    if (!chip) return;
    var m = /(?:^|\s)band::(\d(?:\.5)?)(?=\s|$)/i.exec(K.raw("tags"));
    if (m) {
      chip.textContent = "band " + m[1];
      chip.classList.remove("ie-hide");
    }
  };
  /* Wrap the first stretch of root's text that reads needle (case, spacing and line breaks
     aside) in <mark class=cls>, across inline tags; the first mark, or null when not found. */
  K.mark = function (root, needle, cls) {
    var want = String(needle || "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
    if (!want || !root) return null;
    var flat = "", at = [];
    (function walk(node) {
      var kids = node.childNodes || [];
      for (var i = 0; i < kids.length; i++) {
        var kid = kids[i];
        if (kid.nodeType === 3) {
          var s = kid.nodeValue || "";
          for (var j = 0; j < s.length; j++) {
            var c = /[\s\u00a0]/.test(s.charAt(j)) ? " " : s.charAt(j).toLowerCase();
            if (c.length !== 1) c = s.charAt(j);
            if (c === " " && (!flat || flat.charAt(flat.length - 1) === " ")) continue;
            flat += c;
            at.push([kid, j]);
          }
        } else if (kid.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(kid.tagName)) {
          walk(kid);
        }
      }
    })(root);
    var start = flat.indexOf(want);
    if (start < 0) return null;
    var runs = [];
    for (var k = start; k < start + want.length; k++) {
      var last = runs[runs.length - 1];
      if (last && last.node === at[k][0]) last.to = at[k][1] + 1;
      else runs.push({node: at[k][0], from: at[k][1], to: at[k][1] + 1});
    }
    var first = null;
    runs.forEach(function (run) {
      var text = run.node.nodeValue, parent = run.node.parentNode;
      var mark = document.createElement("mark");
      mark.className = cls;
      mark.appendChild(document.createTextNode(text.slice(run.from, run.to)));
      var before = text.slice(0, run.from), after = text.slice(run.to);
      if (before) parent.insertBefore(document.createTextNode(before), run.node);
      parent.insertBefore(mark, run.node);
      if (after) parent.insertBefore(document.createTextNode(after), run.node);
      parent.removeChild(run.node);
      first = first || mark;
    });
    return first;
  };
  /* Undo mark(): every <mark class=cls> in root gives its text back. */
  K.unmark = function (root, cls) {
    var marks = root.querySelectorAll("mark." + cls);
    for (var i = 0; i < marks.length; i++) {
      var mark = marks[i], parent = mark.parentNode;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
    }
  };
  /* Bring el into view, gently where the browser can. */
  K.show = function (el) {
    if (el && el.scrollIntoView) {
      try {
        el.scrollIntoView({block: "center", behavior: "smooth"});
      } catch (e) { el.scrollIntoView(); }
    }
  };
  return K;
})();
window.IELTSKit.band(document.getElementById("ie-band"));
/* ielts-kit:end */
</script>
<script>
/* Gist front: the paragraph and a soft clock. With Omnia, Memory Stages draws the headings to
   pick from (the passage's other headings) below the card and grades the pick. */
(function () {
  var K = window.IELTSKit, clock = document.getElementById("ie-clock");
  if (K && clock) K.clock(clock, CFG.SOFT_SECONDS, {soft: true, prefix: "⏱ "});
})();
</script>
{{/Heading}}
```

```html back
<div class="ie ie-reading ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Reading</span><span class="ie-chip ie-kind">Matching headings</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-label">{{#Para}}Paragraph {{Para}}: its heading{{/Para}}{{^Para}}Its heading{{/Para}}</div>
  <div class="ie-answer">{{Heading}}</div>
  <div class="ie-para"><span class="ie-letter">{{Para}}</span><div class="ie-passage ie-text" id="ie-text">{{Text}}</div></div>
  {{#Why}}<div class="ie-why">{{Why}}</div>{{/Why}}
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>The sentence that carries the main idea is marked.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-keysentence">{{KeySentence}}</div></div>
<script>
/* ielts-kit:begin */
/* IELTS card kit: what every IELTS card side does the same way. Copy this block byte for byte
   into every side of every IELTS card template, before any other IELTS script (a side shown
   alone, in a preview or another app, still has it). It works without Omnia: every pycmd call
   is behind typeof pycmd, and window.omniaCard (Omnia's card facts) is optional.
   Fields are read from the side's hidden data block, one element per field with the id
   ie-d-<name> (lower case): raw() is its text, html() its HTML (for a field whose lines or
   inline tags matter). Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.IELTSKit = (function () {
  var K = {onKey: null};
  var STORE = "ielts.last";

  K.live = function () {
    return typeof pycmd === "function";
  };
  K.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  K.button = function (parent, cls, text, onClick) {
    var b = K.el(parent, "button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* A field's text, the editor's non-breaking spaces as plain ones. */
  K.raw = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.textContent).replace(/\u00a0/g, " ").trim() : "";
  };
  /* A field's HTML as the browser holds it. A ">" in its text comes back as "&gt;"; it is put
     back, so a flow-chart's " > " reads as stored. */
  K.html = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.innerHTML || "").replace(/&gt;/g, ">") : "";
  };
  /* A || list field's parts, trimmed; blanks kept when keepBlank (an Exam's per-question list). */
  K.parts = function (text, keepBlank) {
    var parts = String(text || "").split("||").map(function (s) { return s.trim(); });
    return keepBlank ? parts : parts.filter(Boolean);
  };
  /* What Omnia tells the template about the card on screen, or null (no Omnia, a preview). */
  K.card = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note (its ID field). */
  K.key = function () {
    var m = K.card();
    return m ? "card:" + m.card_id : "note:" + K.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page), with
     sessionStorage for apps that load the back as a new page. */
  K.save = function (state) {
    window.__ieLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  K.load = function () {
    var key = K.key(), state = window.__ieLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* What lasts between reviews on this device (an Exam's last time), keyed by the card. */
  K.remember = function (name, value) {
    var key = "ielts." + name + "." + K.key();
    try {
      var before = window.localStorage.getItem(key);
      if (value !== undefined) window.localStorage.setItem(key, String(value));
      return before;
    } catch (e) { return null; }
  };
  /* The score to Omnia's answer events (Answer Grading grades the card from it), sent as the
     compact quiz message whose name the caller passes. Omnia tells a card that runs its own
     quiz by that name in the card's template, so the name stands only in a template that
     reports, never in this kit (Memory Stages would leave a card that only shares the kit to
     a quiz it does not have). The message names the card, so a late report never grades
     another. done(ease) is told the grade Omnia gave (0: none). */
  K.report = function (message, correct, total, elapsedMs, done) {
    if (!K.live()) return false;
    var m = K.card();
    message += ":" + correct + ":" + total + ":" + Math.max(0, Math.round(elapsedMs)) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        if (done) done(reply && reply.ok ? reply.ease || 0 : 0);
      });
    } catch (e) { return false; }
    return true;
  };
  /* Turn the card over after ms, unless it has left the screen (root). */
  K.flip = function (root, ms) {
    if (!K.live()) return;
    setTimeout(function () {
      if (root.isConnected) pycmd("ans");
    }, ms || 0);
  };
  K.EASE = ["", "Again", "Hard", "Good", "Easy"];
  /* m:ss of a duration in ms (negative: "+m:ss" over). */
  K.fmt = function (ms) {
    var over = ms < 0, s = Math.floor(Math.abs(ms) / 1000);
    var text = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    return over ? "+" + text : text;
  };
  /* A countdown in el from seconds. Soft: past zero it counts on in amber ("+0:07"). Hard: amber
     from amberMs left, then up() at zero. Stops when el leaves the screen. */
  K.clock = function (el, seconds, opts) {
    var o = opts || {}, started = Date.now(), total = seconds * 1000, stopped = false;
    function tick() {
      if (stopped || !el.isConnected) return;
      var left = total - (Date.now() - started);
      if (!o.soft && left <= 0) {
        el.textContent = (o.prefix || "") + "0:00";
        el.classList.add("ie-time-up");
        stopped = true;
        if (o.up) o.up();
        return;
      }
      el.textContent = (o.prefix || "") + K.fmt(left);
      el.classList.toggle("ie-amber", left <= (o.soft ? 0 : o.amberMs || 0));
      setTimeout(tick, 1000);
    }
    tick();
    return {
      stop: function () { stopped = true; },
      elapsed: function () { return Date.now() - started; }
    };
  };
  /* Keys for the card in root: fn(key, event) returns true when it used the key. One listener
     for the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, and leaves a key typed into a box alone unless boxes is set. */
  K.keys = function (root, fn, boxes) {
    K.onKey = fn ? {root: root, fn: fn, boxes: !!boxes} : null;
  };
  if (!window.__ieKeysBound) {
    window.__ieKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.IELTSKit && window.IELTSKit.onKey;
      var tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (!hook.boxes && (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT")) return;
      if (hook.fn(ev.key, ev)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what the card declares
     (kind "choice": options as shown) and posts an "omnia-voice" event, applied as a tap or a
     key would be. One listener per page, pointed at the card on screen. */
  K.voice = function (root, kind, options, apply) {
    if (!K.live()) return;
    var m = K.card(), card = m ? m.card_id : null, data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.ieVoice = function (d) {
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && d.understood) apply(d);
    };
    if (!window.ieVoiceListening) {
      window.ieVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ieVoice) window.ieVoice(ev.detail || {});
      });
    }
  };
  /* The band chip from a band::7.5 tag (none: no chip). */
  K.band = function (chip) {
    if (!chip) return;
    var m = /(?:^|\s)band::(\d(?:\.5)?)(?=\s|$)/i.exec(K.raw("tags"));
    if (m) {
      chip.textContent = "band " + m[1];
      chip.classList.remove("ie-hide");
    }
  };
  /* Wrap the first stretch of root's text that reads needle (case, spacing and line breaks
     aside) in <mark class=cls>, across inline tags; the first mark, or null when not found. */
  K.mark = function (root, needle, cls) {
    var want = String(needle || "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
    if (!want || !root) return null;
    var flat = "", at = [];
    (function walk(node) {
      var kids = node.childNodes || [];
      for (var i = 0; i < kids.length; i++) {
        var kid = kids[i];
        if (kid.nodeType === 3) {
          var s = kid.nodeValue || "";
          for (var j = 0; j < s.length; j++) {
            var c = /[\s\u00a0]/.test(s.charAt(j)) ? " " : s.charAt(j).toLowerCase();
            if (c.length !== 1) c = s.charAt(j);
            if (c === " " && (!flat || flat.charAt(flat.length - 1) === " ")) continue;
            flat += c;
            at.push([kid, j]);
          }
        } else if (kid.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(kid.tagName)) {
          walk(kid);
        }
      }
    })(root);
    var start = flat.indexOf(want);
    if (start < 0) return null;
    var runs = [];
    for (var k = start; k < start + want.length; k++) {
      var last = runs[runs.length - 1];
      if (last && last.node === at[k][0]) last.to = at[k][1] + 1;
      else runs.push({node: at[k][0], from: at[k][1], to: at[k][1] + 1});
    }
    var first = null;
    runs.forEach(function (run) {
      var text = run.node.nodeValue, parent = run.node.parentNode;
      var mark = document.createElement("mark");
      mark.className = cls;
      mark.appendChild(document.createTextNode(text.slice(run.from, run.to)));
      var before = text.slice(0, run.from), after = text.slice(run.to);
      if (before) parent.insertBefore(document.createTextNode(before), run.node);
      parent.insertBefore(mark, run.node);
      if (after) parent.insertBefore(document.createTextNode(after), run.node);
      parent.removeChild(run.node);
      first = first || mark;
    });
    return first;
  };
  /* Undo mark(): every <mark class=cls> in root gives its text back. */
  K.unmark = function (root, cls) {
    var marks = root.querySelectorAll("mark." + cls);
    for (var i = 0; i < marks.length; i++) {
      var mark = marks[i], parent = mark.parentNode;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
    }
  };
  /* Bring el into view, gently where the browser can. */
  K.show = function (el) {
    if (el && el.scrollIntoView) {
      try {
        el.scrollIntoView({block: "center", behavior: "smooth"});
      } catch (e) { el.scrollIntoView(); }
    }
  };
  return K;
})();
window.IELTSKit.band(document.getElementById("ie-band"));
/* ielts-kit:end */
</script>
<script>
/* Gist back: the key sentence marked in the paragraph. */
(function () {
  var K = window.IELTSKit, text = document.getElementById("ie-text");
  if (K && text) K.mark(text, K.raw("keysentence"), "ie-keyline");
})();
</script>
```

### Spot

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    SOFT_SECONDS: 30,     // the clock turns amber after this long
    SPARE_TAPS: 2,        // taps on words that say none of it before the card ends
    FLIP_AFTER_MS: 1500   // the card turns over this long after the last pair (or 0)
  };
  /* ===== end of settings ===== */
</script>
{{#Paraphrase}}
<div class="ie ie-reading" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Reading</span><span class="ie-chip ie-kind">Spot the paraphrase</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-focus" id="ie-phrase">{{Paraphrase}}</div>
  <div class="ie-ask">Tap where the paragraph says each underlined part.</div>
  <div class="ie-para"><span class="ie-letter">{{Para}}</span><div class="ie-passage ie-text" id="ie-text">{{Text}}</div></div>
  <div class="ie-row" id="ie-row"><span class="ie-status" id="ie-status"></span></div>
  <div class="ie-foot"><span id="ie-how">Tap the words · 0 = I can't find it</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-pairs">{{Pairs}}</div></div>
<script>
/* ielts-kit:begin */
/* IELTS card kit: what every IELTS card side does the same way. Copy this block byte for byte
   into every side of every IELTS card template, before any other IELTS script (a side shown
   alone, in a preview or another app, still has it). It works without Omnia: every pycmd call
   is behind typeof pycmd, and window.omniaCard (Omnia's card facts) is optional.
   Fields are read from the side's hidden data block, one element per field with the id
   ie-d-<name> (lower case): raw() is its text, html() its HTML (for a field whose lines or
   inline tags matter). Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.IELTSKit = (function () {
  var K = {onKey: null};
  var STORE = "ielts.last";

  K.live = function () {
    return typeof pycmd === "function";
  };
  K.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  K.button = function (parent, cls, text, onClick) {
    var b = K.el(parent, "button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* A field's text, the editor's non-breaking spaces as plain ones. */
  K.raw = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.textContent).replace(/\u00a0/g, " ").trim() : "";
  };
  /* A field's HTML as the browser holds it. A ">" in its text comes back as "&gt;"; it is put
     back, so a flow-chart's " > " reads as stored. */
  K.html = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.innerHTML || "").replace(/&gt;/g, ">") : "";
  };
  /* A || list field's parts, trimmed; blanks kept when keepBlank (an Exam's per-question list). */
  K.parts = function (text, keepBlank) {
    var parts = String(text || "").split("||").map(function (s) { return s.trim(); });
    return keepBlank ? parts : parts.filter(Boolean);
  };
  /* What Omnia tells the template about the card on screen, or null (no Omnia, a preview). */
  K.card = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note (its ID field). */
  K.key = function () {
    var m = K.card();
    return m ? "card:" + m.card_id : "note:" + K.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page), with
     sessionStorage for apps that load the back as a new page. */
  K.save = function (state) {
    window.__ieLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  K.load = function () {
    var key = K.key(), state = window.__ieLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* What lasts between reviews on this device (an Exam's last time), keyed by the card. */
  K.remember = function (name, value) {
    var key = "ielts." + name + "." + K.key();
    try {
      var before = window.localStorage.getItem(key);
      if (value !== undefined) window.localStorage.setItem(key, String(value));
      return before;
    } catch (e) { return null; }
  };
  /* The score to Omnia's answer events (Answer Grading grades the card from it), sent as the
     compact quiz message whose name the caller passes. Omnia tells a card that runs its own
     quiz by that name in the card's template, so the name stands only in a template that
     reports, never in this kit (Memory Stages would leave a card that only shares the kit to
     a quiz it does not have). The message names the card, so a late report never grades
     another. done(ease) is told the grade Omnia gave (0: none). */
  K.report = function (message, correct, total, elapsedMs, done) {
    if (!K.live()) return false;
    var m = K.card();
    message += ":" + correct + ":" + total + ":" + Math.max(0, Math.round(elapsedMs)) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        if (done) done(reply && reply.ok ? reply.ease || 0 : 0);
      });
    } catch (e) { return false; }
    return true;
  };
  /* Turn the card over after ms, unless it has left the screen (root). */
  K.flip = function (root, ms) {
    if (!K.live()) return;
    setTimeout(function () {
      if (root.isConnected) pycmd("ans");
    }, ms || 0);
  };
  K.EASE = ["", "Again", "Hard", "Good", "Easy"];
  /* m:ss of a duration in ms (negative: "+m:ss" over). */
  K.fmt = function (ms) {
    var over = ms < 0, s = Math.floor(Math.abs(ms) / 1000);
    var text = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    return over ? "+" + text : text;
  };
  /* A countdown in el from seconds. Soft: past zero it counts on in amber ("+0:07"). Hard: amber
     from amberMs left, then up() at zero. Stops when el leaves the screen. */
  K.clock = function (el, seconds, opts) {
    var o = opts || {}, started = Date.now(), total = seconds * 1000, stopped = false;
    function tick() {
      if (stopped || !el.isConnected) return;
      var left = total - (Date.now() - started);
      if (!o.soft && left <= 0) {
        el.textContent = (o.prefix || "") + "0:00";
        el.classList.add("ie-time-up");
        stopped = true;
        if (o.up) o.up();
        return;
      }
      el.textContent = (o.prefix || "") + K.fmt(left);
      el.classList.toggle("ie-amber", left <= (o.soft ? 0 : o.amberMs || 0));
      setTimeout(tick, 1000);
    }
    tick();
    return {
      stop: function () { stopped = true; },
      elapsed: function () { return Date.now() - started; }
    };
  };
  /* Keys for the card in root: fn(key, event) returns true when it used the key. One listener
     for the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, and leaves a key typed into a box alone unless boxes is set. */
  K.keys = function (root, fn, boxes) {
    K.onKey = fn ? {root: root, fn: fn, boxes: !!boxes} : null;
  };
  if (!window.__ieKeysBound) {
    window.__ieKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.IELTSKit && window.IELTSKit.onKey;
      var tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (!hook.boxes && (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT")) return;
      if (hook.fn(ev.key, ev)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what the card declares
     (kind "choice": options as shown) and posts an "omnia-voice" event, applied as a tap or a
     key would be. One listener per page, pointed at the card on screen. */
  K.voice = function (root, kind, options, apply) {
    if (!K.live()) return;
    var m = K.card(), card = m ? m.card_id : null, data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.ieVoice = function (d) {
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && d.understood) apply(d);
    };
    if (!window.ieVoiceListening) {
      window.ieVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ieVoice) window.ieVoice(ev.detail || {});
      });
    }
  };
  /* The band chip from a band::7.5 tag (none: no chip). */
  K.band = function (chip) {
    if (!chip) return;
    var m = /(?:^|\s)band::(\d(?:\.5)?)(?=\s|$)/i.exec(K.raw("tags"));
    if (m) {
      chip.textContent = "band " + m[1];
      chip.classList.remove("ie-hide");
    }
  };
  /* Wrap the first stretch of root's text that reads needle (case, spacing and line breaks
     aside) in <mark class=cls>, across inline tags; the first mark, or null when not found. */
  K.mark = function (root, needle, cls) {
    var want = String(needle || "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
    if (!want || !root) return null;
    var flat = "", at = [];
    (function walk(node) {
      var kids = node.childNodes || [];
      for (var i = 0; i < kids.length; i++) {
        var kid = kids[i];
        if (kid.nodeType === 3) {
          var s = kid.nodeValue || "";
          for (var j = 0; j < s.length; j++) {
            var c = /[\s\u00a0]/.test(s.charAt(j)) ? " " : s.charAt(j).toLowerCase();
            if (c.length !== 1) c = s.charAt(j);
            if (c === " " && (!flat || flat.charAt(flat.length - 1) === " ")) continue;
            flat += c;
            at.push([kid, j]);
          }
        } else if (kid.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(kid.tagName)) {
          walk(kid);
        }
      }
    })(root);
    var start = flat.indexOf(want);
    if (start < 0) return null;
    var runs = [];
    for (var k = start; k < start + want.length; k++) {
      var last = runs[runs.length - 1];
      if (last && last.node === at[k][0]) last.to = at[k][1] + 1;
      else runs.push({node: at[k][0], from: at[k][1], to: at[k][1] + 1});
    }
    var first = null;
    runs.forEach(function (run) {
      var text = run.node.nodeValue, parent = run.node.parentNode;
      var mark = document.createElement("mark");
      mark.className = cls;
      mark.appendChild(document.createTextNode(text.slice(run.from, run.to)));
      var before = text.slice(0, run.from), after = text.slice(run.to);
      if (before) parent.insertBefore(document.createTextNode(before), run.node);
      parent.insertBefore(mark, run.node);
      if (after) parent.insertBefore(document.createTextNode(after), run.node);
      parent.removeChild(run.node);
      first = first || mark;
    });
    return first;
  };
  /* Undo mark(): every <mark class=cls> in root gives its text back. */
  K.unmark = function (root, cls) {
    var marks = root.querySelectorAll("mark." + cls);
    for (var i = 0; i < marks.length; i++) {
      var mark = marks[i], parent = mark.parentNode;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
    }
  };
  /* Bring el into view, gently where the browser can. */
  K.show = function (el) {
    if (el && el.scrollIntoView) {
      try {
        el.scrollIntoView({block: "center", behavior: "smooth"});
      } catch (e) { el.scrollIntoView(); }
    }
  };
  return K;
})();
window.IELTSKit.band(document.getElementById("ie-band"));
/* ielts-kit:end */
</script>
<script>
/* Spot: the statement's _underlined_ parts, the paragraph as words, and where each pair's text
   words stand in it. The same block opens the Spot script of both sides. Pairs reads
   "statement words = text words || ...", pair k for the k-th underlined part; a word matches
   whatever its case and the punctuation around it. */
window.IELTSSpot = (function () {
  var K = window.IELTSKit, T = {};
  function norm(word) {
    return String(word).toLowerCase().replace(/^[^0-9a-z\u00c0-\u024f]+|[^0-9a-z\u00c0-\u024f]+$/g, "");
  }
  /* The statement in el, each _part_ underlined: the underlines, in order. */
  T.phrase = function (el) {
    var text = el.textContent, unders = [];
    el.textContent = "";
    text.split(/_([^_]+)_/).forEach(function (piece, i) {
      if (i % 2) unders.push(K.el(el, "u", "ie-under", piece));
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
    return unders;
  };
  /* The paragraph in el as words to tap (its text; punctuation alone is not a word). */
  T.words = function (el) {
    var text = el.textContent, words = [];
    el.textContent = "";
    text.split(/(\s+)/).forEach(function (piece) {
      if (!piece) return;
      if (/^\s+$/.test(piece) || !norm(piece)) {
        el.appendChild(document.createTextNode(/^\s+$/.test(piece) ? " " : piece));
        return;
      }
      words.push({el: K.el(el, "span", "ie-w", piece), norm: norm(piece)});
    });
    return words;
  };
  /* [{said, text, from, to}]: words[from..to) read the pair's text words; from -1 when the
     paragraph does not hold them. */
  T.pairs = function (words) {
    return K.parts(K.raw("pairs")).map(function (pair) {
      var at = pair.indexOf("="), said = at < 0 ? "" : pair.slice(0, at).trim();
      var text = (at < 0 ? pair : pair.slice(at + 1)).trim(), from = -1;
      var want = text.split(/\s+/).map(norm).filter(Boolean);
      for (var i = 0; want.length && from < 0 && i + want.length <= words.length; i++) {
        var j = 0;
        while (j < want.length && words[i + j].norm === want[j]) j++;
        if (j === want.length) from = i;
      }
      return {said: said, text: text, from: from, to: from < 0 ? -1 : from + want.length};
    });
  };
  /* Light pair k: its words in the paragraph and its underline, with cls. */
  T.light = function (words, unders, pair, k, cls) {
    for (var i = pair.from; i >= 0 && i < pair.to; i++) words[i].el.classList.add(cls);
    if (unders[k]) unders[k].classList.add(cls);
  };
  return T;
})();
</script>
<script>
/* Spot front: tap the words of the paragraph that say what each underlined part says. A tap
   inside a pair's words finds it; a tap on other words is a miss, and past CFG.SPARE_TAPS
   misses (or 0, I can't find it) the card ends. Pairs found / pairs is the score Omnia's Answer
   Grading grades; without Omnia the pairs show and you grade yourself. */
(function () {
  var K = window.IELTSKit, T = window.IELTSSpot, root = document.getElementById("ie-card");
  var text = document.getElementById("ie-text"), phrase = document.getElementById("ie-phrase");
  var status = document.getElementById("ie-status"), row = document.getElementById("ie-row");
  var how = document.getElementById("ie-how");
  if (!K || !T || !root || !text || !phrase || !status || !row || !how) return;
  var unders = T.phrase(phrase), words = T.words(text), pairs = T.pairs(words);
  var asked = pairs.filter(function (p) { return p.from >= 0; }).length, live = K.live();
  var clock = K.clock(document.getElementById("ie-clock"), CFG.SOFT_SECONDS,
    {soft: true, prefix: "⏱ "});
  var state = {key: K.key(), found: pairs.map(function () { return false; }), misses: 0,
    done: false};
  var started = Date.now();
  K.save(state);
  if (!asked) {
    clock.stop();
    status.textContent = "This card needs Pairs whose text words are in the paragraph.";
    how.textContent = "Flip when ready";
    return;
  }
  function found() {
    return state.found.filter(Boolean).length;
  }
  function paint() {
    var spare = CFG.SPARE_TAPS - state.misses;
    status.textContent = found() + " of " + asked + " found" +
      (state.done ? "" : spare > 0 ? " · " + spare + (spare === 1 ? " spare tap" : " spare taps") :
        " · no spare tap");
  }
  function owner(i) {
    for (var k = 0; k < pairs.length; k++) {
      if (pairs[k].from <= i && i < pairs[k].to) return k;
    }
    return -1;
  }
  function tap(i) {
    if (state.done) return;
    var k = owner(i);
    if (k >= 0 && !state.found[k]) {
      state.found[k] = true;
      T.light(words, unders, pairs[k], k, "ie-found");
    } else if (k < 0) {
      words[i].el.classList.add("ie-miss");
      state.misses += 1;
    }
    K.save(state);
    paint();
    if (found() === asked || state.misses > CFG.SPARE_TAPS) finish();
  }
  function finish() {
    if (state.done) return;
    state.done = true;
    state.elapsed = Date.now() - started;
    clock.stop();
    K.keys(root, null);
    root.classList.add("ie-done");
    pairs.forEach(function (pair, k) {
      if (pair.from >= 0 && !state.found[k]) T.light(words, unders, pair, k, "ie-missed");
    });
    paint();
    how.textContent = live ? "" : "Flip to see the pairs, then grade yourself";
    K.save(state);
    K.report("omnia:answer:quiz", found(), asked, state.elapsed, function (ease) {
      state.graded = ease;
      K.save(state);
    });
    K.flip(root, CFG.FLIP_AFTER_MS);
  }
  words.forEach(function (word, i) {
    word.el.addEventListener("click", function () { tap(i); });
  });
  K.button(row, "ie-btn", "0 · I can't find it", finish);
  K.keys(root, function (key) {
    if (key !== "0") return false;
    finish();
    return true;
  });
  paint();
})();
</script>
{{/Paraphrase}}
```

```html back
<div class="ie ie-reading ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Reading</span><span class="ie-chip ie-kind">Spot the paraphrase</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-focus ie-small" id="ie-phrase">{{Paraphrase}}</div>
  <div class="ie-pairs" id="ie-pairs"></div>
  <div class="ie-para"><span class="ie-letter">{{Para}}</span><div class="ie-passage ie-text" id="ie-text">{{Text}}</div></div>
  <div class="ie-grade" id="ie-grade"></div>
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Each pair says the same thing in other words.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-pairs">{{Pairs}}</div></div>
<script>
/* ielts-kit:begin */
/* IELTS card kit: what every IELTS card side does the same way. Copy this block byte for byte
   into every side of every IELTS card template, before any other IELTS script (a side shown
   alone, in a preview or another app, still has it). It works without Omnia: every pycmd call
   is behind typeof pycmd, and window.omniaCard (Omnia's card facts) is optional.
   Fields are read from the side's hidden data block, one element per field with the id
   ie-d-<name> (lower case): raw() is its text, html() its HTML (for a field whose lines or
   inline tags matter). Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.IELTSKit = (function () {
  var K = {onKey: null};
  var STORE = "ielts.last";

  K.live = function () {
    return typeof pycmd === "function";
  };
  K.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  K.button = function (parent, cls, text, onClick) {
    var b = K.el(parent, "button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* A field's text, the editor's non-breaking spaces as plain ones. */
  K.raw = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.textContent).replace(/\u00a0/g, " ").trim() : "";
  };
  /* A field's HTML as the browser holds it. A ">" in its text comes back as "&gt;"; it is put
     back, so a flow-chart's " > " reads as stored. */
  K.html = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.innerHTML || "").replace(/&gt;/g, ">") : "";
  };
  /* A || list field's parts, trimmed; blanks kept when keepBlank (an Exam's per-question list). */
  K.parts = function (text, keepBlank) {
    var parts = String(text || "").split("||").map(function (s) { return s.trim(); });
    return keepBlank ? parts : parts.filter(Boolean);
  };
  /* What Omnia tells the template about the card on screen, or null (no Omnia, a preview). */
  K.card = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note (its ID field). */
  K.key = function () {
    var m = K.card();
    return m ? "card:" + m.card_id : "note:" + K.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page), with
     sessionStorage for apps that load the back as a new page. */
  K.save = function (state) {
    window.__ieLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  K.load = function () {
    var key = K.key(), state = window.__ieLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* What lasts between reviews on this device (an Exam's last time), keyed by the card. */
  K.remember = function (name, value) {
    var key = "ielts." + name + "." + K.key();
    try {
      var before = window.localStorage.getItem(key);
      if (value !== undefined) window.localStorage.setItem(key, String(value));
      return before;
    } catch (e) { return null; }
  };
  /* The score to Omnia's answer events (Answer Grading grades the card from it), sent as the
     compact quiz message whose name the caller passes. Omnia tells a card that runs its own
     quiz by that name in the card's template, so the name stands only in a template that
     reports, never in this kit (Memory Stages would leave a card that only shares the kit to
     a quiz it does not have). The message names the card, so a late report never grades
     another. done(ease) is told the grade Omnia gave (0: none). */
  K.report = function (message, correct, total, elapsedMs, done) {
    if (!K.live()) return false;
    var m = K.card();
    message += ":" + correct + ":" + total + ":" + Math.max(0, Math.round(elapsedMs)) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        if (done) done(reply && reply.ok ? reply.ease || 0 : 0);
      });
    } catch (e) { return false; }
    return true;
  };
  /* Turn the card over after ms, unless it has left the screen (root). */
  K.flip = function (root, ms) {
    if (!K.live()) return;
    setTimeout(function () {
      if (root.isConnected) pycmd("ans");
    }, ms || 0);
  };
  K.EASE = ["", "Again", "Hard", "Good", "Easy"];
  /* m:ss of a duration in ms (negative: "+m:ss" over). */
  K.fmt = function (ms) {
    var over = ms < 0, s = Math.floor(Math.abs(ms) / 1000);
    var text = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    return over ? "+" + text : text;
  };
  /* A countdown in el from seconds. Soft: past zero it counts on in amber ("+0:07"). Hard: amber
     from amberMs left, then up() at zero. Stops when el leaves the screen. */
  K.clock = function (el, seconds, opts) {
    var o = opts || {}, started = Date.now(), total = seconds * 1000, stopped = false;
    function tick() {
      if (stopped || !el.isConnected) return;
      var left = total - (Date.now() - started);
      if (!o.soft && left <= 0) {
        el.textContent = (o.prefix || "") + "0:00";
        el.classList.add("ie-time-up");
        stopped = true;
        if (o.up) o.up();
        return;
      }
      el.textContent = (o.prefix || "") + K.fmt(left);
      el.classList.toggle("ie-amber", left <= (o.soft ? 0 : o.amberMs || 0));
      setTimeout(tick, 1000);
    }
    tick();
    return {
      stop: function () { stopped = true; },
      elapsed: function () { return Date.now() - started; }
    };
  };
  /* Keys for the card in root: fn(key, event) returns true when it used the key. One listener
     for the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, and leaves a key typed into a box alone unless boxes is set. */
  K.keys = function (root, fn, boxes) {
    K.onKey = fn ? {root: root, fn: fn, boxes: !!boxes} : null;
  };
  if (!window.__ieKeysBound) {
    window.__ieKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.IELTSKit && window.IELTSKit.onKey;
      var tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (!hook.boxes && (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT")) return;
      if (hook.fn(ev.key, ev)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what the card declares
     (kind "choice": options as shown) and posts an "omnia-voice" event, applied as a tap or a
     key would be. One listener per page, pointed at the card on screen. */
  K.voice = function (root, kind, options, apply) {
    if (!K.live()) return;
    var m = K.card(), card = m ? m.card_id : null, data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.ieVoice = function (d) {
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && d.understood) apply(d);
    };
    if (!window.ieVoiceListening) {
      window.ieVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ieVoice) window.ieVoice(ev.detail || {});
      });
    }
  };
  /* The band chip from a band::7.5 tag (none: no chip). */
  K.band = function (chip) {
    if (!chip) return;
    var m = /(?:^|\s)band::(\d(?:\.5)?)(?=\s|$)/i.exec(K.raw("tags"));
    if (m) {
      chip.textContent = "band " + m[1];
      chip.classList.remove("ie-hide");
    }
  };
  /* Wrap the first stretch of root's text that reads needle (case, spacing and line breaks
     aside) in <mark class=cls>, across inline tags; the first mark, or null when not found. */
  K.mark = function (root, needle, cls) {
    var want = String(needle || "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
    if (!want || !root) return null;
    var flat = "", at = [];
    (function walk(node) {
      var kids = node.childNodes || [];
      for (var i = 0; i < kids.length; i++) {
        var kid = kids[i];
        if (kid.nodeType === 3) {
          var s = kid.nodeValue || "";
          for (var j = 0; j < s.length; j++) {
            var c = /[\s\u00a0]/.test(s.charAt(j)) ? " " : s.charAt(j).toLowerCase();
            if (c.length !== 1) c = s.charAt(j);
            if (c === " " && (!flat || flat.charAt(flat.length - 1) === " ")) continue;
            flat += c;
            at.push([kid, j]);
          }
        } else if (kid.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(kid.tagName)) {
          walk(kid);
        }
      }
    })(root);
    var start = flat.indexOf(want);
    if (start < 0) return null;
    var runs = [];
    for (var k = start; k < start + want.length; k++) {
      var last = runs[runs.length - 1];
      if (last && last.node === at[k][0]) last.to = at[k][1] + 1;
      else runs.push({node: at[k][0], from: at[k][1], to: at[k][1] + 1});
    }
    var first = null;
    runs.forEach(function (run) {
      var text = run.node.nodeValue, parent = run.node.parentNode;
      var mark = document.createElement("mark");
      mark.className = cls;
      mark.appendChild(document.createTextNode(text.slice(run.from, run.to)));
      var before = text.slice(0, run.from), after = text.slice(run.to);
      if (before) parent.insertBefore(document.createTextNode(before), run.node);
      parent.insertBefore(mark, run.node);
      if (after) parent.insertBefore(document.createTextNode(after), run.node);
      parent.removeChild(run.node);
      first = first || mark;
    });
    return first;
  };
  /* Undo mark(): every <mark class=cls> in root gives its text back. */
  K.unmark = function (root, cls) {
    var marks = root.querySelectorAll("mark." + cls);
    for (var i = 0; i < marks.length; i++) {
      var mark = marks[i], parent = mark.parentNode;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
    }
  };
  /* Bring el into view, gently where the browser can. */
  K.show = function (el) {
    if (el && el.scrollIntoView) {
      try {
        el.scrollIntoView({block: "center", behavior: "smooth"});
      } catch (e) { el.scrollIntoView(); }
    }
  };
  return K;
})();
window.IELTSKit.band(document.getElementById("ie-band"));
/* ielts-kit:end */
</script>
<script>
/* Spot: the statement's _underlined_ parts, the paragraph as words, and where each pair's text
   words stand in it. The same block opens the Spot script of both sides. Pairs reads
   "statement words = text words || ...", pair k for the k-th underlined part; a word matches
   whatever its case and the punctuation around it. */
window.IELTSSpot = (function () {
  var K = window.IELTSKit, T = {};
  function norm(word) {
    return String(word).toLowerCase().replace(/^[^0-9a-z\u00c0-\u024f]+|[^0-9a-z\u00c0-\u024f]+$/g, "");
  }
  /* The statement in el, each _part_ underlined: the underlines, in order. */
  T.phrase = function (el) {
    var text = el.textContent, unders = [];
    el.textContent = "";
    text.split(/_([^_]+)_/).forEach(function (piece, i) {
      if (i % 2) unders.push(K.el(el, "u", "ie-under", piece));
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
    return unders;
  };
  /* The paragraph in el as words to tap (its text; punctuation alone is not a word). */
  T.words = function (el) {
    var text = el.textContent, words = [];
    el.textContent = "";
    text.split(/(\s+)/).forEach(function (piece) {
      if (!piece) return;
      if (/^\s+$/.test(piece) || !norm(piece)) {
        el.appendChild(document.createTextNode(/^\s+$/.test(piece) ? " " : piece));
        return;
      }
      words.push({el: K.el(el, "span", "ie-w", piece), norm: norm(piece)});
    });
    return words;
  };
  /* [{said, text, from, to}]: words[from..to) read the pair's text words; from -1 when the
     paragraph does not hold them. */
  T.pairs = function (words) {
    return K.parts(K.raw("pairs")).map(function (pair) {
      var at = pair.indexOf("="), said = at < 0 ? "" : pair.slice(0, at).trim();
      var text = (at < 0 ? pair : pair.slice(at + 1)).trim(), from = -1;
      var want = text.split(/\s+/).map(norm).filter(Boolean);
      for (var i = 0; want.length && from < 0 && i + want.length <= words.length; i++) {
        var j = 0;
        while (j < want.length && words[i + j].norm === want[j]) j++;
        if (j === want.length) from = i;
      }
      return {said: said, text: text, from: from, to: from < 0 ? -1 : from + want.length};
    });
  };
  /* Light pair k: its words in the paragraph and its underline, with cls. */
  T.light = function (words, unders, pair, k, cls) {
    for (var i = pair.from; i >= 0 && i < pair.to; i++) words[i].el.classList.add(cls);
    if (unders[k]) unders[k].classList.add(cls);
  };
  return T;
})();
</script>
<script>
/* Spot back: the pairs, the ones you found and the ones you missed, lit in the paragraph. */
(function () {
  var K = window.IELTSKit, T = window.IELTSSpot;
  var text = document.getElementById("ie-text"), phrase = document.getElementById("ie-phrase");
  var verdict = document.getElementById("ie-verdict"), list = document.getElementById("ie-pairs");
  var grade = document.getElementById("ie-grade");
  if (!K || !T || !text || !phrase || !verdict || !list || !grade) return;
  var unders = T.phrase(phrase), words = T.words(text), pairs = T.pairs(words);
  var state = K.load(), answered = !!(state && state.done);
  var asked = pairs.filter(function (p) { return p.from >= 0; }).length, found = 0;
  pairs.forEach(function (pair, k) {
    var hit = answered && state.found[k];
    if (hit) found += 1;
    var item = K.el(list, "div", "ie-pair " + (!answered ? "" : hit ? "ie-ok" : "ie-bad"));
    if (answered) K.el(item, "span", "ie-pair-mark", hit ? "✓" : "✗");
    K.el(item, "span", "ie-pair-said", pair.said);
    K.el(item, "span", "ie-pair-arrow", "⇄");
    K.el(item, "span", "ie-pair-text", pair.text);
    T.light(words, unders, pair, k, answered && !hit ? "ie-missed" : "ie-found");
  });
  verdict.textContent = answered ? found + " / " + asked + " found" : "Not answered here: grade yourself";
  verdict.className = "ie-verdict " + (!answered ? "ie-none" : found === asked ? "ie-good" : "ie-wrong");
  if (answered && state.graded) grade.textContent = "Omnia graded this card " + K.EASE[state.graded];
})();
</script>
```

### Judge

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    SOFT_SECONDS: 60,           // the clock turns amber after this long
    FLIP_AFTER_RIGHT_MS: 900,   // a right answer turns the card over after this long
    FLIP_AFTER_WRONG_MS: 2200   // a wrong one after this long, so you can read the answer
  };
  /* ===== end of settings ===== */
</script>
{{#Statement}}
<div class="ie ie-reading" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Reading</span><span class="ie-chip ie-kind" id="ie-kind">True / False / Not given</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-para"><span class="ie-letter">{{Para}}</span><div class="ie-passage ie-text">{{Text}}</div></div>
  <div class="ie-statement">{{Statement}}</div>
  <div class="ie-choices ie-wide" id="ie-choices"></div>
  <div class="ie-result" id="ie-result"></div>
  <div class="ie-foot"><span id="ie-how">Does the paragraph say this?</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-scale">{{Scale}}</div><div id="ie-d-answer">{{Answer}}</div></div>
<script>
/* ielts-kit:begin */
/* IELTS card kit: what every IELTS card side does the same way. Copy this block byte for byte
   into every side of every IELTS card template, before any other IELTS script (a side shown
   alone, in a preview or another app, still has it). It works without Omnia: every pycmd call
   is behind typeof pycmd, and window.omniaCard (Omnia's card facts) is optional.
   Fields are read from the side's hidden data block, one element per field with the id
   ie-d-<name> (lower case): raw() is its text, html() its HTML (for a field whose lines or
   inline tags matter). Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.IELTSKit = (function () {
  var K = {onKey: null};
  var STORE = "ielts.last";

  K.live = function () {
    return typeof pycmd === "function";
  };
  K.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  K.button = function (parent, cls, text, onClick) {
    var b = K.el(parent, "button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* A field's text, the editor's non-breaking spaces as plain ones. */
  K.raw = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.textContent).replace(/\u00a0/g, " ").trim() : "";
  };
  /* A field's HTML as the browser holds it. A ">" in its text comes back as "&gt;"; it is put
     back, so a flow-chart's " > " reads as stored. */
  K.html = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.innerHTML || "").replace(/&gt;/g, ">") : "";
  };
  /* A || list field's parts, trimmed; blanks kept when keepBlank (an Exam's per-question list). */
  K.parts = function (text, keepBlank) {
    var parts = String(text || "").split("||").map(function (s) { return s.trim(); });
    return keepBlank ? parts : parts.filter(Boolean);
  };
  /* What Omnia tells the template about the card on screen, or null (no Omnia, a preview). */
  K.card = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note (its ID field). */
  K.key = function () {
    var m = K.card();
    return m ? "card:" + m.card_id : "note:" + K.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page), with
     sessionStorage for apps that load the back as a new page. */
  K.save = function (state) {
    window.__ieLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  K.load = function () {
    var key = K.key(), state = window.__ieLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* What lasts between reviews on this device (an Exam's last time), keyed by the card. */
  K.remember = function (name, value) {
    var key = "ielts." + name + "." + K.key();
    try {
      var before = window.localStorage.getItem(key);
      if (value !== undefined) window.localStorage.setItem(key, String(value));
      return before;
    } catch (e) { return null; }
  };
  /* The score to Omnia's answer events (Answer Grading grades the card from it), sent as the
     compact quiz message whose name the caller passes. Omnia tells a card that runs its own
     quiz by that name in the card's template, so the name stands only in a template that
     reports, never in this kit (Memory Stages would leave a card that only shares the kit to
     a quiz it does not have). The message names the card, so a late report never grades
     another. done(ease) is told the grade Omnia gave (0: none). */
  K.report = function (message, correct, total, elapsedMs, done) {
    if (!K.live()) return false;
    var m = K.card();
    message += ":" + correct + ":" + total + ":" + Math.max(0, Math.round(elapsedMs)) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        if (done) done(reply && reply.ok ? reply.ease || 0 : 0);
      });
    } catch (e) { return false; }
    return true;
  };
  /* Turn the card over after ms, unless it has left the screen (root). */
  K.flip = function (root, ms) {
    if (!K.live()) return;
    setTimeout(function () {
      if (root.isConnected) pycmd("ans");
    }, ms || 0);
  };
  K.EASE = ["", "Again", "Hard", "Good", "Easy"];
  /* m:ss of a duration in ms (negative: "+m:ss" over). */
  K.fmt = function (ms) {
    var over = ms < 0, s = Math.floor(Math.abs(ms) / 1000);
    var text = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    return over ? "+" + text : text;
  };
  /* A countdown in el from seconds. Soft: past zero it counts on in amber ("+0:07"). Hard: amber
     from amberMs left, then up() at zero. Stops when el leaves the screen. */
  K.clock = function (el, seconds, opts) {
    var o = opts || {}, started = Date.now(), total = seconds * 1000, stopped = false;
    function tick() {
      if (stopped || !el.isConnected) return;
      var left = total - (Date.now() - started);
      if (!o.soft && left <= 0) {
        el.textContent = (o.prefix || "") + "0:00";
        el.classList.add("ie-time-up");
        stopped = true;
        if (o.up) o.up();
        return;
      }
      el.textContent = (o.prefix || "") + K.fmt(left);
      el.classList.toggle("ie-amber", left <= (o.soft ? 0 : o.amberMs || 0));
      setTimeout(tick, 1000);
    }
    tick();
    return {
      stop: function () { stopped = true; },
      elapsed: function () { return Date.now() - started; }
    };
  };
  /* Keys for the card in root: fn(key, event) returns true when it used the key. One listener
     for the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, and leaves a key typed into a box alone unless boxes is set. */
  K.keys = function (root, fn, boxes) {
    K.onKey = fn ? {root: root, fn: fn, boxes: !!boxes} : null;
  };
  if (!window.__ieKeysBound) {
    window.__ieKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.IELTSKit && window.IELTSKit.onKey;
      var tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (!hook.boxes && (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT")) return;
      if (hook.fn(ev.key, ev)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what the card declares
     (kind "choice": options as shown) and posts an "omnia-voice" event, applied as a tap or a
     key would be. One listener per page, pointed at the card on screen. */
  K.voice = function (root, kind, options, apply) {
    if (!K.live()) return;
    var m = K.card(), card = m ? m.card_id : null, data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.ieVoice = function (d) {
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && d.understood) apply(d);
    };
    if (!window.ieVoiceListening) {
      window.ieVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ieVoice) window.ieVoice(ev.detail || {});
      });
    }
  };
  /* The band chip from a band::7.5 tag (none: no chip). */
  K.band = function (chip) {
    if (!chip) return;
    var m = /(?:^|\s)band::(\d(?:\.5)?)(?=\s|$)/i.exec(K.raw("tags"));
    if (m) {
      chip.textContent = "band " + m[1];
      chip.classList.remove("ie-hide");
    }
  };
  /* Wrap the first stretch of root's text that reads needle (case, spacing and line breaks
     aside) in <mark class=cls>, across inline tags; the first mark, or null when not found. */
  K.mark = function (root, needle, cls) {
    var want = String(needle || "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
    if (!want || !root) return null;
    var flat = "", at = [];
    (function walk(node) {
      var kids = node.childNodes || [];
      for (var i = 0; i < kids.length; i++) {
        var kid = kids[i];
        if (kid.nodeType === 3) {
          var s = kid.nodeValue || "";
          for (var j = 0; j < s.length; j++) {
            var c = /[\s\u00a0]/.test(s.charAt(j)) ? " " : s.charAt(j).toLowerCase();
            if (c.length !== 1) c = s.charAt(j);
            if (c === " " && (!flat || flat.charAt(flat.length - 1) === " ")) continue;
            flat += c;
            at.push([kid, j]);
          }
        } else if (kid.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(kid.tagName)) {
          walk(kid);
        }
      }
    })(root);
    var start = flat.indexOf(want);
    if (start < 0) return null;
    var runs = [];
    for (var k = start; k < start + want.length; k++) {
      var last = runs[runs.length - 1];
      if (last && last.node === at[k][0]) last.to = at[k][1] + 1;
      else runs.push({node: at[k][0], from: at[k][1], to: at[k][1] + 1});
    }
    var first = null;
    runs.forEach(function (run) {
      var text = run.node.nodeValue, parent = run.node.parentNode;
      var mark = document.createElement("mark");
      mark.className = cls;
      mark.appendChild(document.createTextNode(text.slice(run.from, run.to)));
      var before = text.slice(0, run.from), after = text.slice(run.to);
      if (before) parent.insertBefore(document.createTextNode(before), run.node);
      parent.insertBefore(mark, run.node);
      if (after) parent.insertBefore(document.createTextNode(after), run.node);
      parent.removeChild(run.node);
      first = first || mark;
    });
    return first;
  };
  /* Undo mark(): every <mark class=cls> in root gives its text back. */
  K.unmark = function (root, cls) {
    var marks = root.querySelectorAll("mark." + cls);
    for (var i = 0; i < marks.length; i++) {
      var mark = marks[i], parent = mark.parentNode;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
    }
  };
  /* Bring el into view, gently where the browser can. */
  K.show = function (el) {
    if (el && el.scrollIntoView) {
      try {
        el.scrollIntoView({block: "center", behavior: "smooth"});
      } catch (e) { el.scrollIntoView(); }
    }
  };
  return K;
})();
window.IELTSKit.band(document.getElementById("ie-band"));
/* ielts-kit:end */
</script>
<script>
/* Judge: the three answers of the note's Scale (tfng or ynng), its Answer, and what each answer
   means. The same block opens the Judge script of both sides. */
window.IELTSJudge = (function () {
  var K = window.IELTSKit, J = {};
  var WORDS = {tfng: ["TRUE", "FALSE", "NOT GIVEN"], ynng: ["YES", "NO", "NOT GIVEN"]};
  var RULES = {
    tfng: {
      "TRUE": "TRUE: the passage says the same thing, in other words.",
      "FALSE": "FALSE: the passage says the opposite.",
      "NOT GIVEN": "NOT GIVEN: the passage does not say, either way."
    },
    ynng: {
      "YES": "YES: the writer's view agrees with the statement.",
      "NO": "NO: the writer's view is the opposite.",
      "NOT GIVEN": "NOT GIVEN: the writer gives no view on it."
    }
  };
  /* The scale: the Scale field, else YES or NO in the Answer says ynng. */
  J.scale = function () {
    var scale = K.raw("scale").toLowerCase();
    if (WORDS[scale]) return scale;
    return /^(YES|NO)$/.test(J.answer()) ? "ynng" : "tfng";
  };
  J.words = function () {
    return WORDS[J.scale()];
  };
  /* The Answer, in capitals and single spaces. */
  J.answer = function () {
    return K.raw("answer").replace(/\s+/g, " ").toUpperCase();
  };
  J.rule = function (word) {
    return RULES[J.scale()][word] || "";
  };
  J.kind = function () {
    return J.scale() === "ynng" ? "Yes / No / Not given" : "True / False / Not given";
  };
  return J;
})();
</script>
<script>
/* Judge front: TRUE / FALSE / NOT GIVEN (or YES / NO / NOT GIVEN) by tap, key 1-3 or aloud
   (Omnia's Voice Answer). The pick is reported as 1 or 0 of 1 for Answer Grading, and the card
   turns over; without Omnia it says right or wrong, and you grade yourself on the back. */
(function () {
  var K = window.IELTSKit, J = window.IELTSJudge, root = document.getElementById("ie-card");
  var box = document.getElementById("ie-choices"), result = document.getElementById("ie-result");
  var how = document.getElementById("ie-how"), kind = document.getElementById("ie-kind");
  if (!K || !J || !root || !box || !result || !how || !kind) return;
  var words = J.words(), answer = J.answer(), live = K.live(), started = Date.now();
  var state = {key: K.key(), done: false};
  kind.textContent = J.kind();
  K.save(state);
  if (words.indexOf(answer) < 0) {
    result.textContent = "This card needs an Answer of " + words.join(", ") + ".";
    result.className = "ie-result ie-problem";
    how.textContent = "Flip when ready";
    return;
  }
  var clock = K.clock(document.getElementById("ie-clock"), CFG.SOFT_SECONDS,
    {soft: true, prefix: "⏱ "});
  var buttons = words.map(function (word, i) {
    var b = K.button(box, "ie-choice", "", function () { pick(i); });
    K.el(b, "span", "ie-key", String(i + 1));
    K.el(b, "span", "ie-choice-text", word);
    return b;
  });
  how.textContent = "Keys 1–3 pick";
  K.keys(root, function (key) {
    if (!/^[1-3]$/.test(key)) return false;
    pick(Number(key) - 1);
    return true;
  });
  K.voice(root, "choice", words, function (d) {
    pick(d.dont_know ? -1 : d.index);
  });
  function pick(i) {
    if (state.done) return;
    var picked = i >= 0 && i < words.length ? words[i] : "", right = picked === answer;
    state.done = true;
    state.picked = picked;
    state.right = right;
    state.elapsed = Date.now() - started;
    clock.stop();
    K.keys(root, null);
    buttons.forEach(function (b, j) {
      b.disabled = true;
      if (words[j] === answer) b.classList.add("ie-ok");
      else if (j === i) b.classList.add("ie-bad");
    });
    result.textContent = right ? "✓ Right" : (picked ? "✗ " : "") + "The answer is " + answer;
    result.className = "ie-result " + (right ? "ie-good" : "ie-wrong");
    how.textContent = live ? "" : "Flip to see why, then grade yourself";
    K.save(state);
    K.report("omnia:answer:quiz", right ? 1 : 0, 1, state.elapsed, function (ease) {
      state.graded = ease;
      K.save(state);
    });
    K.flip(root, right ? CFG.FLIP_AFTER_RIGHT_MS : CFG.FLIP_AFTER_WRONG_MS);
  }
})();
</script>
{{/Statement}}
```

```html back
<div class="ie ie-reading ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Reading</span><span class="ie-chip ie-kind" id="ie-kind">True / False / Not given</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-statement ie-small">{{Statement}}</div>
  <div class="ie-para"><span class="ie-letter">{{Para}}</span><div class="ie-passage ie-text" id="ie-text">{{Text}}</div></div>
  {{#Why}}<div class="ie-why">{{Why}}</div>{{/Why}}
  <div class="ie-rules" id="ie-rules"></div>
  <div class="ie-grade" id="ie-grade"></div>
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>The words that decide it are marked.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-scale">{{Scale}}</div><div id="ie-d-answer">{{Answer}}</div><div id="ie-d-evidence">{{Evidence}}</div></div>
<script>
/* ielts-kit:begin */
/* IELTS card kit: what every IELTS card side does the same way. Copy this block byte for byte
   into every side of every IELTS card template, before any other IELTS script (a side shown
   alone, in a preview or another app, still has it). It works without Omnia: every pycmd call
   is behind typeof pycmd, and window.omniaCard (Omnia's card facts) is optional.
   Fields are read from the side's hidden data block, one element per field with the id
   ie-d-<name> (lower case): raw() is its text, html() its HTML (for a field whose lines or
   inline tags matter). Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.IELTSKit = (function () {
  var K = {onKey: null};
  var STORE = "ielts.last";

  K.live = function () {
    return typeof pycmd === "function";
  };
  K.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  K.button = function (parent, cls, text, onClick) {
    var b = K.el(parent, "button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* A field's text, the editor's non-breaking spaces as plain ones. */
  K.raw = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.textContent).replace(/\u00a0/g, " ").trim() : "";
  };
  /* A field's HTML as the browser holds it. A ">" in its text comes back as "&gt;"; it is put
     back, so a flow-chart's " > " reads as stored. */
  K.html = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.innerHTML || "").replace(/&gt;/g, ">") : "";
  };
  /* A || list field's parts, trimmed; blanks kept when keepBlank (an Exam's per-question list). */
  K.parts = function (text, keepBlank) {
    var parts = String(text || "").split("||").map(function (s) { return s.trim(); });
    return keepBlank ? parts : parts.filter(Boolean);
  };
  /* What Omnia tells the template about the card on screen, or null (no Omnia, a preview). */
  K.card = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note (its ID field). */
  K.key = function () {
    var m = K.card();
    return m ? "card:" + m.card_id : "note:" + K.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page), with
     sessionStorage for apps that load the back as a new page. */
  K.save = function (state) {
    window.__ieLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  K.load = function () {
    var key = K.key(), state = window.__ieLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* What lasts between reviews on this device (an Exam's last time), keyed by the card. */
  K.remember = function (name, value) {
    var key = "ielts." + name + "." + K.key();
    try {
      var before = window.localStorage.getItem(key);
      if (value !== undefined) window.localStorage.setItem(key, String(value));
      return before;
    } catch (e) { return null; }
  };
  /* The score to Omnia's answer events (Answer Grading grades the card from it), sent as the
     compact quiz message whose name the caller passes. Omnia tells a card that runs its own
     quiz by that name in the card's template, so the name stands only in a template that
     reports, never in this kit (Memory Stages would leave a card that only shares the kit to
     a quiz it does not have). The message names the card, so a late report never grades
     another. done(ease) is told the grade Omnia gave (0: none). */
  K.report = function (message, correct, total, elapsedMs, done) {
    if (!K.live()) return false;
    var m = K.card();
    message += ":" + correct + ":" + total + ":" + Math.max(0, Math.round(elapsedMs)) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        if (done) done(reply && reply.ok ? reply.ease || 0 : 0);
      });
    } catch (e) { return false; }
    return true;
  };
  /* Turn the card over after ms, unless it has left the screen (root). */
  K.flip = function (root, ms) {
    if (!K.live()) return;
    setTimeout(function () {
      if (root.isConnected) pycmd("ans");
    }, ms || 0);
  };
  K.EASE = ["", "Again", "Hard", "Good", "Easy"];
  /* m:ss of a duration in ms (negative: "+m:ss" over). */
  K.fmt = function (ms) {
    var over = ms < 0, s = Math.floor(Math.abs(ms) / 1000);
    var text = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    return over ? "+" + text : text;
  };
  /* A countdown in el from seconds. Soft: past zero it counts on in amber ("+0:07"). Hard: amber
     from amberMs left, then up() at zero. Stops when el leaves the screen. */
  K.clock = function (el, seconds, opts) {
    var o = opts || {}, started = Date.now(), total = seconds * 1000, stopped = false;
    function tick() {
      if (stopped || !el.isConnected) return;
      var left = total - (Date.now() - started);
      if (!o.soft && left <= 0) {
        el.textContent = (o.prefix || "") + "0:00";
        el.classList.add("ie-time-up");
        stopped = true;
        if (o.up) o.up();
        return;
      }
      el.textContent = (o.prefix || "") + K.fmt(left);
      el.classList.toggle("ie-amber", left <= (o.soft ? 0 : o.amberMs || 0));
      setTimeout(tick, 1000);
    }
    tick();
    return {
      stop: function () { stopped = true; },
      elapsed: function () { return Date.now() - started; }
    };
  };
  /* Keys for the card in root: fn(key, event) returns true when it used the key. One listener
     for the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, and leaves a key typed into a box alone unless boxes is set. */
  K.keys = function (root, fn, boxes) {
    K.onKey = fn ? {root: root, fn: fn, boxes: !!boxes} : null;
  };
  if (!window.__ieKeysBound) {
    window.__ieKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.IELTSKit && window.IELTSKit.onKey;
      var tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (!hook.boxes && (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT")) return;
      if (hook.fn(ev.key, ev)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what the card declares
     (kind "choice": options as shown) and posts an "omnia-voice" event, applied as a tap or a
     key would be. One listener per page, pointed at the card on screen. */
  K.voice = function (root, kind, options, apply) {
    if (!K.live()) return;
    var m = K.card(), card = m ? m.card_id : null, data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.ieVoice = function (d) {
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && d.understood) apply(d);
    };
    if (!window.ieVoiceListening) {
      window.ieVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ieVoice) window.ieVoice(ev.detail || {});
      });
    }
  };
  /* The band chip from a band::7.5 tag (none: no chip). */
  K.band = function (chip) {
    if (!chip) return;
    var m = /(?:^|\s)band::(\d(?:\.5)?)(?=\s|$)/i.exec(K.raw("tags"));
    if (m) {
      chip.textContent = "band " + m[1];
      chip.classList.remove("ie-hide");
    }
  };
  /* Wrap the first stretch of root's text that reads needle (case, spacing and line breaks
     aside) in <mark class=cls>, across inline tags; the first mark, or null when not found. */
  K.mark = function (root, needle, cls) {
    var want = String(needle || "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
    if (!want || !root) return null;
    var flat = "", at = [];
    (function walk(node) {
      var kids = node.childNodes || [];
      for (var i = 0; i < kids.length; i++) {
        var kid = kids[i];
        if (kid.nodeType === 3) {
          var s = kid.nodeValue || "";
          for (var j = 0; j < s.length; j++) {
            var c = /[\s\u00a0]/.test(s.charAt(j)) ? " " : s.charAt(j).toLowerCase();
            if (c.length !== 1) c = s.charAt(j);
            if (c === " " && (!flat || flat.charAt(flat.length - 1) === " ")) continue;
            flat += c;
            at.push([kid, j]);
          }
        } else if (kid.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(kid.tagName)) {
          walk(kid);
        }
      }
    })(root);
    var start = flat.indexOf(want);
    if (start < 0) return null;
    var runs = [];
    for (var k = start; k < start + want.length; k++) {
      var last = runs[runs.length - 1];
      if (last && last.node === at[k][0]) last.to = at[k][1] + 1;
      else runs.push({node: at[k][0], from: at[k][1], to: at[k][1] + 1});
    }
    var first = null;
    runs.forEach(function (run) {
      var text = run.node.nodeValue, parent = run.node.parentNode;
      var mark = document.createElement("mark");
      mark.className = cls;
      mark.appendChild(document.createTextNode(text.slice(run.from, run.to)));
      var before = text.slice(0, run.from), after = text.slice(run.to);
      if (before) parent.insertBefore(document.createTextNode(before), run.node);
      parent.insertBefore(mark, run.node);
      if (after) parent.insertBefore(document.createTextNode(after), run.node);
      parent.removeChild(run.node);
      first = first || mark;
    });
    return first;
  };
  /* Undo mark(): every <mark class=cls> in root gives its text back. */
  K.unmark = function (root, cls) {
    var marks = root.querySelectorAll("mark." + cls);
    for (var i = 0; i < marks.length; i++) {
      var mark = marks[i], parent = mark.parentNode;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
    }
  };
  /* Bring el into view, gently where the browser can. */
  K.show = function (el) {
    if (el && el.scrollIntoView) {
      try {
        el.scrollIntoView({block: "center", behavior: "smooth"});
      } catch (e) { el.scrollIntoView(); }
    }
  };
  return K;
})();
window.IELTSKit.band(document.getElementById("ie-band"));
/* ielts-kit:end */
</script>
<script>
/* Judge: the three answers of the note's Scale (tfng or ynng), its Answer, and what each answer
   means. The same block opens the Judge script of both sides. */
window.IELTSJudge = (function () {
  var K = window.IELTSKit, J = {};
  var WORDS = {tfng: ["TRUE", "FALSE", "NOT GIVEN"], ynng: ["YES", "NO", "NOT GIVEN"]};
  var RULES = {
    tfng: {
      "TRUE": "TRUE: the passage says the same thing, in other words.",
      "FALSE": "FALSE: the passage says the opposite.",
      "NOT GIVEN": "NOT GIVEN: the passage does not say, either way."
    },
    ynng: {
      "YES": "YES: the writer's view agrees with the statement.",
      "NO": "NO: the writer's view is the opposite.",
      "NOT GIVEN": "NOT GIVEN: the writer gives no view on it."
    }
  };
  /* The scale: the Scale field, else YES or NO in the Answer says ynng. */
  J.scale = function () {
    var scale = K.raw("scale").toLowerCase();
    if (WORDS[scale]) return scale;
    return /^(YES|NO)$/.test(J.answer()) ? "ynng" : "tfng";
  };
  J.words = function () {
    return WORDS[J.scale()];
  };
  /* The Answer, in capitals and single spaces. */
  J.answer = function () {
    return K.raw("answer").replace(/\s+/g, " ").toUpperCase();
  };
  J.rule = function (word) {
    return RULES[J.scale()][word] || "";
  };
  J.kind = function () {
    return J.scale() === "ynng" ? "Yes / No / Not given" : "True / False / Not given";
  };
  return J;
})();
</script>
<script>
/* Judge back: your answer against the key, the evidence marked in the paragraph, why, and what
   the answer (and a wrong pick) means. */
(function () {
  var K = window.IELTSKit, J = window.IELTSJudge;
  var verdict = document.getElementById("ie-verdict"), rules = document.getElementById("ie-rules");
  var grade = document.getElementById("ie-grade"), text = document.getElementById("ie-text");
  var kind = document.getElementById("ie-kind");
  if (!K || !J || !verdict || !rules || !grade || !text || !kind) return;
  var answer = J.answer(), state = K.load(), answered = !!(state && state.done);
  kind.textContent = J.kind();
  if (!answered) verdict.textContent = "The answer: " + answer + " · grade yourself";
  else if (state.right) verdict.textContent = "✓ " + answer;
  else verdict.textContent = "✗ " + answer + (state.picked ? " (you: " + state.picked + ")" : "");
  verdict.className = "ie-verdict " + (!answered ? "ie-none" : state.right ? "ie-good" : "ie-wrong");
  [answer, answered && !state.right ? state.picked : ""].forEach(function (word) {
    if (J.rule(word)) K.el(rules, "div", "ie-rule", J.rule(word));
  });
  K.mark(text, K.raw("evidence"), "ie-ev");
  if (answered && state.graded) grade.textContent = "Omnia graded this card " + K.EASE[state.graded];
})();
</script>
```

### Exam

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    TARGET_BAND: 7.5,          // the band you aim for: the back says what it needs on this passage
    MINUTES: 20,               // the time when ExamCard holds no number of minutes
    AMBER_MINUTES: 5,          // the clock turns amber with this much time left,
    AMBER_SHARE: 0.25,         // or this share of the time, whichever is less
    FINISH_AT_TIME_UP: true,   // at 0:00 the paper is handed in, as in the test
    FLIP_AFTER_MS: 800,        // after Finish, the card turns over this long after
    // Academic Reading: a raw score out of 40 and the band it is about (it varies a little
    // from test to test)
    BANDS: [[39, 9], [37, 8.5], [35, 8], [33, 7.5], [30, 7], [27, 6.5], [23, 6], [19, 5.5],
      [15, 5], [13, 4.5], [10, 4]]
  };
  /* ===== end of settings ===== */
</script>
{{#ExamCard}}
<div class="ie ie-reading ie-exam ie-on-left" id="ie-exam">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Reading</span><span class="ie-chip ie-kind">{{#Section}}Passage {{Section}}{{/Section}}{{^Section}}Passage{{/Section}}</span><span class="ie-chip ie-hide" id="ie-range"></span>
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-tabs"><button type="button" class="ie-tab" data-pane="left">Passage</button><button type="button" class="ie-tab" data-pane="right">Questions</button></div>
  <div class="ie-split">
    <div class="ie-pane ie-pane-left" id="ie-left">
      {{#Title}}<div class="ie-title">{{Title}}</div>{{/Title}}
      <div class="ie-blocks" id="ie-passage">{{Paragraphs}}</div>
    </div>
    <div class="ie-pane ie-pane-right" id="ie-right">
      {{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}
      <div class="ie-problem ie-hide" id="ie-problem"></div>
      <div class="ie-paper" id="ie-paper"></div>
    </div>
  </div>
  <div class="ie-bar"><div class="ie-nav" id="ie-nav"></div><button type="button" class="ie-btn ie-primary" id="ie-finish">Finish</button></div>
  <div class="ie-result" id="ie-result"></div>
  <div class="ie-foot"><span id="ie-how">Select text to highlight it · tap a question's number to flag it · keys 1–4 pick, ← → move</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-examcard">{{ExamCard}}</div><div id="ie-d-questions">{{Questions}}</div><div id="ie-d-answers">{{Answers}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<script>
/* ielts-kit:begin */
/* IELTS card kit: what every IELTS card side does the same way. Copy this block byte for byte
   into every side of every IELTS card template, before any other IELTS script (a side shown
   alone, in a preview or another app, still has it). It works without Omnia: every pycmd call
   is behind typeof pycmd, and window.omniaCard (Omnia's card facts) is optional.
   Fields are read from the side's hidden data block, one element per field with the id
   ie-d-<name> (lower case): raw() is its text, html() its HTML (for a field whose lines or
   inline tags matter). Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.IELTSKit = (function () {
  var K = {onKey: null};
  var STORE = "ielts.last";

  K.live = function () {
    return typeof pycmd === "function";
  };
  K.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  K.button = function (parent, cls, text, onClick) {
    var b = K.el(parent, "button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* A field's text, the editor's non-breaking spaces as plain ones. */
  K.raw = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.textContent).replace(/\u00a0/g, " ").trim() : "";
  };
  /* A field's HTML as the browser holds it. A ">" in its text comes back as "&gt;"; it is put
     back, so a flow-chart's " > " reads as stored. */
  K.html = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.innerHTML || "").replace(/&gt;/g, ">") : "";
  };
  /* A || list field's parts, trimmed; blanks kept when keepBlank (an Exam's per-question list). */
  K.parts = function (text, keepBlank) {
    var parts = String(text || "").split("||").map(function (s) { return s.trim(); });
    return keepBlank ? parts : parts.filter(Boolean);
  };
  /* What Omnia tells the template about the card on screen, or null (no Omnia, a preview). */
  K.card = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note (its ID field). */
  K.key = function () {
    var m = K.card();
    return m ? "card:" + m.card_id : "note:" + K.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page), with
     sessionStorage for apps that load the back as a new page. */
  K.save = function (state) {
    window.__ieLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  K.load = function () {
    var key = K.key(), state = window.__ieLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* What lasts between reviews on this device (an Exam's last time), keyed by the card. */
  K.remember = function (name, value) {
    var key = "ielts." + name + "." + K.key();
    try {
      var before = window.localStorage.getItem(key);
      if (value !== undefined) window.localStorage.setItem(key, String(value));
      return before;
    } catch (e) { return null; }
  };
  /* The score to Omnia's answer events (Answer Grading grades the card from it), sent as the
     compact quiz message whose name the caller passes. Omnia tells a card that runs its own
     quiz by that name in the card's template, so the name stands only in a template that
     reports, never in this kit (Memory Stages would leave a card that only shares the kit to
     a quiz it does not have). The message names the card, so a late report never grades
     another. done(ease) is told the grade Omnia gave (0: none). */
  K.report = function (message, correct, total, elapsedMs, done) {
    if (!K.live()) return false;
    var m = K.card();
    message += ":" + correct + ":" + total + ":" + Math.max(0, Math.round(elapsedMs)) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        if (done) done(reply && reply.ok ? reply.ease || 0 : 0);
      });
    } catch (e) { return false; }
    return true;
  };
  /* Turn the card over after ms, unless it has left the screen (root). */
  K.flip = function (root, ms) {
    if (!K.live()) return;
    setTimeout(function () {
      if (root.isConnected) pycmd("ans");
    }, ms || 0);
  };
  K.EASE = ["", "Again", "Hard", "Good", "Easy"];
  /* m:ss of a duration in ms (negative: "+m:ss" over). */
  K.fmt = function (ms) {
    var over = ms < 0, s = Math.floor(Math.abs(ms) / 1000);
    var text = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    return over ? "+" + text : text;
  };
  /* A countdown in el from seconds. Soft: past zero it counts on in amber ("+0:07"). Hard: amber
     from amberMs left, then up() at zero. Stops when el leaves the screen. */
  K.clock = function (el, seconds, opts) {
    var o = opts || {}, started = Date.now(), total = seconds * 1000, stopped = false;
    function tick() {
      if (stopped || !el.isConnected) return;
      var left = total - (Date.now() - started);
      if (!o.soft && left <= 0) {
        el.textContent = (o.prefix || "") + "0:00";
        el.classList.add("ie-time-up");
        stopped = true;
        if (o.up) o.up();
        return;
      }
      el.textContent = (o.prefix || "") + K.fmt(left);
      el.classList.toggle("ie-amber", left <= (o.soft ? 0 : o.amberMs || 0));
      setTimeout(tick, 1000);
    }
    tick();
    return {
      stop: function () { stopped = true; },
      elapsed: function () { return Date.now() - started; }
    };
  };
  /* Keys for the card in root: fn(key, event) returns true when it used the key. One listener
     for the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, and leaves a key typed into a box alone unless boxes is set. */
  K.keys = function (root, fn, boxes) {
    K.onKey = fn ? {root: root, fn: fn, boxes: !!boxes} : null;
  };
  if (!window.__ieKeysBound) {
    window.__ieKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.IELTSKit && window.IELTSKit.onKey;
      var tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (!hook.boxes && (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT")) return;
      if (hook.fn(ev.key, ev)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what the card declares
     (kind "choice": options as shown) and posts an "omnia-voice" event, applied as a tap or a
     key would be. One listener per page, pointed at the card on screen. */
  K.voice = function (root, kind, options, apply) {
    if (!K.live()) return;
    var m = K.card(), card = m ? m.card_id : null, data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.ieVoice = function (d) {
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && d.understood) apply(d);
    };
    if (!window.ieVoiceListening) {
      window.ieVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ieVoice) window.ieVoice(ev.detail || {});
      });
    }
  };
  /* The band chip from a band::7.5 tag (none: no chip). */
  K.band = function (chip) {
    if (!chip) return;
    var m = /(?:^|\s)band::(\d(?:\.5)?)(?=\s|$)/i.exec(K.raw("tags"));
    if (m) {
      chip.textContent = "band " + m[1];
      chip.classList.remove("ie-hide");
    }
  };
  /* Wrap the first stretch of root's text that reads needle (case, spacing and line breaks
     aside) in <mark class=cls>, across inline tags; the first mark, or null when not found. */
  K.mark = function (root, needle, cls) {
    var want = String(needle || "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
    if (!want || !root) return null;
    var flat = "", at = [];
    (function walk(node) {
      var kids = node.childNodes || [];
      for (var i = 0; i < kids.length; i++) {
        var kid = kids[i];
        if (kid.nodeType === 3) {
          var s = kid.nodeValue || "";
          for (var j = 0; j < s.length; j++) {
            var c = /[\s\u00a0]/.test(s.charAt(j)) ? " " : s.charAt(j).toLowerCase();
            if (c.length !== 1) c = s.charAt(j);
            if (c === " " && (!flat || flat.charAt(flat.length - 1) === " ")) continue;
            flat += c;
            at.push([kid, j]);
          }
        } else if (kid.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(kid.tagName)) {
          walk(kid);
        }
      }
    })(root);
    var start = flat.indexOf(want);
    if (start < 0) return null;
    var runs = [];
    for (var k = start; k < start + want.length; k++) {
      var last = runs[runs.length - 1];
      if (last && last.node === at[k][0]) last.to = at[k][1] + 1;
      else runs.push({node: at[k][0], from: at[k][1], to: at[k][1] + 1});
    }
    var first = null;
    runs.forEach(function (run) {
      var text = run.node.nodeValue, parent = run.node.parentNode;
      var mark = document.createElement("mark");
      mark.className = cls;
      mark.appendChild(document.createTextNode(text.slice(run.from, run.to)));
      var before = text.slice(0, run.from), after = text.slice(run.to);
      if (before) parent.insertBefore(document.createTextNode(before), run.node);
      parent.insertBefore(mark, run.node);
      if (after) parent.insertBefore(document.createTextNode(after), run.node);
      parent.removeChild(run.node);
      first = first || mark;
    });
    return first;
  };
  /* Undo mark(): every <mark class=cls> in root gives its text back. */
  K.unmark = function (root, cls) {
    var marks = root.querySelectorAll("mark." + cls);
    for (var i = 0; i < marks.length; i++) {
      var mark = marks[i], parent = mark.parentNode;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
    }
  };
  /* Bring el into view, gently where the browser can. */
  K.show = function (el) {
    if (el && el.scrollIntoView) {
      try {
        el.scrollIntoView({block: "center", behavior: "smooth"});
      } catch (e) { el.scrollIntoView(); }
    }
  };
  return K;
})();
window.IELTSKit.band(document.getElementById("ie-band"));
/* ielts-kit:end */
</script>
<script>
/* ielts-shell:begin */
/* IELTS Exam shell: the computer-delivered test's frame, shared by every IELTS Exam card. Copy
   this block byte for byte into every side of the four Exam templates, right after the kit
   (ielts-kit), which it uses. It draws nothing on its own; a template calls it:
   tabs(root) - on a narrow screen the left pane (passage, sheet, task) and the right pane
     (questions, answer box) are tabs; select(pane) shows one;
   highlight(panes) - select text to highlight it, as in the test; tap a highlight to clear it;
   navigator(box, numbers, jump) - the bottom row of question numbers: answered filled,
     flagged with a flag, the current one outlined;
   sitting(o) - one sitting of the front: the countdown, the attempt kept for the back, and
     Finish: it scores (o.score), reports the score to Omnia and turns the card over; with no
     Omnia (no pycmd) it is a Check button and the learner grades the card;
   review(o) - the back: the front's attempt, scored and reported here when the card was turned
     over before Finish (Space or Enter);
   times(state) - this sitting's time and the last one's, kept on this device. */
window.IELTSShell = (function () {
  var K = window.IELTSKit, S = {};
  function each(list, fn) {
    Array.prototype.forEach.call(list || [], fn);
  }
  /* The nearest element up from node (itself included) carrying cls, below stop; or null. */
  function up(node, cls, stop) {
    for (var n = node; n && n !== stop; n = n.parentNode) {
      if (n.nodeType === 1 && n.classList.contains(cls)) return n;
    }
    return null;
  }

  /* Phone: the two panes are tabs, the .ie-tab buttons in root naming theirs in data-pane
     ("left" or "right"); root gets ie-on-left or ie-on-right, and a wide screen shows both. */
  S.tabs = function (root) {
    var tabs = root.querySelectorAll(".ie-tab");
    function select(pane) {
      root.classList.remove("ie-on-left", "ie-on-right");
      root.classList.add("ie-on-" + pane);
      each(tabs, function (tab) {
        tab.classList.toggle("ie-tab-on", tab.getAttribute("data-pane") === pane);
      });
    }
    each(tabs, function (tab) {
      tab.addEventListener("click", function () { select(tab.getAttribute("data-pane")); });
    });
    select("left");
    return select;
  };

  /* Select to highlight, inside one block of text (an element with the class ie-text), never
     across an answer box; a tap on a highlight clears it. */
  S.highlight = function (panes) {
    each(panes, function (pane) {
      if (!pane) return;
      function mark(ev) {
        var tag = ev && ev.target && ev.target.tagName;
        if (/^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(tag || "")) return;
        var sel = window.getSelection ? window.getSelection() : null;
        if (!sel || sel.isCollapsed || !sel.rangeCount) return;
        var range = sel.getRangeAt(0), zone = up(range.startContainer, "ie-text", pane);
        if (!zone || zone !== up(range.endContainer, "ie-text", pane)) return;
        var copy = range.cloneContents(), boxes = "input, select, textarea, button, mark";
        if (copy.querySelector && copy.querySelector(boxes)) return;
        var hl = document.createElement("mark");
        hl.className = "ie-hl";
        try {
          hl.appendChild(range.extractContents());
          range.insertNode(hl);
        } catch (e) { return; }
        sel.removeAllRanges();
      }
      pane.addEventListener("mouseup", mark);
      pane.addEventListener("touchend", mark);
      pane.addEventListener("click", function (ev) {
        var hl = up(ev.target, "ie-hl", pane);
        if (!hl) return;
        var parent = hl.parentNode;
        while (hl.firstChild) parent.insertBefore(hl.firstChild, hl);
        parent.removeChild(hl);
      });
    });
  };

  /* The question navigator: one button per number; jump(n) when one is pressed. paint(answered,
     flagged, current) shows each question's state ({n: true} maps). */
  S.navigator = function (box, numbers, jump) {
    var buttons = {};
    numbers.forEach(function (n) {
      buttons[n] = K.button(box, "ie-nav-q", String(n), function () { jump(n); });
    });
    return {
      paint: function (answered, flagged, current) {
        numbers.forEach(function (n) {
          var b = buttons[n];
          b.classList.toggle("ie-nav-on", !!answered[n]);
          b.classList.toggle("ie-nav-flag", !!flagged[n]);
          b.classList.toggle("ie-nav-now", n === current);
          b.setAttribute("aria-label", "Question " + n + (answered[n] ? ", answered" : "") +
            (flagged[n] ? ", flagged" : ""));
        });
      }
    };
  };

  /* One sitting of an Exam front. o: root; minutes; clock (element or null); amberMinutes and
     amberShare (the clock turns amber at whichever is less); finishAtTimeUp; button (Finish,
     or Check without Omnia) with finishLabel and checkLabel; flipAfterMs; collect() (the
     answers so far, kept as they change); score(given) -> {correct, total, marks} or null (a
     card graded on its back); finished(state, live). Returns {state, changed, finish}. */
  S.sitting = function (o) {
    var state = {key: K.key(), started: Date.now(), given: {}, flags: {}, done: false};
    var clock = null;
    function changed() {
      if (state.done) return;
      state.given = o.collect ? o.collect() : {};
      K.save(state);
    }
    function finish(why) {
      if (state.done) return;
      changed();
      state.done = true;
      state.why = why;
      state.elapsed = Date.now() - state.started;
      if (clock) clock.stop();
      score(o, state);
      if (o.finished) o.finished(state, K.live());
      K.flip(o.root, o.flipAfterMs);
    }
    K.save(state);
    if (o.clock && o.minutes > 0) {
      var total = o.minutes * 60000;
      clock = K.clock(o.clock, o.minutes * 60, {
        prefix: "⏱ ",
        amberMs: Math.min(o.amberMinutes * 60000, total * o.amberShare),
        up: function () { if (o.finishAtTimeUp) finish("time"); }
      });
    }
    if (o.button) {
      o.button.textContent = K.live() ? o.finishLabel : o.checkLabel;
      o.button.addEventListener("click", function () { finish("button"); });
    }
    return {state: state, changed: changed, finish: finish};
  };
  /* Score a finished attempt and report it (once); the grade Omnia gives comes back later. */
  function score(o, state) {
    var result = o.score ? o.score(state.given || {}) : null;
    if (result) {
      state.correct = result.correct;
      state.total = result.total;
      state.marks = result.marks;
    }
    K.save(state);
    if (result && !state.reported) {
      state.reported = K.report("omnia:answer:quiz", result.correct, result.total,
        state.elapsed, function (ease) {
          state.graded = ease;
          K.save(state);
          if (o.graded) o.graded(ease);
        });
      K.save(state);
    }
  }

  /* The back: the front's attempt, or null when it was not sat on this page (another app, a
     preview). Turned over before Finish, the attempt is scored and reported here. o: score,
     graded(ease) (a grade that arrives after the back is drawn). */
  S.review = function (o) {
    var state = K.load();
    if (!state) return null;
    if (!state.done) {
      state.done = true;
      state.why = "flip";
      state.elapsed = Date.now() - state.started;
      score(o, state);
    }
    return state;
  };

  /* {now, last}: this sitting's time and the one before it on this device (null: none), the
     sitting kept for the next (a redraw of the same back keeps the one before). */
  S.times = function (state) {
    var held = null;
    try { held = JSON.parse(K.remember("time") || "null"); } catch (e) { held = null; }
    var last = held && held.started === state.started ? held.last : held && held.now;
    K.remember("time", JSON.stringify({started: state.started, now: state.elapsed,
      last: last === undefined ? null : last}));
    return {now: state.elapsed, last: typeof last === "number" ? last : null};
  };
  return S;
})();
/* ielts-shell:end */
</script>
<script>
/* ielts-markup:begin */
/* The IELTS exam markup, read in the card: the JavaScript twin of Omnia's Python reference
   (plugins/samples/sample/ielts/exam_markup), held to the same golden corpus by a test. Same
   grammar, same results, same errors (line and message), so a note the content check passes
   reads the same here. Copy this block byte for byte into every IELTS template that reads a
   question paper (the Listening and Reading Exam cards); a change goes to the Python first.
   window.IELTSMarkup = {sheet, answers, script, cues, MarkupError}; each parser's parse()
   returns plain data shaped as the Python dataclasses are (tuples as arrays) or throws a
   MarkupError {line, message}. */
window.IELTSMarkup = (function () {
  function MarkupError(line, message) {
    this.name = "MarkupError";
    this.line = line;
    this.message = message;
  }
  MarkupError.prototype.toString = function () {
    return "line " + this.line + ": " + this.message;
  };
  function fail(line, message) {
    throw new MarkupError(line, message);
  }
  function strip(text) {
    return String(text).trim();
  }
  function full(pattern) {
    return new RegExp("^(?:" + pattern + ")$");
  }
  function boxes(text) {
    var found = [], box = /\{(\d+)\}/g, m;
    while ((m = box.exec(text))) found.push(parseInt(m[1], 10));
    return found;
  }

  /* ---- sheet: the Sheet or Questions field ---------------------------------------------- */
  var GAP = ["form", "note", "table", "flow", "sentence", "summary", "short"];
  var CHOICE = {mcq: 1, mcq2: 2};
  var LIST = ["match", "matching-info", "features", "endings"];
  var ITEM = LIST.concat(["headings", "tfng", "ynng", "label"]);
  var KINDS = GAP.concat(["mcq", "mcq2"], ITEM);
  var HEADER_SHAPE = "a group header reads ## <a>-<b> | <kind> | <instruction>";
  var BREAK = /<br\s*\/?>|<\/?(?:div|p)(?:\s[^>]*)?>/gi;
  var SPAN = full("(\\d+)(?:\\s*-\\s*(\\d+))?");
  var NUMBERED = full("(\\d+)\\s+([^\\n]*)");
  var LETTERED = full("([A-Z])\\s+(\\S[^\\n]*)");
  var NUMERAL = full("([ivx]+)\\s+(\\S[^\\n]*)");
  var WORD_BOX = /^\|\s*box:([^\n]*)/;
  var HEADING_ITEM = full("Paragraph [A-Z] \\{\\d+\\}");
  var LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
  var NUMERALS = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii",
    "xiii", "xiv", "xv"];

  function has(list, kind) {
    return list.indexOf(kind) >= 0;
  }
  function groupName(first, last) {
    return first === last ? "group " + first : "group " + first + "-" + last;
  }
  /* [n, line] for every line holding text, n counting those lines from 1. */
  function lines(text) {
    var flat = String(text).replace(BREAK, "\n").replace(/&nbsp;|\u00a0/g, " ");
    var kept = [];
    flat.split(/\r\n|\r|\n/).forEach(function (line) {
      var s = strip(line);
      if (s) kept.push([kept.length + 1, s]);
    });
    return kept;
  }
  /* "<key> <text>" entries whose keys run in order: A, B, C... or i, ii, iii... */
  function keyed(line, entries, keys, shape, what) {
    return entries.map(function (entry, index) {
      if (index >= keys.length) fail(line, "a list holds " + keys.length + " entries at most");
      var m = shape.exec(strip(entry));
      if (!m || m[1] !== keys[index]) {
        fail(line, what + " " + (index + 1) + " should read '" + keys[index] + " <text>'");
      }
      return {key: m[1], text: strip(m[2])};
    });
  }
  /* The header's three fields, split at the first two "|" (Python's split("|", 2)). */
  function headerFields(header) {
    var rest = header.slice(2), fields = [];
    for (var i = 0; i < 2; i++) {
      var at = rest.indexOf("|");
      if (at < 0) break;
      fields.push(rest.slice(0, at));
      rest = rest.slice(at + 1);
    }
    fields.push(rest);
    return fields.map(strip);
  }

  function GroupReader(line, first, last, kind, instruction) {
    this.line = line;
    this.first = first;
    this.last = last;
    this.kind = kind;
    this.instruction = instruction;
    this.name = groupName(first, last);
    this.lines = [];
    this.options = [];
    this.box = [];
    this.asked = {};
  }
  GroupReader.open = function (line, header, start) {
    var fields = headerFields(header), span = SPAN.exec(fields[0]);
    if (fields.length < 3 || !span) fail(line, HEADER_SHAPE);
    var first = parseInt(span[1], 10), last = parseInt(span[2] || span[1], 10);
    var kind = fields[1], instruction = fields[2], name = groupName(first, last);
    if (first < 1) fail(line, "questions are numbered from 1");
    if (last < first) fail(line, name + " runs backwards");
    if (start !== null && first !== start) fail(line, name + " should start at question " + start);
    if (!has(KINDS, kind)) fail(line, name + " has an unknown kind '" + kind + "'");
    if (!instruction) fail(line, name + " has no instruction");
    return new GroupReader(line, first, last, kind, instruction);
  };
  GroupReader.prototype.add = function (line, text) {
    var wordBox = WORD_BOX.exec(text);
    if (wordBox) this.takeBox(line, wordBox[1]);
    else if (text.indexOf("list:") === 0 || (this.kind === "headings" && /^i\s/.test(text))) {
      this.takeList(line, text);
    } else if (has(GAP, this.kind)) this.takeGaps(line, text);
    else if (CHOICE.hasOwnProperty(this.kind)) this.takeStem(line, text);
    else this.takeItem(line, text);
  };
  GroupReader.prototype.finish = function () {
    if (has(LIST, this.kind) && this.kind !== "matching-info" && !this.options.length) {
      fail(this.line, this.name + " needs its list: A <entry> | B <entry> ...");
    }
    if (this.kind === "headings" && !this.options.length) {
      fail(this.line, this.name + " needs its list: i <heading> | ii <heading> ...");
    }
    for (var n = this.first; n <= this.last; n++) {
      if (!this.asked[n]) fail(this.line, this.name + " never asks question " + n);
    }
    return {first: this.first, last: this.last, kind: this.kind, instruction: this.instruction,
      lines: this.lines, options: this.options, box: this.box};
  };
  GroupReader.prototype.takeBox = function (line, words) {
    if (this.kind !== "summary") fail(line, "a word box belongs to a summary group");
    if (this.lines.length || this.box.length) {
      fail(line, "a word box comes once, right after its header");
    }
    var box = words.split(",").map(strip);
    if (!box.every(Boolean)) fail(line, "a word box reads | box: word, word, ...");
    this.box = box;
  };
  GroupReader.prototype.takeList = function (line, text) {
    var options;
    if (this.kind === "headings") {
      options = keyed(line, text.split("|"), NUMERALS, NUMERAL, "heading");
    } else if (has(LIST, this.kind)) {
      options = keyed(line, text.slice("list:".length).split("|"), LETTERS, LETTERED,
        "list entry");
    } else {
      fail(line, "a list: line belongs to a match, matching-info, features or endings group");
    }
    if (this.options.length) fail(line, this.name + " holds one list");
    if (options.length < 2) fail(line, "a list holds two entries or more");
    this.options = options;
  };
  GroupReader.prototype.takeGaps = function (line, text) {
    var parts = this.kind === "table" ? text.split("|") :
      this.kind === "flow" ? text.split(" > ") : [text];
    var numbers = this.ask(line, boxes(text));
    this.lines.push({parts: parts.map(strip), numbers: numbers, options: []});
  };
  GroupReader.prototype.takeStem = function (line, text) {
    var m = NUMBERED.exec(text);
    if (!m) {
      fail(line, "an " + this.kind + " line reads <n> <stem> | A <option> | B <option> ...");
    }
    var number = parseInt(m[1], 10), pieces = m[2].split("|").map(strip);
    var stem = pieces[0], entries = pieces.slice(1);
    if (!stem) fail(line, "question " + number + " has no stem");
    if (boxes(stem).length) {
      fail(line, "question " + number + " is answered by letter: no box on its line");
    }
    var options = keyed(line, entries, LETTERS, LETTERED, "question " + number + ": option");
    var least = this.kind === "mcq2" ? 3 : 2;
    if (options.length < least) {
      fail(line, "question " + number + " needs " + least + " options or more");
    }
    var asked = [];
    for (var n = number; n < number + CHOICE[this.kind]; n++) asked.push(n);
    this.lines.push({parts: [stem], numbers: this.ask(line, asked), options: options});
  };
  GroupReader.prototype.takeItem = function (line, text) {
    var m = NUMBERED.exec(text);
    if (!m) fail(line, "an item of '" + this.kind + "' reads <n> <text> {n}");
    var number = parseInt(m[1], 10), rest = strip(m[2]), found = boxes(rest);
    if (found.length !== 1 || found[0] !== number) {
      fail(line, "question " + number + "'s item holds one box, {" + number + "}");
    }
    if (this.kind === "headings" && !HEADING_ITEM.test(rest)) {
      fail(line, "a headings item reads " + number + " Paragraph <L> {" + number + "}");
    }
    this.lines.push({parts: [rest], numbers: this.ask(line, [number]), options: []});
  };
  /* Record the questions one line asks: each once, inside the group. */
  GroupReader.prototype.ask = function (line, numbers) {
    var self = this;
    numbers.forEach(function (n) {
      if (n < self.first || n > self.last) {
        fail(line, "question " + n + " lies outside " + self.name);
      }
      if (self.asked[n]) fail(line, "question " + n + " is asked twice");
      self.asked[n] = true;
    });
    return numbers;
  };

  var sheet = {
    KINDS: KINDS, GAP_KINDS: GAP, CHOICE_KINDS: CHOICE, LIST_KINDS: LIST, ITEM_KINDS: ITEM,
    parse: function (text) {
      var groups = [], reader = null;
      lines(text).forEach(function (pair) {
        var line = pair[0], content = pair[1];
        if (content.indexOf("##") === 0) {
          if (reader) groups.push(reader.finish());
          var start = groups.length ? groups[groups.length - 1].last + 1 : null;
          reader = GroupReader.open(line, content, start);
        } else if (!reader) {
          fail(line, "a sheet starts with its first group: " + HEADER_SHAPE);
        } else {
          reader.add(line, content);
        }
      });
      if (!reader) fail(1, "the sheet has no group: " + HEADER_SHAPE);
      groups.push(reader.finish());
      return {groups: groups};
    },
    /* Every question the sheet asks, in order. */
    numbers: function (parsed) {
      var all = [];
      parsed.groups.forEach(function (g) {
        for (var n = g.first; n <= g.last; n++) all.push(n);
      });
      return all;
    }
  };

  /* ---- answers: the Answers field --------------------------------------------------------- */
  var MAX_OPTIONAL = 4;
  var ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"",
    "&#39;": "'", "&apos;": "'"};
  var PAIR = full("([A-Za-z])\\s*,\\s*([A-Za-z])");
  var GLYPHS = {"\u2019": "'", "\u2018": "'", "\u02bc": "'", "\u2010": "-", "\u2011": "-"};

  /* A stored field part as plain text: tags dropped, entities read, spacing single. */
  function plain(text) {
    var decoded = String(text).replace(/<[^>]*>/g, "")
      .replace(/&nbsp;|&amp;|&lt;|&gt;|&quot;|&#39;|&apos;/g, function (e) { return ENTITIES[e]; });
    return strip(decoded.replace(/\s+/g, " "));
  }
  /* Text as answers are compared: case, spacing and apostrophe or hyphen glyphs aside. */
  function fold(text) {
    var same = String(text).replace(/[\u2019\u2018\u02bc\u2010\u2011]/g, function (c) {
      return GLYPHS[c];
    });
    return strip(same.replace(/\s+/g, " ")).toLowerCase();
  }
  /* Every form of one alternative, folded: all optional parts kept first, then bit i dropping
     part i. */
  function alternativeForms(place, number, text) {
    var pieces = strip(text).split(/\(([^()]*)\)/);
    var fixed = pieces.filter(function (_, i) { return i % 2 === 0; });
    var optional = pieces.filter(function (_, i) { return i % 2 === 1; });
    if (fixed.some(function (p) { return p.indexOf("(") >= 0 || p.indexOf(")") >= 0; })) {
      fail(place, "question " + number + ": a ( ) is unclosed or nested");
    }
    if (!optional.every(function (p) { return strip(p); })) {
      fail(place, "question " + number + ": a ( ) holds nothing");
    }
    if (optional.length > MAX_OPTIONAL) {
      fail(place, "question " + number + ": " + MAX_OPTIONAL + " optional parts at most");
    }
    var forms = [];
    for (var dropped = 0; dropped < Math.pow(2, optional.length); dropped++) {
      var joined = fixed[0];
      for (var i = 0; i < optional.length; i++) {
        joined += ((dropped >> i) & 1 ? "" : optional[i]) + fixed[i + 1];
      }
      var form = fold(joined);
      if (!form) fail(place, "question " + number + ": an answer needs a word outside ( )");
      forms.push(form);
    }
    return forms;
  }
  function written(place, number, text) {
    if (!text) fail(place, "question " + number + " has no answer");
    var forms = [];
    text.split("/").forEach(function (alternative) {
      if (!strip(alternative)) fail(place, "question " + number + " has an empty alternative");
      alternativeForms(place, number, alternative).forEach(function (form) {
        if (forms.indexOf(form) < 0) forms.push(form);
      });
    });
    return {number: number, text: text, forms: forms, pair: []};
  }
  function paired(place, text, letters, numbers) {
    if (numbers.length < 2) {
      fail(place, "question " + numbers[0] + ": a pair of letters answers two questions");
    }
    var forms = [letters[1].toLowerCase(), letters[2].toLowerCase()];
    if (forms[0] === forms[1]) {
      fail(place, "question " + numbers[0] + ": a pair names two different letters");
    }
    var pair = [numbers[0], numbers[1]];
    return [{number: pair[0], text: text, forms: forms, pair: pair},
      {number: pair[1], text: text, forms: forms.slice(), pair: pair.slice()}];
  }

  var answers = {
    MAX_OPTIONAL: MAX_OPTIONAL,
    fold: fold,
    /* Read an Answers field against the questions it answers, in order (a sheet's numbers). */
    parse: function (text, numbers) {
      var parts = strip(text) ? String(text).split("||") : [], found = [];
      parts.forEach(function (part, index) {
        var place = index + 1;
        if (found.length >= numbers.length) {
          fail(place, "the key has more answers than its " + numbers.length + " questions");
        }
        var said = plain(part), letters = PAIR.exec(said);
        if (!letters) found.push(written(place, numbers[found.length], said));
        else found = found.concat(paired(place, said, letters, numbers.slice(found.length)));
      });
      if (found.length < numbers.length) {
        fail(Math.max(parts.length, 1), "the key answers " + found.length + " of " +
          numbers.length + " questions");
      }
      return {answers: found};
    },
    /* The key to one question, or null. */
    answer: function (key, number) {
      for (var i = 0; i < key.answers.length; i++) {
        if (key.answers[i].number === number) return key.answers[i];
      }
      return null;
    },
    /* Whether given answers question number right, on its own. */
    accepts: function (key, number, given) {
      var answer = answers.answer(key, number);
      if (!answer) throw new Error("the key does not answer question " + number);
      return answer.forms.indexOf(fold(given)) >= 0;
    },
    /* {question: right} for every question of the key; in an mcq2 pair a letter scores once. */
    mark: function (key, given) {
      var marks = {}, taken = {};
      key.answers.forEach(function (answer) {
        var said = fold(given[answer.number] == null ? "" : given[answer.number]);
        var right = answer.forms.indexOf(said) >= 0;
        if (right && answer.pair.length) {
          var token = answer.pair.join(",") + ":" + said;
          right = !taken[token];
          taken[token] = true;
        }
        marks[answer.number] = right;
      });
      return marks;
    }
  };

  /* ---- script: a Listening transcript --------------------------------------------------- */
  var SPOKEN = /^([A-Z])\(([fm])\):([\s\S]*)$/;
  function scriptLine(place, part) {
    var spoken = SPOKEN.exec(strip(String(part).replace(/&nbsp;|\u00a0/g, " ")));
    if (!spoken) fail(place, "a script line opens with its speaker and sex: A(f): or B(m):");
    var words = spoken[3], mark = /\[Q(\d+)\]/g, m, questions = [];
    while ((m = mark.exec(words))) {
      if (!strip(words.slice(m.index + m[0].length))) {
        fail(place, "[Q" + m[1] + "] stands right before its answer's words");
      }
      questions.push(parseInt(m[1], 10));
    }
    var text = strip(words.replace(/\[Q(\d+)\]/g, "").replace(/\s+/g, " "));
    if (/\[q/i.test(text)) fail(place, "a question marker reads [Qn], as [Q3]");
    if (!text) fail(place, "the line has no words");
    return {speaker: spoken[1], sex: spoken[2], text: text, questions: questions};
  }
  var script = {
    parse: function (text) {
      if (!strip(text)) return {lines: []};
      var found = [], marked = {}, sexes = {};
      String(text).split("||").forEach(function (part, index) {
        var place = index + 1, line = scriptLine(place, part);
        if (!sexes.hasOwnProperty(line.speaker)) sexes[line.speaker] = [line.sex, place];
        var known = sexes[line.speaker];
        if (known[0] !== line.sex) {
          fail(place, "speaker " + line.speaker + " was " + line.speaker + "(" + known[0] +
            ") on line " + known[1]);
        }
        line.questions.forEach(function (n) {
          if (marked.hasOwnProperty(n)) {
            fail(place, "question " + n + " is marked twice, first on line " + marked[n]);
          }
          marked[n] = place;
        });
        found.push(line);
      });
      return {lines: found};
    },
    /* The index, from 0, of the line marked [Q<number>], or -1. */
    lineOf: function (parsed, number) {
      for (var i = 0; i < parsed.lines.length; i++) {
        if (parsed.lines[i].questions.indexOf(number) >= 0) return i;
      }
      return -1;
    },
    /* The marked questions, in the order they are heard. */
    numbers: function (parsed) {
      var all = [];
      parsed.lines.forEach(function (line) { all = all.concat(line.questions); });
      return all;
    }
  };

  /* ---- cues: where each answer is heard in a real recording ------------------------------ */
  var CUE = /^(\d+)@(\d{1,2}):([0-5]\d(?:\.\d+)?)$/;
  var cues = {
    parse: function (text) {
      var times = {};
      if (!strip(text)) return {times: times};
      String(text).split("||").forEach(function (part, index) {
        var place = index + 1, cue = CUE.exec(strip(part));
        if (!cue) fail(place, "a cue reads <n>@mm:ss or <n>@mm:ss.s, as 3@01:42");
        var number = parseInt(cue[1], 10);
        if (times.hasOwnProperty(number)) fail(place, "question " + number + " has two cues");
        times[number] = parseInt(cue[2], 10) * 60 + parseFloat(cue[3]);
      });
      return {times: times};
    }
  };

  return {sheet: sheet, answers: answers, script: script, cues: cues, MarkupError: MarkupError};
})();
/* ielts-markup:end */
</script>
<script>
/* ielts-paper:begin */
/* IELTS answer paper: a question sheet read by IELTSMarkup, drawn as the computer test draws it,
   answered, marked, and listed on the back. Copy this block byte for byte into every side of
   the Listening and Reading Exam templates, after the kit and the markup it uses. A gap is a
   box, an mcq or a TRUE/FALSE/NOT GIVEN item a row of buttons (keys 1-4), a heading or a list
   entry a drop-down; a question's number flags it for review.
   draw(box, sheet, o) -> the paper: given() {n: answer}; focus(n); pick(i) and move(step) on
   the current question; lock(); show(marks, key) (Check, without Omnia). o: letters (the
   choices of a matching-info group printed without its list: the passage's paragraph
   letters), changed(n), focused(n), flagged(n, on).
   results(box, sheet, key, given, marks, extra) lists each question on the back: right or
   wrong, the answer given, the key; extra(row, n, index) adds a template's own (a jump to the
   evidence, a play button). */
window.IELTSPaper = (function () {
  var K = window.IELTSKit, P = {};
  var WORDS = {tfng: ["TRUE", "FALSE", "NOT GIVEN"], ynng: ["YES", "NO", "NOT GIVEN"]};
  var LISTED = ["match", "matching-info", "features", "endings", "headings"];

  function html(el, text) {
    el.innerHTML = text;
    return el;
  }
  /* text into el, each {n} replaced by box(n), the rest kept as HTML. */
  function fill(el, text, box) {
    String(text).split(/\{(\d+)\}/).forEach(function (piece, i) {
      if (i % 2) el.appendChild(box(parseInt(piece, 10)));
      else if (piece) html(K.el(el, "span"), piece);
    });
    return el;
  }
  function range(g) {
    return g.first === g.last ? "Question " + g.first : "Questions " + g.first + "–" + g.last;
  }

  P.draw = function (box, sheet, o) {
    var opts = o || {}, controls = {}, numbers = [], flags = {}, current = null, locked = false;
    function changed(n) {
      if (opts.changed) opts.changed(n);
    }
    function focused(n) {
      current = n;
      if (opts.focused) opts.focused(n);
    }
    /* The question's number: a button that flags it for review. */
    function badge(parent, n) {
      var b = K.button(parent, "ie-qn", String(n), function () {
        flags[n] = !flags[n];
        b.classList.toggle("ie-flagged", flags[n]);
        if (opts.flagged) opts.flagged(n, flags[n]);
      });
      b.title = "Flag for review";
      return b;
    }
    function add(n, control) {
      controls[n] = control;
      numbers.push(n);
    }
    function input(n) {
      var wrap = K.el(null, "span", "ie-gap"), field = K.el(null, "input", "ie-in");
      badge(wrap, n);
      wrap.appendChild(field);
      field.type = "text";
      field.setAttribute("autocomplete", "off");
      field.setAttribute("autocapitalize", "off");
      field.setAttribute("spellcheck", "false");
      field.setAttribute("aria-label", "Answer " + n);
      field.addEventListener("input", function () { changed(n); });
      field.addEventListener("focus", function () { focused(n); });
      field.addEventListener("keydown", function (ev) {
        if (ev.key !== "Enter") return;
        ev.preventDefault();
        ev.stopPropagation();
        move(1);
      });
      add(n, {row: wrap, badge: wrap.firstChild, focus: field,
        get: function () { return String(field.value || "").trim(); },
        lock: function () { field.disabled = true; }});
      return wrap;
    }
    function dropdown(n, choices) {
      var wrap = K.el(null, "span", "ie-gap"), sel = K.el(null, "select", "ie-sel");
      badge(wrap, n);
      wrap.appendChild(sel);
      sel.setAttribute("aria-label", "Answer " + n);
      K.el(sel, "option", "", "–").setAttribute("value", "");
      choices.forEach(function (value) {
        K.el(sel, "option", "", value).setAttribute("value", value);
      });
      sel.addEventListener("change", function () { changed(n); });
      sel.addEventListener("focus", function () { focused(n); });
      add(n, {row: wrap, badge: wrap.firstChild, focus: sel,
        get: function () { return String(sel.value || ""); },
        lock: function () { sel.disabled = true; }});
      return wrap;
    }
    /* A row of buttons answering the numbers whose badges are given (one, or an mcq2 pair
       taking two picks): values shown, labels (A, B...) answered with when there are some. */
    function buttons(parent, badges, values, labels) {
      var ns = Object.keys(badges).map(Number), picks = [], all = [];
      var row = K.el(parent, "span", "ie-choices");
      values.forEach(function (value, i) {
        var b = K.button(row, "ie-choice", "", function () { choose(i); });
        K.el(b, "span", "ie-key", labels ? labels[i] : value);
        if (labels) K.el(b, "span", "ie-choice-text", value);
        b.addEventListener("focus", function () { focused(ns[0]); });
        all.push(b);
      });
      function choose(i) {
        if (locked) return;
        var value = labels ? labels[i] : values[i], at = picks.indexOf(value);
        if (at >= 0) picks.splice(at, 1);
        else if (ns.length === 1) picks = [value];
        else if (picks.length < ns.length) picks.push(value);
        all.forEach(function (b, j) {
          b.classList.toggle("ie-picked", picks.indexOf(labels ? labels[j] : values[j]) >= 0);
        });
        focused(ns[0]);
        ns.forEach(changed);
      }
      ns.forEach(function (n, place) {
        add(n, {row: row, badge: badges[n], focus: all[0], pick: choose, count: values.length,
          get: function () { return picks[place] || ""; },
          lock: function () { all.forEach(function (b) { b.disabled = true; }); }});
      });
      return row;
    }
    function letters(g) {
      if (g.options.length) return g.options.map(function (c) { return c.key; });
      return (opts.letters && opts.letters.length ? opts.letters : "ABCDEFGH".split(""));
    }
    function line(section, g, ln) {
      if (g.kind === "mcq" || g.kind === "mcq2") {
        var q = K.el(section, "div", "ie-q"), stem = K.el(q, "div", "ie-stem ie-text"), own = {};
        ln.numbers.forEach(function (n) { own[n] = badge(stem, n); });
        html(K.el(stem, "span"), ln.parts[0]);
        buttons(q, own, ln.options.map(function (c) { return c.text; }),
          ln.options.map(function (c) { return c.key; }));
        return;
      }
      if (WORDS[g.kind]) {
        var item = K.el(section, "div", "ie-q"), n = ln.numbers[0], one = {};
        var text = K.el(item, "div", "ie-stem ie-text");
        one[n] = badge(text, n);
        html(K.el(text, "span"), ln.parts[0].replace("{" + n + "}", "").trim());
        buttons(item, one, WORDS[g.kind]);
        return;
      }
      var choices = LISTED.indexOf(g.kind) >= 0 ? letters(g) : g.box.length ? g.box : null;
      var box = choices ? function (n) { return dropdown(n, choices); } : input;
      if (g.kind === "table") {
        var table = section.querySelector("table") || K.el(section, "table", "ie-table");
        var tr = K.el(table, "tr");
        var head = !ln.numbers.length && table.children.length === 1;
        ln.parts.forEach(function (cell) {
          fill(K.el(tr, head ? "th" : "td", "ie-text"), cell, box);
        });
      } else if (g.kind === "flow") {
        ln.parts.forEach(function (step) {
          if (section.querySelector(".ie-step")) K.el(section, "div", "ie-arrow", "↓");
          fill(K.el(section, "div", "ie-step ie-text"), step, box);
        });
      } else {
        var cls = ln.numbers.length ? "ie-line ie-text" : "ie-line ie-title ie-text";
        fill(K.el(section, "div", cls), ln.parts[0], box);
      }
    }
    sheet.groups.forEach(function (g) {
      var section = K.el(box, "section", "ie-group ie-kind-" + g.kind);
      K.el(section, "div", "ie-group-head", range(g));
      html(K.el(section, "div", "ie-instr ie-text"), g.instruction);
      if (g.box.length) K.el(section, "div", "ie-wordbox", g.box.join("  ·  "));
      if (g.options.length) {
        var list = K.el(section, "div", "ie-list");
        g.options.forEach(function (c) {
          var entry = K.el(list, "div", "ie-entry ie-text");
          K.el(entry, "b", "", c.key);
          html(K.el(entry, "span"), c.text);
        });
      }
      g.lines.forEach(function (ln) { line(section, g, ln); });
    });

    function focus(n) {
      var c = controls[n];
      if (!c) return false;
      focused(n);
      K.show(c.row);
      if (c.focus && c.focus.focus) {
        try { c.focus.focus(); } catch (e) { /* a preview may not focus */ }
      }
      return true;
    }
    function move(step) {
      var at = numbers.indexOf(current), next = numbers[at < 0 ? 0 : at + step];
      return next !== undefined ? focus(next) : false;
    }
    return {
      numbers: numbers,
      flags: flags,
      current: function () { return current; },
      given: function () {
        var given = {};
        numbers.forEach(function (n) { given[n] = controls[n].get(); });
        return given;
      },
      focus: focus,
      move: move,
      /* Keys 1-4: the i-th choice of the current question, when it is answered by buttons. */
      pick: function (i) {
        var c = controls[current];
        if (!c || !c.pick || i >= c.count || locked) return false;
        c.pick(i);
        return true;
      },
      lock: function () {
        locked = true;
        numbers.forEach(function (n) { controls[n].lock(); });
      },
      /* Check, without Omnia: each answer right or wrong, the key beside a wrong one. */
      show: function (marks, key) {
        numbers.forEach(function (n) {
          var c = controls[n], answer = window.IELTSMarkup.answers.answer(key, n);
          c.badge.classList.add(marks[n] ? "ie-ok" : "ie-bad");
          if (!marks[n] && answer && !c.row.ieKeyShown) {
            c.row.ieKeyShown = true;
            K.el(c.row, "span", "ie-key-shown", "→ " + answer.text);
          }
        });
      }
    };
  };

  /* The back's list: one row per question, the key always, right or wrong once answered. */
  P.results = function (box, sheet, key, given, marks, extra) {
    var M = window.IELTSMarkup;
    M.sheet.numbers(sheet).forEach(function (n, index) {
      var answer = M.answers.answer(key, n), said = given ? given[n] || "" : "";
      var state = marks ? (marks[n] ? "ie-ok" : "ie-bad") : "ie-off";
      var row = K.el(box, "div", "ie-res " + state);
      K.el(row, "span", "ie-qn", String(n));
      if (marks) K.el(row, "span", "ie-res-mark", marks[n] ? "✓" : "✗");
      if (marks && !marks[n]) K.el(row, "span", "ie-res-you", said || "–");
      K.el(row, "span", "ie-res-key",
        (marks && !marks[n] ? "→ " : "") + (answer ? answer.text : ""));
      if (extra) extra(row, n, index);
    });
  };
  return P;
})();
/* ielts-paper:end */
</script>
<script>
/* ielts-audio:begin */
/* IELTS audio: a field's clips played in order, in every Anki app, with Omnia or without (the
   #avAud + #dynPlayer pattern of AnkiVocabulary and Interview Speaking, ADR-102). Copy this
   block byte for byte into every IELTS card side that plays audio. The side holds its audio
   fields raw in a hidden <div id="avAud" hidden>, one <span data-aud="role"> per field, and
   one <audio id="dynPlayer" preload="auto"></audio>; a field may hold several <audio src>
   clips, each a whole file or a stretch of one (name.mp3#t=101.2,114.8).
   clips(role) -> [{file, start, end, url}]; play(clips, o) plays them one after another (o:
   started(i, clip), done()) and returns {stop}; replayWith(run): R and Omnia's replay run it
   again; once(): replay does nothing (an Exam's audio is heard once); aiVoice(chip, clips)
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
  function start(p, url) {
    try { p.pause(); } catch (e) { /* not playing */ }
    p.src = url;
    try { p.load(); } catch (e) { /* loads on play */ }
    var promise = null;
    try { promise = p.play(); } catch (e) { return; }
    /* Heard only once it really starts: a blocked start leaves the headphones asleep. */
    if (!promise || !promise.then) { lastPlayed(true); return; }
    promise.then(function () { lastPlayed(true); }, function (err) {
      if (err && err.name === "NotAllowedError") { blocked(); return; }
      if (url.charAt(0) === "/" || url.indexOf("data:") === 0) return;
      p.src = "/" + url;   /* some apps resolve media from the root */
      try { p.load(); } catch (e2) { /* loads on play */ }
      try {
        var again = p.play();
        if (again && again.catch) again.catch(function () { /* nothing more to try */ });
      } catch (e3) { /* nothing more to try */ }
    });
  }
  A.play = function (clips, o) {
    var opts = o || {}, p = document.getElementById("dynPlayer"), i = 0, stopped = false;
    function clear() {
      if (!p) return;
      p.onended = null;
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
      start(p, clip.url);
    }
    function begin() {
      if (!p || !clips.length) {
        if (opts.done) opts.done();
        return;
      }
      if (Date.now() - lastPlayed(false) <= setting("AV_IDLE_MS", 5000)) { next(); return; }
      clear();
      p.onended = next;
      start(p, silence());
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
</script>
<script>
/* Reading Exam: the passage and the paper, read the same way on both sides. The same block
   follows the shared blocks on both sides of the Exam card. */
window.IELTSReading = (function () {
  var K = window.IELTSKit, M = window.IELTSMarkup, R = {};
  /* {sheet, key} from the Questions and Answers fields, or {sheet, error} naming the field and
     the line (a part, in Answers) that breaks the exam markup. */
  R.read = function () {
    var sheet = null;
    try {
      sheet = M.sheet.parse(K.html("questions"));
      return {sheet: sheet, key: M.answers.parse(K.html("answers"), M.sheet.numbers(sheet))};
    } catch (e) {
      if (!(e instanceof M.MarkupError)) throw e;
      return {sheet: sheet, error: (sheet ? "Answers, part " : "Questions, line ") + e.line +
        ": " + e.message};
    }
  };
  /* The passage in box (it holds the Paragraphs field): one block per || part, lettered A, B...
     when a question names paragraphs by letter (headings, matching information). The blocks
     and their letters. */
  R.passage = function (box, sheet) {
    var lettered = !!sheet && sheet.groups.some(function (g) {
      return g.kind === "headings" || g.kind === "matching-info";
    });
    var parts = K.parts(String(box.innerHTML || "")), blocks = [], letters = [];
    box.textContent = "";
    parts.forEach(function (part, i) {
      var block = K.el(box, "div", "ie-block");
      if (lettered) {
        letters.push(String.fromCharCode(65 + i));
        K.el(block, "span", "ie-letter", letters[i]);
      }
      K.el(block, "div", "ie-passage ie-text").innerHTML = part;
      blocks.push(block);
    });
    return {blocks: blocks, letters: letters};
  };
  /* A markup error, shown where the questions would be. */
  R.problem = function (el, message) {
    el.textContent = "This card's " + message + ". Answer on paper, then flip and grade yourself.";
    el.classList.remove("ie-hide");
  };
  /* "Questions 14–26" for a sheet. */
  R.range = function (sheet) {
    var numbers = M.sheet.numbers(sheet), first = numbers[0], last = numbers[numbers.length - 1];
    return first === last ? "Question " + first : "Questions " + first + "–" + last;
  };
  return R;
})();
</script>
<script>
/* Reading Exam front: the computer-delivered test. The passage on the left, the questions on
   the right (tabs on a phone), the clock from ExamCard's minutes, select-to-highlight, flags,
   and the question navigator along the bottom. Finish (or 0:00) marks the paper, reports the
   score to Omnia's Answer Grading and turns the card over; without Omnia, Check marks it here
   and you grade yourself. A Reading note has no audio: the shared player (IELTSAudio) is here
   as on every IELTS card, and plays nothing. */
(function () {
  var K = window.IELTSKit, S = window.IELTSShell, M = window.IELTSMarkup;
  var P = window.IELTSPaper, R = window.IELTSReading, root = document.getElementById("ie-exam");
  if (!K || !S || !M || !P || !R || !root) return;
  var paperBox = document.getElementById("ie-paper"), result = document.getElementById("ie-result");
  var how = document.getElementById("ie-how"), nav = document.getElementById("ie-nav");
  var range = document.getElementById("ie-range");
  var read = R.read(), passage = R.passage(document.getElementById("ie-passage"), read.sheet);
  var tab = S.tabs(root), paper = null, navigator = null, sitting = null;
  S.highlight([document.getElementById("ie-left"), document.getElementById("ie-right")]);
  if (read.error) {
    R.problem(document.getElementById("ie-problem"), read.error);
    paperBox.innerHTML = K.html("questions");
    nav.classList.add("ie-hide");
  } else {
    range.textContent = R.range(read.sheet);
    range.classList.remove("ie-hide");
    paper = P.draw(paperBox, read.sheet, {letters: passage.letters, changed: paint,
      focused: paint, flagged: paint});
    navigator = S.navigator(nav, paper.numbers, function (n) {
      tab("right");
      paper.focus(n);
    });
  }
  sitting = S.sitting({
    root: root, minutes: parseFloat(K.raw("examcard")) || CFG.MINUTES,
    clock: document.getElementById("ie-clock"), amberMinutes: CFG.AMBER_MINUTES,
    amberShare: CFG.AMBER_SHARE, finishAtTimeUp: CFG.FINISH_AT_TIME_UP,
    button: document.getElementById("ie-finish"), finishLabel: "Finish ▸", checkLabel: "Check",
    flipAfterMs: CFG.FLIP_AFTER_MS,
    collect: paper ? paper.given : null,
    score: paper ? function (given) {
      var marks = M.answers.mark(read.key, given), correct = 0;
      paper.numbers.forEach(function (n) { if (marks[n]) correct += 1; });
      return {correct: correct, total: paper.numbers.length, marks: marks};
    } : null,
    finished: function (state, live) {
      K.keys(root, null);
      root.classList.add("ie-done");
      if (!paper) return;
      paper.lock();
      result.textContent = state.correct + " / " + state.total + " right";
      result.className = "ie-result " + (state.correct === state.total ? "ie-good" : "ie-wrong");
      if (!live) {
        paper.show(state.marks, read.key);
        how.textContent = "Flip for the key and why, then grade yourself";
      }
    }
  });
  function paint() {
    if (!sitting || !paper) return;
    sitting.changed();
    sitting.state.flags = paper.flags;
    var given = paper.given(), answered = {};
    paper.numbers.forEach(function (n) { answered[n] = given[n] !== ""; });
    navigator.paint(answered, paper.flags, paper.current());
  }
  K.keys(root, function (key) {
    if (!paper || sitting.state.done) return false;
    if (/^[1-4]$/.test(key)) return paper.pick(Number(key) - 1);
    if (key === "ArrowRight") return paper.move(1);
    if (key === "ArrowLeft") return paper.move(-1);
    return false;
  });
  paint();
})();
</script>
{{/ExamCard}}
```

```html back
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    TARGET_BAND: 7.5,   // the band you aim for: the back says what it needs on this passage
    // Academic Reading: a raw score out of 40 and the band it is about (it varies a little
    // from test to test)
    BANDS: [[39, 9], [37, 8.5], [35, 8], [33, 7.5], [30, 7], [27, 6.5], [23, 6], [19, 5.5],
      [15, 5], [13, 4.5], [10, 4]]
  };
  /* ===== end of settings ===== */
</script>
<div class="ie ie-reading ie-exam ie-back" id="ie-exam">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Reading</span><span class="ie-chip ie-kind">{{#Section}}Passage {{Section}}{{/Section}}{{^Section}}Passage{{/Section}}</span><span class="ie-chip ie-hide" id="ie-range"></span>
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-grade" id="ie-grade"></div>
  <div class="ie-bandline" id="ie-bandline"></div>
  <div class="ie-problem ie-hide" id="ie-problem"></div>
  <div class="ie-results" id="ie-results"></div>
  {{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}
  <details class="ie-fold" id="ie-passage-fold"><summary>Passage</summary><div class="ie-fold-body">{{#Title}}<div class="ie-title">{{Title}}</div>{{/Title}}<div class="ie-blocks" id="ie-passage">{{Paragraphs}}</div></div></details>
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>⤷ shows where the passage gives the answer.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-questions">{{Questions}}</div><div id="ie-d-answers">{{Answers}}</div><div id="ie-d-evidence">{{Evidence}}</div><div id="ie-d-why">{{Why}}</div></div>
<script>
/* ielts-kit:begin */
/* IELTS card kit: what every IELTS card side does the same way. Copy this block byte for byte
   into every side of every IELTS card template, before any other IELTS script (a side shown
   alone, in a preview or another app, still has it). It works without Omnia: every pycmd call
   is behind typeof pycmd, and window.omniaCard (Omnia's card facts) is optional.
   Fields are read from the side's hidden data block, one element per field with the id
   ie-d-<name> (lower case): raw() is its text, html() its HTML (for a field whose lines or
   inline tags matter). Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.IELTSKit = (function () {
  var K = {onKey: null};
  var STORE = "ielts.last";

  K.live = function () {
    return typeof pycmd === "function";
  };
  K.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  K.button = function (parent, cls, text, onClick) {
    var b = K.el(parent, "button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* A field's text, the editor's non-breaking spaces as plain ones. */
  K.raw = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.textContent).replace(/\u00a0/g, " ").trim() : "";
  };
  /* A field's HTML as the browser holds it. A ">" in its text comes back as "&gt;"; it is put
     back, so a flow-chart's " > " reads as stored. */
  K.html = function (name) {
    var node = document.getElementById("ie-d-" + name);
    return node ? String(node.innerHTML || "").replace(/&gt;/g, ">") : "";
  };
  /* A || list field's parts, trimmed; blanks kept when keepBlank (an Exam's per-question list). */
  K.parts = function (text, keepBlank) {
    var parts = String(text || "").split("||").map(function (s) { return s.trim(); });
    return keepBlank ? parts : parts.filter(Boolean);
  };
  /* What Omnia tells the template about the card on screen, or null (no Omnia, a preview). */
  K.card = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note (its ID field). */
  K.key = function () {
    var m = K.card();
    return m ? "card:" + m.card_id : "note:" + K.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page), with
     sessionStorage for apps that load the back as a new page. */
  K.save = function (state) {
    window.__ieLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  K.load = function () {
    var key = K.key(), state = window.__ieLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* What lasts between reviews on this device (an Exam's last time), keyed by the card. */
  K.remember = function (name, value) {
    var key = "ielts." + name + "." + K.key();
    try {
      var before = window.localStorage.getItem(key);
      if (value !== undefined) window.localStorage.setItem(key, String(value));
      return before;
    } catch (e) { return null; }
  };
  /* The score to Omnia's answer events (Answer Grading grades the card from it), sent as the
     compact quiz message whose name the caller passes. Omnia tells a card that runs its own
     quiz by that name in the card's template, so the name stands only in a template that
     reports, never in this kit (Memory Stages would leave a card that only shares the kit to
     a quiz it does not have). The message names the card, so a late report never grades
     another. done(ease) is told the grade Omnia gave (0: none). */
  K.report = function (message, correct, total, elapsedMs, done) {
    if (!K.live()) return false;
    var m = K.card();
    message += ":" + correct + ":" + total + ":" + Math.max(0, Math.round(elapsedMs)) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        if (done) done(reply && reply.ok ? reply.ease || 0 : 0);
      });
    } catch (e) { return false; }
    return true;
  };
  /* Turn the card over after ms, unless it has left the screen (root). */
  K.flip = function (root, ms) {
    if (!K.live()) return;
    setTimeout(function () {
      if (root.isConnected) pycmd("ans");
    }, ms || 0);
  };
  K.EASE = ["", "Again", "Hard", "Good", "Easy"];
  /* m:ss of a duration in ms (negative: "+m:ss" over). */
  K.fmt = function (ms) {
    var over = ms < 0, s = Math.floor(Math.abs(ms) / 1000);
    var text = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    return over ? "+" + text : text;
  };
  /* A countdown in el from seconds. Soft: past zero it counts on in amber ("+0:07"). Hard: amber
     from amberMs left, then up() at zero. Stops when el leaves the screen. */
  K.clock = function (el, seconds, opts) {
    var o = opts || {}, started = Date.now(), total = seconds * 1000, stopped = false;
    function tick() {
      if (stopped || !el.isConnected) return;
      var left = total - (Date.now() - started);
      if (!o.soft && left <= 0) {
        el.textContent = (o.prefix || "") + "0:00";
        el.classList.add("ie-time-up");
        stopped = true;
        if (o.up) o.up();
        return;
      }
      el.textContent = (o.prefix || "") + K.fmt(left);
      el.classList.toggle("ie-amber", left <= (o.soft ? 0 : o.amberMs || 0));
      setTimeout(tick, 1000);
    }
    tick();
    return {
      stop: function () { stopped = true; },
      elapsed: function () { return Date.now() - started; }
    };
  };
  /* Keys for the card in root: fn(key, event) returns true when it used the key. One listener
     for the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, and leaves a key typed into a box alone unless boxes is set. */
  K.keys = function (root, fn, boxes) {
    K.onKey = fn ? {root: root, fn: fn, boxes: !!boxes} : null;
  };
  if (!window.__ieKeysBound) {
    window.__ieKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.IELTSKit && window.IELTSKit.onKey;
      var tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (!hook.boxes && (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT")) return;
      if (hook.fn(ev.key, ev)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what the card declares
     (kind "choice": options as shown) and posts an "omnia-voice" event, applied as a tap or a
     key would be. One listener per page, pointed at the card on screen. */
  K.voice = function (root, kind, options, apply) {
    if (!K.live()) return;
    var m = K.card(), card = m ? m.card_id : null, data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.ieVoice = function (d) {
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && d.understood) apply(d);
    };
    if (!window.ieVoiceListening) {
      window.ieVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ieVoice) window.ieVoice(ev.detail || {});
      });
    }
  };
  /* The band chip from a band::7.5 tag (none: no chip). */
  K.band = function (chip) {
    if (!chip) return;
    var m = /(?:^|\s)band::(\d(?:\.5)?)(?=\s|$)/i.exec(K.raw("tags"));
    if (m) {
      chip.textContent = "band " + m[1];
      chip.classList.remove("ie-hide");
    }
  };
  /* Wrap the first stretch of root's text that reads needle (case, spacing and line breaks
     aside) in <mark class=cls>, across inline tags; the first mark, or null when not found. */
  K.mark = function (root, needle, cls) {
    var want = String(needle || "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
    if (!want || !root) return null;
    var flat = "", at = [];
    (function walk(node) {
      var kids = node.childNodes || [];
      for (var i = 0; i < kids.length; i++) {
        var kid = kids[i];
        if (kid.nodeType === 3) {
          var s = kid.nodeValue || "";
          for (var j = 0; j < s.length; j++) {
            var c = /[\s\u00a0]/.test(s.charAt(j)) ? " " : s.charAt(j).toLowerCase();
            if (c.length !== 1) c = s.charAt(j);
            if (c === " " && (!flat || flat.charAt(flat.length - 1) === " ")) continue;
            flat += c;
            at.push([kid, j]);
          }
        } else if (kid.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(kid.tagName)) {
          walk(kid);
        }
      }
    })(root);
    var start = flat.indexOf(want);
    if (start < 0) return null;
    var runs = [];
    for (var k = start; k < start + want.length; k++) {
      var last = runs[runs.length - 1];
      if (last && last.node === at[k][0]) last.to = at[k][1] + 1;
      else runs.push({node: at[k][0], from: at[k][1], to: at[k][1] + 1});
    }
    var first = null;
    runs.forEach(function (run) {
      var text = run.node.nodeValue, parent = run.node.parentNode;
      var mark = document.createElement("mark");
      mark.className = cls;
      mark.appendChild(document.createTextNode(text.slice(run.from, run.to)));
      var before = text.slice(0, run.from), after = text.slice(run.to);
      if (before) parent.insertBefore(document.createTextNode(before), run.node);
      parent.insertBefore(mark, run.node);
      if (after) parent.insertBefore(document.createTextNode(after), run.node);
      parent.removeChild(run.node);
      first = first || mark;
    });
    return first;
  };
  /* Undo mark(): every <mark class=cls> in root gives its text back. */
  K.unmark = function (root, cls) {
    var marks = root.querySelectorAll("mark." + cls);
    for (var i = 0; i < marks.length; i++) {
      var mark = marks[i], parent = mark.parentNode;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
    }
  };
  /* Bring el into view, gently where the browser can. */
  K.show = function (el) {
    if (el && el.scrollIntoView) {
      try {
        el.scrollIntoView({block: "center", behavior: "smooth"});
      } catch (e) { el.scrollIntoView(); }
    }
  };
  return K;
})();
window.IELTSKit.band(document.getElementById("ie-band"));
/* ielts-kit:end */
</script>
<script>
/* ielts-shell:begin */
/* IELTS Exam shell: the computer-delivered test's frame, shared by every IELTS Exam card. Copy
   this block byte for byte into every side of the four Exam templates, right after the kit
   (ielts-kit), which it uses. It draws nothing on its own; a template calls it:
   tabs(root) - on a narrow screen the left pane (passage, sheet, task) and the right pane
     (questions, answer box) are tabs; select(pane) shows one;
   highlight(panes) - select text to highlight it, as in the test; tap a highlight to clear it;
   navigator(box, numbers, jump) - the bottom row of question numbers: answered filled,
     flagged with a flag, the current one outlined;
   sitting(o) - one sitting of the front: the countdown, the attempt kept for the back, and
     Finish: it scores (o.score), reports the score to Omnia and turns the card over; with no
     Omnia (no pycmd) it is a Check button and the learner grades the card;
   review(o) - the back: the front's attempt, scored and reported here when the card was turned
     over before Finish (Space or Enter);
   times(state) - this sitting's time and the last one's, kept on this device. */
window.IELTSShell = (function () {
  var K = window.IELTSKit, S = {};
  function each(list, fn) {
    Array.prototype.forEach.call(list || [], fn);
  }
  /* The nearest element up from node (itself included) carrying cls, below stop; or null. */
  function up(node, cls, stop) {
    for (var n = node; n && n !== stop; n = n.parentNode) {
      if (n.nodeType === 1 && n.classList.contains(cls)) return n;
    }
    return null;
  }

  /* Phone: the two panes are tabs, the .ie-tab buttons in root naming theirs in data-pane
     ("left" or "right"); root gets ie-on-left or ie-on-right, and a wide screen shows both. */
  S.tabs = function (root) {
    var tabs = root.querySelectorAll(".ie-tab");
    function select(pane) {
      root.classList.remove("ie-on-left", "ie-on-right");
      root.classList.add("ie-on-" + pane);
      each(tabs, function (tab) {
        tab.classList.toggle("ie-tab-on", tab.getAttribute("data-pane") === pane);
      });
    }
    each(tabs, function (tab) {
      tab.addEventListener("click", function () { select(tab.getAttribute("data-pane")); });
    });
    select("left");
    return select;
  };

  /* Select to highlight, inside one block of text (an element with the class ie-text), never
     across an answer box; a tap on a highlight clears it. */
  S.highlight = function (panes) {
    each(panes, function (pane) {
      if (!pane) return;
      function mark(ev) {
        var tag = ev && ev.target && ev.target.tagName;
        if (/^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(tag || "")) return;
        var sel = window.getSelection ? window.getSelection() : null;
        if (!sel || sel.isCollapsed || !sel.rangeCount) return;
        var range = sel.getRangeAt(0), zone = up(range.startContainer, "ie-text", pane);
        if (!zone || zone !== up(range.endContainer, "ie-text", pane)) return;
        var copy = range.cloneContents(), boxes = "input, select, textarea, button, mark";
        if (copy.querySelector && copy.querySelector(boxes)) return;
        var hl = document.createElement("mark");
        hl.className = "ie-hl";
        try {
          hl.appendChild(range.extractContents());
          range.insertNode(hl);
        } catch (e) { return; }
        sel.removeAllRanges();
      }
      pane.addEventListener("mouseup", mark);
      pane.addEventListener("touchend", mark);
      pane.addEventListener("click", function (ev) {
        var hl = up(ev.target, "ie-hl", pane);
        if (!hl) return;
        var parent = hl.parentNode;
        while (hl.firstChild) parent.insertBefore(hl.firstChild, hl);
        parent.removeChild(hl);
      });
    });
  };

  /* The question navigator: one button per number; jump(n) when one is pressed. paint(answered,
     flagged, current) shows each question's state ({n: true} maps). */
  S.navigator = function (box, numbers, jump) {
    var buttons = {};
    numbers.forEach(function (n) {
      buttons[n] = K.button(box, "ie-nav-q", String(n), function () { jump(n); });
    });
    return {
      paint: function (answered, flagged, current) {
        numbers.forEach(function (n) {
          var b = buttons[n];
          b.classList.toggle("ie-nav-on", !!answered[n]);
          b.classList.toggle("ie-nav-flag", !!flagged[n]);
          b.classList.toggle("ie-nav-now", n === current);
          b.setAttribute("aria-label", "Question " + n + (answered[n] ? ", answered" : "") +
            (flagged[n] ? ", flagged" : ""));
        });
      }
    };
  };

  /* One sitting of an Exam front. o: root; minutes; clock (element or null); amberMinutes and
     amberShare (the clock turns amber at whichever is less); finishAtTimeUp; button (Finish,
     or Check without Omnia) with finishLabel and checkLabel; flipAfterMs; collect() (the
     answers so far, kept as they change); score(given) -> {correct, total, marks} or null (a
     card graded on its back); finished(state, live). Returns {state, changed, finish}. */
  S.sitting = function (o) {
    var state = {key: K.key(), started: Date.now(), given: {}, flags: {}, done: false};
    var clock = null;
    function changed() {
      if (state.done) return;
      state.given = o.collect ? o.collect() : {};
      K.save(state);
    }
    function finish(why) {
      if (state.done) return;
      changed();
      state.done = true;
      state.why = why;
      state.elapsed = Date.now() - state.started;
      if (clock) clock.stop();
      score(o, state);
      if (o.finished) o.finished(state, K.live());
      K.flip(o.root, o.flipAfterMs);
    }
    K.save(state);
    if (o.clock && o.minutes > 0) {
      var total = o.minutes * 60000;
      clock = K.clock(o.clock, o.minutes * 60, {
        prefix: "⏱ ",
        amberMs: Math.min(o.amberMinutes * 60000, total * o.amberShare),
        up: function () { if (o.finishAtTimeUp) finish("time"); }
      });
    }
    if (o.button) {
      o.button.textContent = K.live() ? o.finishLabel : o.checkLabel;
      o.button.addEventListener("click", function () { finish("button"); });
    }
    return {state: state, changed: changed, finish: finish};
  };
  /* Score a finished attempt and report it (once); the grade Omnia gives comes back later. */
  function score(o, state) {
    var result = o.score ? o.score(state.given || {}) : null;
    if (result) {
      state.correct = result.correct;
      state.total = result.total;
      state.marks = result.marks;
    }
    K.save(state);
    if (result && !state.reported) {
      state.reported = K.report("omnia:answer:quiz", result.correct, result.total,
        state.elapsed, function (ease) {
          state.graded = ease;
          K.save(state);
          if (o.graded) o.graded(ease);
        });
      K.save(state);
    }
  }

  /* The back: the front's attempt, or null when it was not sat on this page (another app, a
     preview). Turned over before Finish, the attempt is scored and reported here. o: score,
     graded(ease) (a grade that arrives after the back is drawn). */
  S.review = function (o) {
    var state = K.load();
    if (!state) return null;
    if (!state.done) {
      state.done = true;
      state.why = "flip";
      state.elapsed = Date.now() - state.started;
      score(o, state);
    }
    return state;
  };

  /* {now, last}: this sitting's time and the one before it on this device (null: none), the
     sitting kept for the next (a redraw of the same back keeps the one before). */
  S.times = function (state) {
    var held = null;
    try { held = JSON.parse(K.remember("time") || "null"); } catch (e) { held = null; }
    var last = held && held.started === state.started ? held.last : held && held.now;
    K.remember("time", JSON.stringify({started: state.started, now: state.elapsed,
      last: last === undefined ? null : last}));
    return {now: state.elapsed, last: typeof last === "number" ? last : null};
  };
  return S;
})();
/* ielts-shell:end */
</script>
<script>
/* ielts-markup:begin */
/* The IELTS exam markup, read in the card: the JavaScript twin of Omnia's Python reference
   (plugins/samples/sample/ielts/exam_markup), held to the same golden corpus by a test. Same
   grammar, same results, same errors (line and message), so a note the content check passes
   reads the same here. Copy this block byte for byte into every IELTS template that reads a
   question paper (the Listening and Reading Exam cards); a change goes to the Python first.
   window.IELTSMarkup = {sheet, answers, script, cues, MarkupError}; each parser's parse()
   returns plain data shaped as the Python dataclasses are (tuples as arrays) or throws a
   MarkupError {line, message}. */
window.IELTSMarkup = (function () {
  function MarkupError(line, message) {
    this.name = "MarkupError";
    this.line = line;
    this.message = message;
  }
  MarkupError.prototype.toString = function () {
    return "line " + this.line + ": " + this.message;
  };
  function fail(line, message) {
    throw new MarkupError(line, message);
  }
  function strip(text) {
    return String(text).trim();
  }
  function full(pattern) {
    return new RegExp("^(?:" + pattern + ")$");
  }
  function boxes(text) {
    var found = [], box = /\{(\d+)\}/g, m;
    while ((m = box.exec(text))) found.push(parseInt(m[1], 10));
    return found;
  }

  /* ---- sheet: the Sheet or Questions field ---------------------------------------------- */
  var GAP = ["form", "note", "table", "flow", "sentence", "summary", "short"];
  var CHOICE = {mcq: 1, mcq2: 2};
  var LIST = ["match", "matching-info", "features", "endings"];
  var ITEM = LIST.concat(["headings", "tfng", "ynng", "label"]);
  var KINDS = GAP.concat(["mcq", "mcq2"], ITEM);
  var HEADER_SHAPE = "a group header reads ## <a>-<b> | <kind> | <instruction>";
  var BREAK = /<br\s*\/?>|<\/?(?:div|p)(?:\s[^>]*)?>/gi;
  var SPAN = full("(\\d+)(?:\\s*-\\s*(\\d+))?");
  var NUMBERED = full("(\\d+)\\s+([^\\n]*)");
  var LETTERED = full("([A-Z])\\s+(\\S[^\\n]*)");
  var NUMERAL = full("([ivx]+)\\s+(\\S[^\\n]*)");
  var WORD_BOX = /^\|\s*box:([^\n]*)/;
  var HEADING_ITEM = full("Paragraph [A-Z] \\{\\d+\\}");
  var LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
  var NUMERALS = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii",
    "xiii", "xiv", "xv"];

  function has(list, kind) {
    return list.indexOf(kind) >= 0;
  }
  function groupName(first, last) {
    return first === last ? "group " + first : "group " + first + "-" + last;
  }
  /* [n, line] for every line holding text, n counting those lines from 1. */
  function lines(text) {
    var flat = String(text).replace(BREAK, "\n").replace(/&nbsp;|\u00a0/g, " ");
    var kept = [];
    flat.split(/\r\n|\r|\n/).forEach(function (line) {
      var s = strip(line);
      if (s) kept.push([kept.length + 1, s]);
    });
    return kept;
  }
  /* "<key> <text>" entries whose keys run in order: A, B, C... or i, ii, iii... */
  function keyed(line, entries, keys, shape, what) {
    return entries.map(function (entry, index) {
      if (index >= keys.length) fail(line, "a list holds " + keys.length + " entries at most");
      var m = shape.exec(strip(entry));
      if (!m || m[1] !== keys[index]) {
        fail(line, what + " " + (index + 1) + " should read '" + keys[index] + " <text>'");
      }
      return {key: m[1], text: strip(m[2])};
    });
  }
  /* The header's three fields, split at the first two "|" (Python's split("|", 2)). */
  function headerFields(header) {
    var rest = header.slice(2), fields = [];
    for (var i = 0; i < 2; i++) {
      var at = rest.indexOf("|");
      if (at < 0) break;
      fields.push(rest.slice(0, at));
      rest = rest.slice(at + 1);
    }
    fields.push(rest);
    return fields.map(strip);
  }

  function GroupReader(line, first, last, kind, instruction) {
    this.line = line;
    this.first = first;
    this.last = last;
    this.kind = kind;
    this.instruction = instruction;
    this.name = groupName(first, last);
    this.lines = [];
    this.options = [];
    this.box = [];
    this.asked = {};
  }
  GroupReader.open = function (line, header, start) {
    var fields = headerFields(header), span = SPAN.exec(fields[0]);
    if (fields.length < 3 || !span) fail(line, HEADER_SHAPE);
    var first = parseInt(span[1], 10), last = parseInt(span[2] || span[1], 10);
    var kind = fields[1], instruction = fields[2], name = groupName(first, last);
    if (first < 1) fail(line, "questions are numbered from 1");
    if (last < first) fail(line, name + " runs backwards");
    if (start !== null && first !== start) fail(line, name + " should start at question " + start);
    if (!has(KINDS, kind)) fail(line, name + " has an unknown kind '" + kind + "'");
    if (!instruction) fail(line, name + " has no instruction");
    return new GroupReader(line, first, last, kind, instruction);
  };
  GroupReader.prototype.add = function (line, text) {
    var wordBox = WORD_BOX.exec(text);
    if (wordBox) this.takeBox(line, wordBox[1]);
    else if (text.indexOf("list:") === 0 || (this.kind === "headings" && /^i\s/.test(text))) {
      this.takeList(line, text);
    } else if (has(GAP, this.kind)) this.takeGaps(line, text);
    else if (CHOICE.hasOwnProperty(this.kind)) this.takeStem(line, text);
    else this.takeItem(line, text);
  };
  GroupReader.prototype.finish = function () {
    if (has(LIST, this.kind) && this.kind !== "matching-info" && !this.options.length) {
      fail(this.line, this.name + " needs its list: A <entry> | B <entry> ...");
    }
    if (this.kind === "headings" && !this.options.length) {
      fail(this.line, this.name + " needs its list: i <heading> | ii <heading> ...");
    }
    for (var n = this.first; n <= this.last; n++) {
      if (!this.asked[n]) fail(this.line, this.name + " never asks question " + n);
    }
    return {first: this.first, last: this.last, kind: this.kind, instruction: this.instruction,
      lines: this.lines, options: this.options, box: this.box};
  };
  GroupReader.prototype.takeBox = function (line, words) {
    if (this.kind !== "summary") fail(line, "a word box belongs to a summary group");
    if (this.lines.length || this.box.length) {
      fail(line, "a word box comes once, right after its header");
    }
    var box = words.split(",").map(strip);
    if (!box.every(Boolean)) fail(line, "a word box reads | box: word, word, ...");
    this.box = box;
  };
  GroupReader.prototype.takeList = function (line, text) {
    var options;
    if (this.kind === "headings") {
      options = keyed(line, text.split("|"), NUMERALS, NUMERAL, "heading");
    } else if (has(LIST, this.kind)) {
      options = keyed(line, text.slice("list:".length).split("|"), LETTERS, LETTERED,
        "list entry");
    } else {
      fail(line, "a list: line belongs to a match, matching-info, features or endings group");
    }
    if (this.options.length) fail(line, this.name + " holds one list");
    if (options.length < 2) fail(line, "a list holds two entries or more");
    this.options = options;
  };
  GroupReader.prototype.takeGaps = function (line, text) {
    var parts = this.kind === "table" ? text.split("|") :
      this.kind === "flow" ? text.split(" > ") : [text];
    var numbers = this.ask(line, boxes(text));
    this.lines.push({parts: parts.map(strip), numbers: numbers, options: []});
  };
  GroupReader.prototype.takeStem = function (line, text) {
    var m = NUMBERED.exec(text);
    if (!m) {
      fail(line, "an " + this.kind + " line reads <n> <stem> | A <option> | B <option> ...");
    }
    var number = parseInt(m[1], 10), pieces = m[2].split("|").map(strip);
    var stem = pieces[0], entries = pieces.slice(1);
    if (!stem) fail(line, "question " + number + " has no stem");
    if (boxes(stem).length) {
      fail(line, "question " + number + " is answered by letter: no box on its line");
    }
    var options = keyed(line, entries, LETTERS, LETTERED, "question " + number + ": option");
    var least = this.kind === "mcq2" ? 3 : 2;
    if (options.length < least) {
      fail(line, "question " + number + " needs " + least + " options or more");
    }
    var asked = [];
    for (var n = number; n < number + CHOICE[this.kind]; n++) asked.push(n);
    this.lines.push({parts: [stem], numbers: this.ask(line, asked), options: options});
  };
  GroupReader.prototype.takeItem = function (line, text) {
    var m = NUMBERED.exec(text);
    if (!m) fail(line, "an item of '" + this.kind + "' reads <n> <text> {n}");
    var number = parseInt(m[1], 10), rest = strip(m[2]), found = boxes(rest);
    if (found.length !== 1 || found[0] !== number) {
      fail(line, "question " + number + "'s item holds one box, {" + number + "}");
    }
    if (this.kind === "headings" && !HEADING_ITEM.test(rest)) {
      fail(line, "a headings item reads " + number + " Paragraph <L> {" + number + "}");
    }
    this.lines.push({parts: [rest], numbers: this.ask(line, [number]), options: []});
  };
  /* Record the questions one line asks: each once, inside the group. */
  GroupReader.prototype.ask = function (line, numbers) {
    var self = this;
    numbers.forEach(function (n) {
      if (n < self.first || n > self.last) {
        fail(line, "question " + n + " lies outside " + self.name);
      }
      if (self.asked[n]) fail(line, "question " + n + " is asked twice");
      self.asked[n] = true;
    });
    return numbers;
  };

  var sheet = {
    KINDS: KINDS, GAP_KINDS: GAP, CHOICE_KINDS: CHOICE, LIST_KINDS: LIST, ITEM_KINDS: ITEM,
    parse: function (text) {
      var groups = [], reader = null;
      lines(text).forEach(function (pair) {
        var line = pair[0], content = pair[1];
        if (content.indexOf("##") === 0) {
          if (reader) groups.push(reader.finish());
          var start = groups.length ? groups[groups.length - 1].last + 1 : null;
          reader = GroupReader.open(line, content, start);
        } else if (!reader) {
          fail(line, "a sheet starts with its first group: " + HEADER_SHAPE);
        } else {
          reader.add(line, content);
        }
      });
      if (!reader) fail(1, "the sheet has no group: " + HEADER_SHAPE);
      groups.push(reader.finish());
      return {groups: groups};
    },
    /* Every question the sheet asks, in order. */
    numbers: function (parsed) {
      var all = [];
      parsed.groups.forEach(function (g) {
        for (var n = g.first; n <= g.last; n++) all.push(n);
      });
      return all;
    }
  };

  /* ---- answers: the Answers field --------------------------------------------------------- */
  var MAX_OPTIONAL = 4;
  var ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"",
    "&#39;": "'", "&apos;": "'"};
  var PAIR = full("([A-Za-z])\\s*,\\s*([A-Za-z])");
  var GLYPHS = {"\u2019": "'", "\u2018": "'", "\u02bc": "'", "\u2010": "-", "\u2011": "-"};

  /* A stored field part as plain text: tags dropped, entities read, spacing single. */
  function plain(text) {
    var decoded = String(text).replace(/<[^>]*>/g, "")
      .replace(/&nbsp;|&amp;|&lt;|&gt;|&quot;|&#39;|&apos;/g, function (e) { return ENTITIES[e]; });
    return strip(decoded.replace(/\s+/g, " "));
  }
  /* Text as answers are compared: case, spacing and apostrophe or hyphen glyphs aside. */
  function fold(text) {
    var same = String(text).replace(/[\u2019\u2018\u02bc\u2010\u2011]/g, function (c) {
      return GLYPHS[c];
    });
    return strip(same.replace(/\s+/g, " ")).toLowerCase();
  }
  /* Every form of one alternative, folded: all optional parts kept first, then bit i dropping
     part i. */
  function alternativeForms(place, number, text) {
    var pieces = strip(text).split(/\(([^()]*)\)/);
    var fixed = pieces.filter(function (_, i) { return i % 2 === 0; });
    var optional = pieces.filter(function (_, i) { return i % 2 === 1; });
    if (fixed.some(function (p) { return p.indexOf("(") >= 0 || p.indexOf(")") >= 0; })) {
      fail(place, "question " + number + ": a ( ) is unclosed or nested");
    }
    if (!optional.every(function (p) { return strip(p); })) {
      fail(place, "question " + number + ": a ( ) holds nothing");
    }
    if (optional.length > MAX_OPTIONAL) {
      fail(place, "question " + number + ": " + MAX_OPTIONAL + " optional parts at most");
    }
    var forms = [];
    for (var dropped = 0; dropped < Math.pow(2, optional.length); dropped++) {
      var joined = fixed[0];
      for (var i = 0; i < optional.length; i++) {
        joined += ((dropped >> i) & 1 ? "" : optional[i]) + fixed[i + 1];
      }
      var form = fold(joined);
      if (!form) fail(place, "question " + number + ": an answer needs a word outside ( )");
      forms.push(form);
    }
    return forms;
  }
  function written(place, number, text) {
    if (!text) fail(place, "question " + number + " has no answer");
    var forms = [];
    text.split("/").forEach(function (alternative) {
      if (!strip(alternative)) fail(place, "question " + number + " has an empty alternative");
      alternativeForms(place, number, alternative).forEach(function (form) {
        if (forms.indexOf(form) < 0) forms.push(form);
      });
    });
    return {number: number, text: text, forms: forms, pair: []};
  }
  function paired(place, text, letters, numbers) {
    if (numbers.length < 2) {
      fail(place, "question " + numbers[0] + ": a pair of letters answers two questions");
    }
    var forms = [letters[1].toLowerCase(), letters[2].toLowerCase()];
    if (forms[0] === forms[1]) {
      fail(place, "question " + numbers[0] + ": a pair names two different letters");
    }
    var pair = [numbers[0], numbers[1]];
    return [{number: pair[0], text: text, forms: forms, pair: pair},
      {number: pair[1], text: text, forms: forms.slice(), pair: pair.slice()}];
  }

  var answers = {
    MAX_OPTIONAL: MAX_OPTIONAL,
    fold: fold,
    /* Read an Answers field against the questions it answers, in order (a sheet's numbers). */
    parse: function (text, numbers) {
      var parts = strip(text) ? String(text).split("||") : [], found = [];
      parts.forEach(function (part, index) {
        var place = index + 1;
        if (found.length >= numbers.length) {
          fail(place, "the key has more answers than its " + numbers.length + " questions");
        }
        var said = plain(part), letters = PAIR.exec(said);
        if (!letters) found.push(written(place, numbers[found.length], said));
        else found = found.concat(paired(place, said, letters, numbers.slice(found.length)));
      });
      if (found.length < numbers.length) {
        fail(Math.max(parts.length, 1), "the key answers " + found.length + " of " +
          numbers.length + " questions");
      }
      return {answers: found};
    },
    /* The key to one question, or null. */
    answer: function (key, number) {
      for (var i = 0; i < key.answers.length; i++) {
        if (key.answers[i].number === number) return key.answers[i];
      }
      return null;
    },
    /* Whether given answers question number right, on its own. */
    accepts: function (key, number, given) {
      var answer = answers.answer(key, number);
      if (!answer) throw new Error("the key does not answer question " + number);
      return answer.forms.indexOf(fold(given)) >= 0;
    },
    /* {question: right} for every question of the key; in an mcq2 pair a letter scores once. */
    mark: function (key, given) {
      var marks = {}, taken = {};
      key.answers.forEach(function (answer) {
        var said = fold(given[answer.number] == null ? "" : given[answer.number]);
        var right = answer.forms.indexOf(said) >= 0;
        if (right && answer.pair.length) {
          var token = answer.pair.join(",") + ":" + said;
          right = !taken[token];
          taken[token] = true;
        }
        marks[answer.number] = right;
      });
      return marks;
    }
  };

  /* ---- script: a Listening transcript --------------------------------------------------- */
  var SPOKEN = /^([A-Z])\(([fm])\):([\s\S]*)$/;
  function scriptLine(place, part) {
    var spoken = SPOKEN.exec(strip(String(part).replace(/&nbsp;|\u00a0/g, " ")));
    if (!spoken) fail(place, "a script line opens with its speaker and sex: A(f): or B(m):");
    var words = spoken[3], mark = /\[Q(\d+)\]/g, m, questions = [];
    while ((m = mark.exec(words))) {
      if (!strip(words.slice(m.index + m[0].length))) {
        fail(place, "[Q" + m[1] + "] stands right before its answer's words");
      }
      questions.push(parseInt(m[1], 10));
    }
    var text = strip(words.replace(/\[Q(\d+)\]/g, "").replace(/\s+/g, " "));
    if (/\[q/i.test(text)) fail(place, "a question marker reads [Qn], as [Q3]");
    if (!text) fail(place, "the line has no words");
    return {speaker: spoken[1], sex: spoken[2], text: text, questions: questions};
  }
  var script = {
    parse: function (text) {
      if (!strip(text)) return {lines: []};
      var found = [], marked = {}, sexes = {};
      String(text).split("||").forEach(function (part, index) {
        var place = index + 1, line = scriptLine(place, part);
        if (!sexes.hasOwnProperty(line.speaker)) sexes[line.speaker] = [line.sex, place];
        var known = sexes[line.speaker];
        if (known[0] !== line.sex) {
          fail(place, "speaker " + line.speaker + " was " + line.speaker + "(" + known[0] +
            ") on line " + known[1]);
        }
        line.questions.forEach(function (n) {
          if (marked.hasOwnProperty(n)) {
            fail(place, "question " + n + " is marked twice, first on line " + marked[n]);
          }
          marked[n] = place;
        });
        found.push(line);
      });
      return {lines: found};
    },
    /* The index, from 0, of the line marked [Q<number>], or -1. */
    lineOf: function (parsed, number) {
      for (var i = 0; i < parsed.lines.length; i++) {
        if (parsed.lines[i].questions.indexOf(number) >= 0) return i;
      }
      return -1;
    },
    /* The marked questions, in the order they are heard. */
    numbers: function (parsed) {
      var all = [];
      parsed.lines.forEach(function (line) { all = all.concat(line.questions); });
      return all;
    }
  };

  /* ---- cues: where each answer is heard in a real recording ------------------------------ */
  var CUE = /^(\d+)@(\d{1,2}):([0-5]\d(?:\.\d+)?)$/;
  var cues = {
    parse: function (text) {
      var times = {};
      if (!strip(text)) return {times: times};
      String(text).split("||").forEach(function (part, index) {
        var place = index + 1, cue = CUE.exec(strip(part));
        if (!cue) fail(place, "a cue reads <n>@mm:ss or <n>@mm:ss.s, as 3@01:42");
        var number = parseInt(cue[1], 10);
        if (times.hasOwnProperty(number)) fail(place, "question " + number + " has two cues");
        times[number] = parseInt(cue[2], 10) * 60 + parseFloat(cue[3]);
      });
      return {times: times};
    }
  };

  return {sheet: sheet, answers: answers, script: script, cues: cues, MarkupError: MarkupError};
})();
/* ielts-markup:end */
</script>
<script>
/* ielts-paper:begin */
/* IELTS answer paper: a question sheet read by IELTSMarkup, drawn as the computer test draws it,
   answered, marked, and listed on the back. Copy this block byte for byte into every side of
   the Listening and Reading Exam templates, after the kit and the markup it uses. A gap is a
   box, an mcq or a TRUE/FALSE/NOT GIVEN item a row of buttons (keys 1-4), a heading or a list
   entry a drop-down; a question's number flags it for review.
   draw(box, sheet, o) -> the paper: given() {n: answer}; focus(n); pick(i) and move(step) on
   the current question; lock(); show(marks, key) (Check, without Omnia). o: letters (the
   choices of a matching-info group printed without its list: the passage's paragraph
   letters), changed(n), focused(n), flagged(n, on).
   results(box, sheet, key, given, marks, extra) lists each question on the back: right or
   wrong, the answer given, the key; extra(row, n, index) adds a template's own (a jump to the
   evidence, a play button). */
window.IELTSPaper = (function () {
  var K = window.IELTSKit, P = {};
  var WORDS = {tfng: ["TRUE", "FALSE", "NOT GIVEN"], ynng: ["YES", "NO", "NOT GIVEN"]};
  var LISTED = ["match", "matching-info", "features", "endings", "headings"];

  function html(el, text) {
    el.innerHTML = text;
    return el;
  }
  /* text into el, each {n} replaced by box(n), the rest kept as HTML. */
  function fill(el, text, box) {
    String(text).split(/\{(\d+)\}/).forEach(function (piece, i) {
      if (i % 2) el.appendChild(box(parseInt(piece, 10)));
      else if (piece) html(K.el(el, "span"), piece);
    });
    return el;
  }
  function range(g) {
    return g.first === g.last ? "Question " + g.first : "Questions " + g.first + "–" + g.last;
  }

  P.draw = function (box, sheet, o) {
    var opts = o || {}, controls = {}, numbers = [], flags = {}, current = null, locked = false;
    function changed(n) {
      if (opts.changed) opts.changed(n);
    }
    function focused(n) {
      current = n;
      if (opts.focused) opts.focused(n);
    }
    /* The question's number: a button that flags it for review. */
    function badge(parent, n) {
      var b = K.button(parent, "ie-qn", String(n), function () {
        flags[n] = !flags[n];
        b.classList.toggle("ie-flagged", flags[n]);
        if (opts.flagged) opts.flagged(n, flags[n]);
      });
      b.title = "Flag for review";
      return b;
    }
    function add(n, control) {
      controls[n] = control;
      numbers.push(n);
    }
    function input(n) {
      var wrap = K.el(null, "span", "ie-gap"), field = K.el(null, "input", "ie-in");
      badge(wrap, n);
      wrap.appendChild(field);
      field.type = "text";
      field.setAttribute("autocomplete", "off");
      field.setAttribute("autocapitalize", "off");
      field.setAttribute("spellcheck", "false");
      field.setAttribute("aria-label", "Answer " + n);
      field.addEventListener("input", function () { changed(n); });
      field.addEventListener("focus", function () { focused(n); });
      field.addEventListener("keydown", function (ev) {
        if (ev.key !== "Enter") return;
        ev.preventDefault();
        ev.stopPropagation();
        move(1);
      });
      add(n, {row: wrap, badge: wrap.firstChild, focus: field,
        get: function () { return String(field.value || "").trim(); },
        lock: function () { field.disabled = true; }});
      return wrap;
    }
    function dropdown(n, choices) {
      var wrap = K.el(null, "span", "ie-gap"), sel = K.el(null, "select", "ie-sel");
      badge(wrap, n);
      wrap.appendChild(sel);
      sel.setAttribute("aria-label", "Answer " + n);
      K.el(sel, "option", "", "–").setAttribute("value", "");
      choices.forEach(function (value) {
        K.el(sel, "option", "", value).setAttribute("value", value);
      });
      sel.addEventListener("change", function () { changed(n); });
      sel.addEventListener("focus", function () { focused(n); });
      add(n, {row: wrap, badge: wrap.firstChild, focus: sel,
        get: function () { return String(sel.value || ""); },
        lock: function () { sel.disabled = true; }});
      return wrap;
    }
    /* A row of buttons answering the numbers whose badges are given (one, or an mcq2 pair
       taking two picks): values shown, labels (A, B...) answered with when there are some. */
    function buttons(parent, badges, values, labels) {
      var ns = Object.keys(badges).map(Number), picks = [], all = [];
      var row = K.el(parent, "span", "ie-choices");
      values.forEach(function (value, i) {
        var b = K.button(row, "ie-choice", "", function () { choose(i); });
        K.el(b, "span", "ie-key", labels ? labels[i] : value);
        if (labels) K.el(b, "span", "ie-choice-text", value);
        b.addEventListener("focus", function () { focused(ns[0]); });
        all.push(b);
      });
      function choose(i) {
        if (locked) return;
        var value = labels ? labels[i] : values[i], at = picks.indexOf(value);
        if (at >= 0) picks.splice(at, 1);
        else if (ns.length === 1) picks = [value];
        else if (picks.length < ns.length) picks.push(value);
        all.forEach(function (b, j) {
          b.classList.toggle("ie-picked", picks.indexOf(labels ? labels[j] : values[j]) >= 0);
        });
        focused(ns[0]);
        ns.forEach(changed);
      }
      ns.forEach(function (n, place) {
        add(n, {row: row, badge: badges[n], focus: all[0], pick: choose, count: values.length,
          get: function () { return picks[place] || ""; },
          lock: function () { all.forEach(function (b) { b.disabled = true; }); }});
      });
      return row;
    }
    function letters(g) {
      if (g.options.length) return g.options.map(function (c) { return c.key; });
      return (opts.letters && opts.letters.length ? opts.letters : "ABCDEFGH".split(""));
    }
    function line(section, g, ln) {
      if (g.kind === "mcq" || g.kind === "mcq2") {
        var q = K.el(section, "div", "ie-q"), stem = K.el(q, "div", "ie-stem ie-text"), own = {};
        ln.numbers.forEach(function (n) { own[n] = badge(stem, n); });
        html(K.el(stem, "span"), ln.parts[0]);
        buttons(q, own, ln.options.map(function (c) { return c.text; }),
          ln.options.map(function (c) { return c.key; }));
        return;
      }
      if (WORDS[g.kind]) {
        var item = K.el(section, "div", "ie-q"), n = ln.numbers[0], one = {};
        var text = K.el(item, "div", "ie-stem ie-text");
        one[n] = badge(text, n);
        html(K.el(text, "span"), ln.parts[0].replace("{" + n + "}", "").trim());
        buttons(item, one, WORDS[g.kind]);
        return;
      }
      var choices = LISTED.indexOf(g.kind) >= 0 ? letters(g) : g.box.length ? g.box : null;
      var box = choices ? function (n) { return dropdown(n, choices); } : input;
      if (g.kind === "table") {
        var table = section.querySelector("table") || K.el(section, "table", "ie-table");
        var tr = K.el(table, "tr");
        var head = !ln.numbers.length && table.children.length === 1;
        ln.parts.forEach(function (cell) {
          fill(K.el(tr, head ? "th" : "td", "ie-text"), cell, box);
        });
      } else if (g.kind === "flow") {
        ln.parts.forEach(function (step) {
          if (section.querySelector(".ie-step")) K.el(section, "div", "ie-arrow", "↓");
          fill(K.el(section, "div", "ie-step ie-text"), step, box);
        });
      } else {
        var cls = ln.numbers.length ? "ie-line ie-text" : "ie-line ie-title ie-text";
        fill(K.el(section, "div", cls), ln.parts[0], box);
      }
    }
    sheet.groups.forEach(function (g) {
      var section = K.el(box, "section", "ie-group ie-kind-" + g.kind);
      K.el(section, "div", "ie-group-head", range(g));
      html(K.el(section, "div", "ie-instr ie-text"), g.instruction);
      if (g.box.length) K.el(section, "div", "ie-wordbox", g.box.join("  ·  "));
      if (g.options.length) {
        var list = K.el(section, "div", "ie-list");
        g.options.forEach(function (c) {
          var entry = K.el(list, "div", "ie-entry ie-text");
          K.el(entry, "b", "", c.key);
          html(K.el(entry, "span"), c.text);
        });
      }
      g.lines.forEach(function (ln) { line(section, g, ln); });
    });

    function focus(n) {
      var c = controls[n];
      if (!c) return false;
      focused(n);
      K.show(c.row);
      if (c.focus && c.focus.focus) {
        try { c.focus.focus(); } catch (e) { /* a preview may not focus */ }
      }
      return true;
    }
    function move(step) {
      var at = numbers.indexOf(current), next = numbers[at < 0 ? 0 : at + step];
      return next !== undefined ? focus(next) : false;
    }
    return {
      numbers: numbers,
      flags: flags,
      current: function () { return current; },
      given: function () {
        var given = {};
        numbers.forEach(function (n) { given[n] = controls[n].get(); });
        return given;
      },
      focus: focus,
      move: move,
      /* Keys 1-4: the i-th choice of the current question, when it is answered by buttons. */
      pick: function (i) {
        var c = controls[current];
        if (!c || !c.pick || i >= c.count || locked) return false;
        c.pick(i);
        return true;
      },
      lock: function () {
        locked = true;
        numbers.forEach(function (n) { controls[n].lock(); });
      },
      /* Check, without Omnia: each answer right or wrong, the key beside a wrong one. */
      show: function (marks, key) {
        numbers.forEach(function (n) {
          var c = controls[n], answer = window.IELTSMarkup.answers.answer(key, n);
          c.badge.classList.add(marks[n] ? "ie-ok" : "ie-bad");
          if (!marks[n] && answer && !c.row.ieKeyShown) {
            c.row.ieKeyShown = true;
            K.el(c.row, "span", "ie-key-shown", "→ " + answer.text);
          }
        });
      }
    };
  };

  /* The back's list: one row per question, the key always, right or wrong once answered. */
  P.results = function (box, sheet, key, given, marks, extra) {
    var M = window.IELTSMarkup;
    M.sheet.numbers(sheet).forEach(function (n, index) {
      var answer = M.answers.answer(key, n), said = given ? given[n] || "" : "";
      var state = marks ? (marks[n] ? "ie-ok" : "ie-bad") : "ie-off";
      var row = K.el(box, "div", "ie-res " + state);
      K.el(row, "span", "ie-qn", String(n));
      if (marks) K.el(row, "span", "ie-res-mark", marks[n] ? "✓" : "✗");
      if (marks && !marks[n]) K.el(row, "span", "ie-res-you", said || "–");
      K.el(row, "span", "ie-res-key",
        (marks && !marks[n] ? "→ " : "") + (answer ? answer.text : ""));
      if (extra) extra(row, n, index);
    });
  };
  return P;
})();
/* ielts-paper:end */
</script>
<script>
/* Reading Exam: the passage and the paper, read the same way on both sides. The same block
   follows the shared blocks on both sides of the Exam card. */
window.IELTSReading = (function () {
  var K = window.IELTSKit, M = window.IELTSMarkup, R = {};
  /* {sheet, key} from the Questions and Answers fields, or {sheet, error} naming the field and
     the line (a part, in Answers) that breaks the exam markup. */
  R.read = function () {
    var sheet = null;
    try {
      sheet = M.sheet.parse(K.html("questions"));
      return {sheet: sheet, key: M.answers.parse(K.html("answers"), M.sheet.numbers(sheet))};
    } catch (e) {
      if (!(e instanceof M.MarkupError)) throw e;
      return {sheet: sheet, error: (sheet ? "Answers, part " : "Questions, line ") + e.line +
        ": " + e.message};
    }
  };
  /* The passage in box (it holds the Paragraphs field): one block per || part, lettered A, B...
     when a question names paragraphs by letter (headings, matching information). The blocks
     and their letters. */
  R.passage = function (box, sheet) {
    var lettered = !!sheet && sheet.groups.some(function (g) {
      return g.kind === "headings" || g.kind === "matching-info";
    });
    var parts = K.parts(String(box.innerHTML || "")), blocks = [], letters = [];
    box.textContent = "";
    parts.forEach(function (part, i) {
      var block = K.el(box, "div", "ie-block");
      if (lettered) {
        letters.push(String.fromCharCode(65 + i));
        K.el(block, "span", "ie-letter", letters[i]);
      }
      K.el(block, "div", "ie-passage ie-text").innerHTML = part;
      blocks.push(block);
    });
    return {blocks: blocks, letters: letters};
  };
  /* A markup error, shown where the questions would be. */
  R.problem = function (el, message) {
    el.textContent = "This card's " + message + ". Answer on paper, then flip and grade yourself.";
    el.classList.remove("ie-hide");
  };
  /* "Questions 14–26" for a sheet. */
  R.range = function (sheet) {
    var numbers = M.sheet.numbers(sheet), first = numbers[0], last = numbers[numbers.length - 1];
    return first === last ? "Question " + first : "Questions " + first + "–" + last;
  };
  return R;
})();
</script>
<script>
/* Reading Exam back: the score and the time beside the last one, about what band it is, each
   question right or wrong with the key, its why, and a jump to where the passage gives it. A
   card turned over before Finish is scored and reported here. */
(function () {
  var K = window.IELTSKit, S = window.IELTSShell, M = window.IELTSMarkup;
  var P = window.IELTSPaper, R = window.IELTSReading;
  var verdict = document.getElementById("ie-verdict"), grade = document.getElementById("ie-grade");
  var bandline = document.getElementById("ie-bandline"), results = document.getElementById("ie-results");
  var box = document.getElementById("ie-passage"), fold = document.getElementById("ie-passage-fold");
  var range = document.getElementById("ie-range");
  if (!K || !S || !M || !P || !R || !verdict || !grade || !bandline || !results || !box || !fold) return;
  var read = R.read();
  R.passage(box, read.sheet);
  if (read.error) {
    R.problem(document.getElementById("ie-problem"), read.error);
    verdict.textContent = "Check your answers against the key, then grade yourself";
    K.el(results, "div", "ie-raw", K.raw("answers"));
    return;
  }
  range.textContent = R.range(read.sheet);
  range.classList.remove("ie-hide");
  function graded(ease) {
    if (ease) grade.textContent = "Omnia graded this card " + K.EASE[ease];
  }
  var total = M.sheet.numbers(read.sheet).length;
  var state = S.review({
    score: function (given) {
      var marks = M.answers.mark(read.key, given), correct = 0;
      Object.keys(marks).forEach(function (n) { if (marks[n]) correct += 1; });
      return {correct: correct, total: total, marks: marks};
    },
    graded: graded
  });
  if (state && state.marks) {
    var times = S.times(state);
    verdict.textContent = state.correct + " / " + state.total + " · " + K.fmt(times.now) +
      (times.last !== null ? " (last time " + K.fmt(times.last) + ")" : "");
    verdict.className = "ie-verdict " + (state.correct === state.total ? "ie-good" : "ie-wrong");
    bandline.textContent = band(state.correct, state.total);
    graded(state.graded);
  } else {
    verdict.textContent = "Not answered here: check your answers against the key, then grade yourself";
    verdict.className = "ie-verdict ie-none";
  }
  var evidence = K.parts(K.raw("evidence"), true), why = K.parts(K.raw("why"), true);
  P.results(results, read.sheet, read.key, state ? state.given : null, state ? state.marks : null,
    function (row, n, i) {
      if (evidence[i]) {
        K.button(row, "ie-jump", "⤷ jump to", function () { jump(evidence[i]); });
      }
      if (why[i]) K.el(row, "div", "ie-res-why", why[i]);
    });
  /* Open the passage on the words that give the answer. */
  function jump(words) {
    fold.open = true;
    K.unmark(box, "ie-ev");
    K.show(K.mark(box, words, "ie-ev"));
  }
  /* About what a whole test at this rate scores, and what the target band needs here. */
  function band(correct, of) {
    var raw = Math.round(correct / of * 40), reached = null, needs = null;
    CFG.BANDS.forEach(function (row) {
      if (reached === null && raw >= row[0]) reached = row[1];
      if (row[1] >= CFG.TARGET_BAND) needs = row[0];
    });
    var line = "At this rate a whole test scores about " + raw + "/40" +
      (reached !== null ? ", band " + reached : "");
    if (needs !== null) {
      line += " · band " + CFG.TARGET_BAND + " needs about " + needs + "/40 (" +
        Math.ceil(needs / 40 * of) + " of " + of + " here)";
    }
    return line;
  }
})();
</script>
```

## Styling

```css
/* ielts-base-css:begin */
/* IELTS cards: the look every IELTS note type shares, light and night (Anki's .nightMode /
   .night_mode), phone widths. Copy this block byte for byte into every IELTS note type's
   Styling; the note type then sets its skill colour (--ie-skill, --ie-skill-bg) after it.
   Every class starts with ie-. */
.card {
  --ie-bg: #f3f4f7; --ie-card: #ffffff; --ie-ink: #1c1f26; --ie-ink-2: #5b6170; --ie-ink-3: #80869a;
  --ie-line: #e3e6ee; --ie-chip: #eef1f7; --ie-soft: #f7f9ff; --ie-accent: #2f6fed; --ie-accent-ink: #ffffff;
  --ie-ok: #1b7f45; --ie-ok-bg: #e8f7ee; --ie-bad: #c93636; --ie-bad-bg: #fdecec;
  --ie-warn: #9a6500; --ie-warn-bg: #fff6e0; --ie-mark: #fff0a6; --ie-hl: #ffe27a;
  --ie-skill: #2f6fed; --ie-skill-bg: #e6eefe;
  --ie-shadow: 0 10px 30px rgba(20, 30, 60, .10), 0 1px 3px rgba(20, 30, 60, .06);
  --ie-serif: Georgia, "Times New Roman", "Noto Serif", serif;
  --ie-mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
  font-family: -apple-system, "SF Pro Text", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 18px; line-height: 1.45; color: var(--ie-ink); background: var(--ie-bg);
  margin: 0; padding: 14px 10px; text-align: left;
}
.card.nightMode, .card.night_mode, .nightMode .card, .night_mode .card {
  --ie-bg: #121419; --ie-card: #1b1e26; --ie-ink: #eceff5; --ie-ink-2: #aab0bf; --ie-ink-3: #8c92a2;
  --ie-line: #2a2f3b; --ie-chip: #262b37; --ie-soft: #202534; --ie-accent: #6f9bff; --ie-accent-ink: #0f1420;
  --ie-ok: #4ccb84; --ie-ok-bg: #163322; --ie-bad: #ff7b7b; --ie-bad-bg: #3a1d1d;
  --ie-warn: #f2b84b; --ie-warn-bg: #3a2e12; --ie-mark: #4a3f10; --ie-hl: #6b5a12;
  --ie-skill: #8fb3ff; --ie-skill-bg: #1d2a47;
  --ie-shadow: 0 10px 30px rgba(0, 0, 0, .45), 0 1px 3px rgba(0, 0, 0, .4);
}
.ie { max-width: 760px; margin: 0 auto; background: var(--ie-card); border-radius: 18px; box-shadow: var(--ie-shadow); padding: 16px 20px 12px; box-sizing: border-box; }
.mobile .ie { padding: 12px 12px 10px; border-radius: 14px; }
.ie-hide, .ie-data { display: none !important; }

/* the top row: small chips */
.ie-top { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 12px; }
.ie-chip { font-size: 12px; font-weight: 600; letter-spacing: .02em; color: var(--ie-ink-2); background: var(--ie-chip); border-radius: 999px; padding: 3px 10px; white-space: nowrap; }
.ie-skill { color: var(--ie-skill); background: var(--ie-skill-bg); text-transform: uppercase; letter-spacing: .06em; }
.ie-verify { color: var(--ie-bad); background: var(--ie-bad-bg); }
.ie-spacer { flex: 1; }
.ie-clock { font-variant-numeric: tabular-nums; }
.ie-clock:empty { display: none; }
.ie-clock.ie-amber { color: var(--ie-warn); background: var(--ie-warn-bg); }
.ie-clock.ie-time-up { color: var(--ie-bad); background: var(--ie-bad-bg); }
.ie-ai { color: var(--ie-ink-3); }

/* audio: a play button; when the app blocks sound until a tap, the first one asks for it */
.ie-play { font: inherit; font-size: 14px; font-weight: 700; color: var(--ie-skill); background: var(--ie-skill-bg); border: 1px solid var(--ie-line); border-radius: 999px; padding: 4px 12px; cursor: pointer; }
.avTap { outline: 3px solid #f59e0b; outline-offset: 2px; animation: ie-tap 1s ease-in-out infinite alternate; }
@keyframes ie-tap { from { outline-color: #f59e0b; } to { outline-color: transparent; } }
@media (prefers-reduced-motion: reduce) { .avTap { animation: none; } }

/* text: what you act on is big, the rest small */
.ie-title { font-size: 15px; font-weight: 700; color: var(--ie-ink-2); margin: 2px 0 8px; }
.ie-label { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: var(--ie-ink-3); margin: 10px 0 4px; }
.ie-ask { font-size: 19px; font-weight: 600; margin: 12px 0 8px; }
.ie-focus { font-size: 21px; font-weight: 500; line-height: 1.4; margin: 4px 0 10px; }
.ie-focus.ie-small, .ie-small { font-size: 15px; font-weight: 400; color: var(--ie-ink-2); }
.ie-answer { font-size: 21px; font-weight: 700; color: var(--ie-ok); background: var(--ie-ok-bg); border-radius: 12px; padding: 8px 14px; margin: 4px 0 10px; }
.ie-why, .ie-rule { font-size: 16px; line-height: 1.45; background: var(--ie-soft); border: 1px solid var(--ie-line); border-left: 4px solid var(--ie-accent); border-radius: 12px; padding: 8px 12px; margin: 8px 0; }
.ie-rule { border-left-color: var(--ie-ink-3); font-size: 15px; color: var(--ie-ink-2); }
.ie-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 10px 0 4px; }
.ie-status { font-size: 15px; font-weight: 600; color: var(--ie-ink-2); }
.ie-done .ie-row .ie-btn { display: none; }
mark.ie-keyline, mark.ie-ev { background: var(--ie-mark); color: inherit; border-radius: 3px; box-shadow: 0 0 0 2px var(--ie-mark); }
mark.ie-hl { background: var(--ie-hl); color: inherit; cursor: pointer; }

/* buttons and choices (keys 1-4) */
.ie-btn { font: inherit; font-size: 14px; font-weight: 600; color: var(--ie-ink-2); background: var(--ie-chip); border: 1px solid var(--ie-line); border-radius: 999px; padding: 6px 14px; cursor: pointer; }
.ie-primary { color: var(--ie-accent-ink); background: var(--ie-accent); border-color: var(--ie-accent); }
.ie-btn[disabled] { opacity: .5; cursor: default; }
.ie-choices { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0; }
.ie-choices.ie-wide .ie-choice { flex: 1 1 0; min-width: 7em; justify-content: center; font-size: 16px; padding: 10px 12px; }
.ie-choice { display: inline-flex; align-items: center; gap: 8px; font: inherit; font-size: 15px; text-align: left; color: var(--ie-ink); background: var(--ie-card); border: 1.5px solid var(--ie-line); border-radius: 10px; padding: 6px 10px; cursor: pointer; }
.ie-choice:hover:not([disabled]) { border-color: var(--ie-accent); }
.ie-choice[disabled] { cursor: default; }
.ie-key { flex: none; min-width: 22px; height: 22px; border-radius: 11px; background: var(--ie-chip); color: var(--ie-ink-2); font-size: 12px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; padding: 0 6px; box-sizing: border-box; }
.ie-choice.ie-picked { border-color: var(--ie-accent); box-shadow: inset 0 0 0 1px var(--ie-accent); }
.ie-choice.ie-picked .ie-key { background: var(--ie-accent); color: var(--ie-accent-ink); }
.ie-choice.ie-ok { border-color: var(--ie-ok); background: var(--ie-ok-bg); }
.ie-choice.ie-bad { border-color: var(--ie-bad); background: var(--ie-bad-bg); }

/* results and the back */
.ie-result, .ie-verdict { font-weight: 700; margin: 8px 0 6px; }
.ie-verdict { font-size: 19px; padding: 8px 12px; border-radius: 12px; background: var(--ie-chip); }
.ie-result:empty, .ie-verdict:empty, .ie-grade:empty, .ie-rules:empty { display: none; }
.ie-good { color: var(--ie-ok); }
.ie-verdict.ie-good { background: var(--ie-ok-bg); }
.ie-wrong { color: var(--ie-bad); }
.ie-verdict.ie-wrong { background: var(--ie-bad-bg); }
.ie-none { color: var(--ie-warn); }
.ie-verdict.ie-none { background: var(--ie-warn-bg); }
.ie-grade { font-size: 14px; color: var(--ie-ink-2); margin: 4px 0 8px; }
.ie-problem { color: var(--ie-warn); background: var(--ie-warn-bg); border-radius: 10px; padding: 8px 12px; font-size: 15px; font-weight: 600; margin: 6px 0; }
.ie-fold { margin: 8px 0; border: 1px solid var(--ie-line); border-radius: 12px; background: var(--ie-soft); }
.ie-fold > summary { cursor: pointer; padding: 6px 12px; font-size: 13px; font-weight: 700; color: var(--ie-ink-2); list-style: none; }
.ie-fold > summary::-webkit-details-marker { display: none; }
.ie-fold > summary::after { content: " ▸"; color: var(--ie-ink-3); }
.ie-fold[open] > summary::after { content: " ▾"; }
.ie-fold-body { padding: 2px 12px 10px; font-size: 15px; }
.ie-checked { margin-top: 6px; font-size: 12px; color: var(--ie-ink-3); }
.ie-figure { margin: 8px 0 12px; text-align: center; }
.ie-figure img, .ie-figure svg { max-width: 100%; height: auto; }
.ie-foot { display: flex; justify-content: space-between; gap: 8px; margin-top: 14px; padding-top: 8px; border-top: 1px solid var(--ie-line); font-size: 13px; color: var(--ie-ink-3); }
.ie-id { font-family: var(--ie-mono); white-space: nowrap; }
/* ielts-base-css:end */

/* ielts-shell-css:begin */
/* IELTS Exam shell: the computer-delivered test's frame (split panes, tabs on a phone, the
   navigator, highlights). Copy this block byte for byte into every IELTS note type with an
   Exam card, after the base block. */
.ie.ie-exam { max-width: 1180px; }
.ie-tabs { display: none; gap: 6px; margin: 0 0 8px; }
.ie-tab { flex: 1; font: inherit; font-size: 14px; font-weight: 700; color: var(--ie-ink-2); background: var(--ie-chip); border: 1px solid var(--ie-line); border-radius: 10px; padding: 7px 10px; cursor: pointer; }
.ie-tab.ie-tab-on { color: var(--ie-accent-ink); background: var(--ie-accent); border-color: var(--ie-accent); }
.ie-split { display: flex; gap: 14px; align-items: stretch; }
.ie-pane { flex: 1 1 0; min-width: 0; max-height: calc(100vh - 190px); overflow-y: auto; padding: 4px 10px 10px 2px; box-sizing: border-box; }
.ie-pane-left { border-right: 1px solid var(--ie-line); }
.ie-bar { position: sticky; bottom: 0; display: flex; gap: 10px; align-items: center; background: var(--ie-card); border-top: 1px solid var(--ie-line); padding: 8px 0 4px; margin-top: 8px; }
.ie-nav { flex: 1; display: flex; flex-wrap: wrap; gap: 4px; }
.ie-nav-q { font: inherit; font-size: 12px; font-weight: 700; min-width: 30px; height: 28px; padding: 0 6px; color: var(--ie-ink-2); background: var(--ie-card); border: 1.5px solid var(--ie-line); border-radius: 6px; cursor: pointer; }
.ie-nav-q.ie-nav-on { color: var(--ie-accent-ink); background: var(--ie-accent); border-color: var(--ie-accent); }
.ie-nav-q.ie-nav-flag::before { content: "⚑ "; color: var(--ie-warn); }
.ie-nav-q.ie-nav-on.ie-nav-flag::before { color: var(--ie-accent-ink); }
.ie-nav-q.ie-nav-now { box-shadow: 0 0 0 2px var(--ie-ink-2); }
.ie-done .ie-bar .ie-btn { opacity: .5; pointer-events: none; }
@media (max-width: 720px) {
  .ie-tabs { display: flex; }
  .ie-split { display: block; }
  .ie-pane { max-height: none; overflow: visible; padding: 0; }
  .ie-pane-left { border-right: 0; }
  .ie-on-left .ie-pane-right, .ie-on-right .ie-pane-left { display: none; }
}
.mobile .ie-tabs { display: flex; }
.mobile .ie-split { display: block; }
.mobile .ie-pane { max-height: none; overflow: visible; padding: 0; }
.mobile .ie-pane-left { border-right: 0; }
.mobile .ie-on-left .ie-pane-right, .mobile .ie-on-right .ie-pane-left { display: none; }
/* ielts-shell-css:end */

/* ielts-paper-css:begin */
/* IELTS answer paper: question groups, boxes, drop-downs, choices, and the back's list. Copy
   this block byte for byte into the IELTS note types whose Exam card reads a question paper
   (Listening, Reading), after the shell's block. */
.ie-group { margin: 0 0 16px; }
.ie-group-head { font-size: 15px; font-weight: 800; margin: 4px 0 2px; }
.ie-instr { font-size: 14px; color: var(--ie-ink-2); margin: 0 0 8px; }
.ie-wordbox, .ie-list { font-size: 15px; background: var(--ie-soft); border: 1px solid var(--ie-line); border-radius: 10px; padding: 6px 10px; margin: 0 0 8px; }
.ie-entry b { display: inline-block; min-width: 2.2em; color: var(--ie-ink-2); }
.ie-line, .ie-step, .ie-q { font-size: 16px; line-height: 1.9; margin: 2px 0; }
.ie-line.ie-title { font-weight: 700; }
.ie-step { border: 1.5px solid var(--ie-line); border-radius: 10px; padding: 4px 10px; }
.ie-arrow { text-align: center; color: var(--ie-ink-3); line-height: 1.2; }
.ie-q { margin: 6px 0 10px; }
.ie-stem { margin-bottom: 2px; }
.ie-table { border-collapse: collapse; width: 100%; font-size: 15px; }
.ie-table th, .ie-table td { border: 1px solid var(--ie-line); padding: 4px 6px; text-align: left; vertical-align: top; }
.ie-table th { background: var(--ie-chip); }
.ie-gap { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
.ie-qn { font: inherit; font-size: 12px; font-weight: 800; min-width: 24px; height: 22px; padding: 0 5px; margin-right: 4px; color: var(--ie-ink-2); background: var(--ie-chip); border: 1px solid var(--ie-line); border-radius: 5px; cursor: pointer; vertical-align: middle; }
.ie-qn.ie-flagged::before { content: "⚑ "; color: var(--ie-warn); }
.ie-qn.ie-ok { color: var(--ie-card); background: var(--ie-ok); border-color: var(--ie-ok); }
.ie-qn.ie-bad { color: var(--ie-card); background: var(--ie-bad); border-color: var(--ie-bad); }
.ie-in, .ie-sel { font: inherit; font-size: 16px; color: var(--ie-ink); background: var(--ie-soft); border: 1.5px solid var(--ie-line); border-radius: 7px; padding: 2px 8px; }
.ie-in { width: 9em; max-width: 60vw; }
.ie-in:focus, .ie-sel:focus { outline: none; border-color: var(--ie-accent); }
.ie-key-shown { margin-left: 6px; font-size: 14px; font-weight: 700; color: var(--ie-ok); }
.ie-results { display: flex; flex-direction: column; gap: 4px; margin: 8px 0; }
.ie-res { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px; font-size: 16px; padding: 4px 8px; border-radius: 8px; }
.ie-res.ie-ok { background: var(--ie-ok-bg); }
.ie-res.ie-bad { background: var(--ie-bad-bg); }
.ie-res .ie-qn { cursor: default; }
.ie-res-mark { font-weight: 800; }
.ie-ok .ie-res-mark { color: var(--ie-ok); }
.ie-bad .ie-res-mark { color: var(--ie-bad); }
.ie-res-you { text-decoration: line-through; color: var(--ie-ink-2); }
.ie-res-key { font-weight: 700; }
.ie-res-why { flex-basis: 100%; font-size: 14px; color: var(--ie-ink-2); padding-left: 34px; }
.ie-jump { font: inherit; font-size: 14px; font-weight: 600; color: var(--ie-accent); background: none; border: 0; cursor: pointer; padding: 0 4px; }
.ie-raw { white-space: pre-wrap; font-family: var(--ie-mono); font-size: 14px; }
/* ielts-paper-css:end */

/* IELTS Reading's own: its colour, the passage in a serif, Spot's words, Judge's statement. */
.card { --ie-skill: #1b7f45; --ie-skill-bg: #e3f4ea; }
.card.nightMode, .card.night_mode, .nightMode .card, .night_mode .card { --ie-skill: #5fd394; --ie-skill-bg: #173726; }
.ie-para { display: flex; gap: 10px; align-items: flex-start; margin: 6px 0 10px; }
.ie-block { display: flex; gap: 10px; align-items: flex-start; margin: 0 0 12px; }
.ie-letter { flex: none; font-weight: 800; color: var(--ie-skill); font-size: 17px; line-height: 1.6; min-width: 1em; }
.ie-letter:empty { display: none; }
.ie-passage { flex: 1; min-width: 0; font-family: var(--ie-serif); font-size: 17px; line-height: 1.6; }
.ie-statement { font-size: 20px; font-weight: 600; line-height: 1.4; margin: 10px 0; }
.ie-statement.ie-small { font-size: 15px; font-weight: 400; color: var(--ie-ink-2); }
.ie-under { text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 3px; text-decoration-color: var(--ie-skill); }
.ie-under.ie-found { background: var(--ie-ok-bg); }
.ie-under.ie-missed { background: var(--ie-warn-bg); }
.ie-w { cursor: pointer; border-radius: 4px; padding: 0 1px; }
.ie-w:hover { background: var(--ie-chip); }
.ie-w.ie-found { background: var(--ie-ok-bg); color: var(--ie-ok); font-weight: 700; }
.ie-w.ie-miss { background: var(--ie-bad-bg); text-decoration: line-through; }
.ie-w.ie-missed { background: var(--ie-warn-bg); }
.ie-done .ie-w { cursor: default; }
.ie-pairs { display: flex; flex-direction: column; gap: 4px; margin: 6px 0 10px; }
.ie-pair { display: flex; flex-wrap: wrap; gap: 8px; align-items: baseline; font-size: 16px; padding: 4px 8px; border-radius: 8px; background: var(--ie-soft); }
.ie-pair.ie-ok { background: var(--ie-ok-bg); }
.ie-pair.ie-bad { background: var(--ie-warn-bg); }
.ie-pair-mark { font-weight: 800; }
.ie-pair-arrow { color: var(--ie-ink-3); }
.ie-pair-text { font-family: var(--ie-serif); font-weight: 600; }
.mobile .ie-passage { font-size: 16px; }
```
