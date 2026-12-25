# IELTS Writing

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "ielts-writing",
  "title": "IELTS Writing",
  "summary": "IELTS Academic Writing in one note type. A frame note makes two cards that open one after another: Frame (write one sentence on a pattern with slots) and Fix (rewrite a band 5 sentence at band 7). A model note makes Plan (put a model answer's paragraphs in order) and then Draft (write the whole answer on the clock, with a word count, and set it beside the model). An exam note makes one Exam card: one task as on the computer-delivered test, then you rate your answer against the band rubric, criterion by criterion. No notes are included: add your own. Not affiliated with or endorsed by the IELTS partners.",
  "summaries": {
    "vi": "IELTS Academic Writing trong một note type. Một note khung câu tạo hai thẻ lần lượt mở ra: Frame (viết một câu theo một khung có chỗ trống) và Fix (viết lại một câu band 5 thành câu band 7). Một note bài mẫu tạo Plan (xếp các đoạn của một bài mẫu theo đúng thứ tự) rồi Draft (viết cả bài có tính giờ và đếm từ, rồi đặt cạnh bài mẫu). Một note bài thi tạo một thẻ Exam: một đề như khi thi trên máy tính, sau đó bạn tự chấm bài của mình theo thang điểm, từng tiêu chí một. Mẫu không kèm note nào: hãy thêm note của bạn. Không liên kết với, cũng không được các đối tác IELTS chứng thực."
  },
  "version": "1.2.0",
  "quick_asks": [
    {
      "id": "other_frames",
      "name": {
        "en": "Other ways to write it",
        "vi": "Cách viết khác"
      },
      "text": "For IELTS Writing Task {{Task}}, I practise this sentence frame: “{{Frame}}”. A model sentence: {{Model}}. Give me three other frames that do the same job in a report or an essay. For each, a bullet with the frame, how it differs (tone, emphasis, grammar), and the model sentence rewritten with it. Say which one is the safest when I am unsure. Keep it short.",
      "cards": [
        "Frame"
      ]
    },
    {
      "id": "why_fixed",
      "name": {
        "en": "Why these changes",
        "vi": "Vì sao sửa như vậy"
      },
      "text": "For IELTS Writing, the weak version is: {{Weak}}. The better one is: {{Fixed}}. The changes: {{Fixes}}. For each change, give a bullet with what was wrong, the rule or habit behind it in one plain sentence, and one more pair, wrong then right, on another topic. End with the one change that would raise my own writing most.",
      "cards": [
        "Fix"
      ]
    },
    {
      "id": "more_ideas",
      "name": {
        "en": "More ideas for this task",
        "vi": "Thêm ý cho đề này"
      },
      "text": "The IELTS Writing Task {{Task}} question is: {{Prompt}}. Points I already have: {{Points}}. Give me three more, each a bullet with the point in one sentence, a concrete example or figure that supports it, and which paragraph it belongs in. For Task 1, give trends or contrasts worth comparing, only ones the figure really shows. Do not write the essay. Keep it short.",
      "cards": [
        "Plan",
        "Draft"
      ]
    },
    {
      "id": "sentence_to_fix",
      "name": {
        "en": "Give me one to fix",
        "vi": "Cho tôi một câu để sửa"
      },
      "text": "Quiz me on mistakes like the ones in this IELTS Writing correction. Weak: {{Weak}}. Fixed: {{Fixed}}. Write one new sentence on another topic with the same kind of mistake and ask me to rewrite it. Ask only that and do not give the solution. When I reply, tell me whether my version is right and what else could be better, in 2 sentences, then give the next one, a little harder.",
      "cards": [
        "Fix"
      ],
      "remember": false
    }
  ],
  "changes": [
    {
      "version": "1.2.0",
      "en": [
        "Four quick asks for the Assistant's panel: press 💬 while reviewing for other sentence frames, the reason behind each correction, more ideas for a task, or a sentence to fix yourself.",
        "They are yours to edit or delete in the Assistant, under Quick asks; an update never brings one back."
      ],
      "vi": [
        "Bốn câu hỏi nhanh cho bảng của Trợ lý: nhấn 💬 khi đang ôn để xem các khung câu khác, lý do của từng chỗ sửa, thêm ý cho đề bài, hoặc để nhận một câu cho bạn tự sửa.",
        "Bạn sửa hay xóa chúng tùy ý trong Trợ lý, mục Câu hỏi nhanh; bản cập nhật không thêm lại câu đã xóa."
      ]
    },
    {
      "version": "1.1.0",
      "en": [
        "The Exam card's back can estimate your band with AI: a band for each criterion, why, and up to three things to fix. Rate yourself, then press Estimate my band.",
        "It is an estimate, not an official score, and never grades the card. Switch it off, or pick its model, under Note type features: Band Estimate."
      ],
      "vi": [
        "Mặt sau thẻ Exam có thể ước lượng band của bạn bằng AI: band cho từng tiêu chí, lý do, và tối đa ba điểm cần sửa. Hãy tự chấm, rồi bấm Ước lượng band.",
        "Đó là ước lượng, không phải điểm chính thức, và không bao giờ chấm thẻ. Tắt nó, hoặc chọn model cho nó, ở Tính năng của note type: Band Estimate."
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
        "First version: Frame and Fix cards train the sentences an answer is built from, Plan and Draft cards a whole answer beside a model, and an Exam card sits one task on the clock, as on the computer test."
      ],
      "vi": [
        "Phiên bản đầu tiên: các thẻ Frame và Fix luyện những câu tạo nên một bài viết, các thẻ Plan và Draft luyện cả bài bên cạnh một bài mẫu, và thẻ Exam cho bạn làm một đề có tính giờ, như khi thi trên máy tính."
      ]
    }
  ],
  "memory_stage": {
    "unlock_stability_days": 10,
    "unlock_retrievability": 0.85,
    "daily_unlock_cap": 10,
    "templates": {
      "Fix": {
        "unlocks_after": "Frame"
      },
      "Draft": {
        "unlocks_after": "Plan",
        "front_swaps": [
          {
            "from": "Prompt",
            "to": "Twin",
            "with": []
          }
        ],
        "swap_share": 0.7
      }
    }
  },
  "settings": {
    "answer_grading": {
      "cards": {
        "Frame": {
          "choice_slow_seconds": 0
        },
        "Fix": {
          "choice_slow_seconds": 0
        },
        "Plan": {
          "choice_slow_seconds": 0
        },
        "Draft": {
          "choice_slow_seconds": 0
        },
        "Exam": {
          "choice_good_from": 0.95,
          "choice_hard_from": 0.79,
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
      "card": "Frame, Fix, Plan, Draft",
      "feature": "Memory Stages",
      "setting": "On (set up by Install): Fix opens after Frame, Draft after Plan; once a Draft card is strong it sometimes asks the Twin, a new task of the same type, in the Prompt's place. For this note type: secure at 10 days and 85%, 10 notes unlocked a day",
      "why": "It opens each note's second card once the first is secure, and keeps a strong Draft from being answered from memory."
    },
    {
      "card": "Frame, Fix, Plan, Draft",
      "feature": "Answer Grading",
      "setting": "On; Slower than 0 (off) on these cards",
      "why": "Its Choice section grades the points you keep ticked and the paragraphs you put in order; writing takes the time it takes."
    },
    {
      "card": "Exam",
      "feature": "Answer Grading",
      "setting": "For the Exam card: Good from 95%, Hard from 79%, Slower than 0 (off)",
      "why": "Your rubric bands give a mean: at your target band it is Good, half a band under it Hard, lower Again."
    },
    {
      "card": "All cards",
      "feature": "Voice Answer",
      "setting": "Off for this note type",
      "why": "Writing cards are typed, at a desk."
    },
    {
      "card": "All cards",
      "feature": "Auto Flip",
      "setting": "Off for this note type",
      "why": "An answer takes its writing time; you turn the card over when it is done."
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
      "setting": "FSRS on, desired retention 0.85; Frame, Fix, Plan and Draft in IELTS::3 Writing::1 Learning, the Exam in IELTS::3 Writing::2 Exam",
      "why": "The IELTS bundle's Study Path opens an Exam once most of its section's Frame and Plan cards are secure."
    }
  ],
  "features": {
    "band_estimate": {
      "default_on": true,
      "note_type": {
        "skill": "writing"
      }
    }
  }
}
```

## Note type

```json note-type
{
  "name": "IELTS Writing",
  "fields": [
    "ID",
    "Kind",
    "Task",
    "Type",
    "Frame",
    "Ask",
    "Figure",
    "Model",
    "Points",
    "Weak",
    "Fixed",
    "Fixes",
    "Prompt",
    "Outline",
    "Parts",
    "KeyPhrases",
    "Twin",
    "ExamCard",
    "Test",
    "Words",
    "ModelBand",
    "ModelNote",
    "Rubric",
    "VI",
    "Source",
    "Verified"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Frame

```html front
{{#Frame}}
<div class="ie ie-writing" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span>{{#Type}}<span class="ie-chip" id="ie-type">{{Type}}</span>{{/Type}}
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-task">{{Ask}}</div>
  {{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}
  <div class="ie-label">Use this frame</div>
  <div class="ie-frame" id="ie-frame">{{Frame}}</div>
  <textarea class="ie-box" id="ie-box" rows="3" placeholder="Write your sentence here"></textarea>
  <div class="ie-row"><span class="ie-spacer"></span><button type="button" class="ie-btn ie-primary" id="ie-done">Compare ▸</button></div>
  <div class="ie-foot"><span id="ie-how">Write the sentence, then Enter to compare it with the model</span><span class="ie-id">{{ID}}</span></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Frame front: the Ask, the frame with its slots, and a box for one sentence. What is written
   goes to the back, beside the model; nothing grades it here. */
(function () {
  var K = window.IELTSKit, W = window.IELTSWriting, root = document.getElementById("ie-card");
  var box = document.getElementById("ie-box"), how = document.getElementById("ie-how");
  if (!K || !W || !root || !box || !how) return;
  W.type(document.getElementById("ie-type"));
  W.slots(document.getElementById("ie-frame"));
  W.box(root, box, document.getElementById("ie-done"), how, true);
})();
</script>
{{/Frame}}
```

```html back
<div class="ie ie-writing ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span>{{#Type}}<span class="ie-chip" id="ie-type">{{Type}}</span>{{/Type}}
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-small">{{Ask}}</div>
  <div class="ie-mine ie-hide" id="ie-mine"><div class="ie-label">Yours</div><div class="ie-prose" id="ie-yours"></div></div>
  <div class="ie-label">Model</div>
  <div class="ie-model-line">{{Model}}</div>
  <div class="ie-frame ie-small" id="ie-frame">{{Frame}}</div>
  {{#Points}}<div class="ie-label">Check yours: untick what it misses</div><div class="ie-checks" id="ie-checks"></div><div class="ie-grade" id="ie-note"></div>{{/Points}}
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>The ticks you keep are the share Omnia grades.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-points">{{Points}}</div></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Frame back: yours above the model, the frame again, and the Points to check yours against:
   each starts ticked; untick what yours misses, and the share kept is the card's quiz score. */
(function () {
  var K = window.IELTSKit, W = window.IELTSWriting;
  if (!K || !W) return;
  W.type(document.getElementById("ie-type"));
  W.slots(document.getElementById("ie-frame"));
  var state = K.load(), mine = document.getElementById("ie-mine");
  if (state && mine) {
    W.prose(document.getElementById("ie-yours"), state.text);
    mine.classList.remove("ie-hide");
  }
  var checks = document.getElementById("ie-checks"), note = document.getElementById("ie-note");
  if (checks && note) {
    W.checklist(checks, note, K.parts(K.raw("points")), "omnia:answer:quiz",
      state ? state.elapsed : 0);
  }
})();
</script>
```

### Fix

```html front
{{#Weak}}
<div class="ie ie-writing" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span><span class="ie-chip">Band up</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-label">A band 5 sentence</div>
  <div class="ie-focus ie-weak">{{Weak}}</div>
  <div class="ie-ask">Rewrite it at band 7 or above.</div>
  {{#Ask}}<details class="ie-fold"><summary>The task it answers</summary><div class="ie-fold-body">{{Ask}}</div></details>{{/Ask}}
  <textarea class="ie-box" id="ie-box" rows="3" placeholder="Your rewrite"></textarea>
  <div class="ie-row"><span class="ie-spacer"></span><button type="button" class="ie-btn ie-primary" id="ie-done">Compare ▸</button></div>
  <div class="ie-foot"><span id="ie-how">Mend its grammar and its wording, then Enter to compare</span><span class="ie-id">{{ID}}</span></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Fix front: a band 5 sentence to rewrite. What is written goes to the back, beside the band 7
   rewrite and what changed; nothing grades it here. */
(function () {
  var K = window.IELTSKit, W = window.IELTSWriting, root = document.getElementById("ie-card");
  var box = document.getElementById("ie-box"), how = document.getElementById("ie-how");
  if (!K || !W || !root || !box || !how) return;
  W.box(root, box, document.getElementById("ie-done"), how, true);
})();
</script>
{{/Weak}}
```

```html back
<div class="ie ie-writing ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span><span class="ie-chip">Band up</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-label">Band 5</div>
  <div class="ie-small ie-weak" id="ie-weak">{{Weak}}</div>
  <div class="ie-mine ie-hide" id="ie-mine"><div class="ie-label">Yours</div><div class="ie-prose" id="ie-yours"></div></div>
  <div class="ie-label">Band 7+</div>
  <div class="ie-model-line" id="ie-fixed">{{Fixed}}</div>
  {{#Fixes}}<div class="ie-label">What changed: untick each fix yours misses</div><div class="ie-checks" id="ie-checks"></div><div class="ie-grade" id="ie-note"></div>{{/Fixes}}
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Struck out: what the band 5 sentence had; green: what replaced it.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-fixes">{{Fixes}}</div></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Fix back: the band 5 sentence, yours, and the band 7 rewrite, then each fix as a change
   ("x → y (why)"): x struck out in the band 5 sentence, y lit in the rewrite. Each fix starts
   ticked; untick the ones yours misses, and the share kept is the card's quiz score. */
(function () {
  var K = window.IELTSKit, W = window.IELTSWriting;
  if (!K || !W) return;
  var state = K.load(), mine = document.getElementById("ie-mine");
  if (state && mine) {
    W.prose(document.getElementById("ie-yours"), state.text);
    mine.classList.remove("ie-hide");
  }
  var fixes = K.parts(K.raw("fixes")).map(function (item) {
    var m = /^(.*?)\s*(?:→|->)\s*(.*?)\s*(?:\(([^()]*)\))?\s*$/.exec(item);
    return m && m[1] ? {from: m[1], to: m[2], why: m[3] || ""} : {from: "", to: item, why: ""};
  });
  /* A fix's side as the stretches the sentence holds: "a … b" and "a / b" are two. */
  function pieces(side) {
    return side.split(/\s*(?:…|\.\.\.|\s\/\s)\s*/).filter(function (piece) {
      return piece.length > 1;
    });
  }
  var weak = document.getElementById("ie-weak"), fixed = document.getElementById("ie-fixed");
  fixes.forEach(function (fix) {
    pieces(fix.from).forEach(function (piece) { if (weak) K.mark(weak, piece, "ie-del"); });
    pieces(fix.to).forEach(function (piece) { if (fixed) K.mark(fixed, piece, "ie-ins"); });
  });
  var checks = document.getElementById("ie-checks"), note = document.getElementById("ie-note");
  if (!checks || !note) return;
  W.checklist(checks, note, fixes, "omnia:answer:quiz", state ? state.elapsed : 0,
    function (el, fix) {
      if (fix.from) {
        K.el(el, "span", "ie-fix-from", fix.from);
        K.el(el, "span", "ie-fix-arrow", "→");
      }
      K.el(el, "span", "ie-fix-to", fix.to);
      if (fix.why) K.el(el, "span", "ie-fix-why", fix.why);
    });
})();
</script>
```

### Plan

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    FLIP_AFTER_MS: 1200   // the card turns over this long after the last paragraph is placed (or 0)
  };
  /* ===== end of settings ===== */
</script>
{{#Outline}}
<div class="ie ie-writing" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span>{{#Type}}<span class="ie-chip" id="ie-type">{{Type}}</span>{{/Type}}
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-prompt ie-text">{{Prompt}}</div>
  {{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}
  <div class="ie-ask">Put the paragraphs of an answer in order: tap the first, then the next.</div>
  <div class="ie-tiles" id="ie-tiles"></div>
  <div class="ie-row" id="ie-row"><span class="ie-status" id="ie-status"></span></div>
  <div class="ie-foot"><span id="ie-how">Tap the paragraphs in order · Undo takes the last one back · 0 = I don't know</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-outline">{{Outline}}</div></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Plan front: the model's Outline, one tile per paragraph, shuffled (never in the right order)
   and without its label (Intro, Overview…), which would say where it goes. Tap them in order;
   once the last is placed, the paragraphs in their right place out of all is the score Omnia's
   Answer Grading grades. Without Omnia the order shows and you grade yourself. */
(function () {
  var K = window.IELTSKit, W = window.IELTSWriting, root = document.getElementById("ie-card");
  var tiles = document.getElementById("ie-tiles"), status = document.getElementById("ie-status");
  var row = document.getElementById("ie-row"), how = document.getElementById("ie-how");
  if (!K || !W || !root || !tiles || !status || !row || !how) return;
  W.type(document.getElementById("ie-type"));
  var lines = K.parts(K.raw("outline")).map(W.line), live = K.live();
  var state = {key: K.key(), order: shuffled(lines.length), seq: [], done: false,
    started: Date.now()};
  K.save(state);
  if (lines.length < 2) {
    status.textContent = "This card needs an Outline of two lines or more.";
    how.textContent = "Flip when ready";
    return;
  }
  /* 0..n-1 in a random order, never the right one. */
  function shuffled(n) {
    var order = [];
    for (var i = 0; i < n; i++) order.push(i);
    for (var j = n - 1; j > 0; j--) {
      var k = Math.floor(Math.random() * (j + 1)), held = order[j];
      order[j] = order[k];
      order[k] = held;
    }
    if (n > 1 && order.every(function (v, at) { return v === at; })) order.push(order.shift());
    return order;
  }
  function inPlace() {
    return state.seq.filter(function (v, at) { return v === at; }).length;
  }
  function draw() {
    tiles.textContent = "";
    state.order.forEach(function (idx, pos) {
      var at = state.seq.indexOf(idx);
      var tile = K.button(tiles, "ie-tile", "", function () { tap(idx); });
      K.el(tile, "span", "ie-key", at >= 0 ? String(at + 1) : String.fromCharCode(65 + pos));
      var job = lines[idx].text;
      K.el(tile, "span", "ie-tile-text", job.charAt(0).toUpperCase() + job.slice(1));
      if (at >= 0) tile.classList.add("ie-placed");
      if (state.done) {
        tile.disabled = true;
        if (!state.gaveUp) tile.classList.add(at === idx ? "ie-ok" : "ie-bad");
      }
    });
  }
  function paint() {
    var n = lines.length;
    status.textContent = !state.done ? (state.seq.length ? state.seq.length + " of " + n +
      " placed" : "") : state.gaveUp ? "See the plan on the back" : inPlace() + " of " + n +
      " in place";
  }
  function tap(idx) {
    if (state.done || state.seq.indexOf(idx) >= 0) return;
    state.seq.push(idx);
    K.save(state);
    if (state.seq.length === lines.length) {
      finish(false);
      return;
    }
    draw();
    paint();
  }
  function undo() {
    if (state.done || !state.seq.length) return;
    state.seq.pop();
    K.save(state);
    draw();
    paint();
  }
  function finish(gaveUp) {
    if (state.done) return;
    state.done = true;
    state.gaveUp = gaveUp;
    state.elapsed = Date.now() - state.started;
    K.keys(root, null);
    root.classList.add("ie-done");
    draw();
    paint();
    how.textContent = live ? "" : "Flip to see the plan, then grade yourself";
    K.save(state);
    K.report("omnia:answer:quiz", gaveUp ? 0 : inPlace(), lines.length, state.elapsed,
      function (ease) {
        state.graded = ease;
        K.save(state);
      });
    K.flip(root, CFG.FLIP_AFTER_MS);
  }
  K.button(row, "ie-btn", "Undo", undo);
  K.button(row, "ie-btn", "0 · I don't know", function () { finish(true); });
  K.keys(root, function (key) {
    if (key !== "0") return false;
    finish(true);
    return true;
  });
  draw();
  paint();
})();
</script>
{{/Outline}}
```

```html back
<div class="ie ie-writing ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span>{{#Type}}<span class="ie-chip" id="ie-type">{{Type}}</span>{{/Type}}
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-grade" id="ie-grade"></div>
  <div class="ie-prompt ie-small">{{Prompt}}</div>
  <div class="ie-label">The plan, paragraph by paragraph</div>
  <ol class="ie-outline" id="ie-outline"></ol>
  {{#Points}}<div class="ie-label">What the model does</div><ul class="ie-points" id="ie-points"></ul>{{/Points}}
  {{#Parts}}<details class="ie-fold"><summary>Model</summary><div class="ie-fold-body"><div class="ie-model" id="ie-model">{{Parts}}</div></div></details>{{/Parts}}
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Each paragraph has one job; Task 1 gives its overview before the details.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-outline">{{Outline}}</div><div id="ie-d-points">{{Points}}</div></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Plan back: the Outline in its right order, each paragraph's job named; where you placed one
   elsewhere, where you put it. Then what the model does, and the model itself. */
(function () {
  var K = window.IELTSKit, W = window.IELTSWriting;
  var verdict = document.getElementById("ie-verdict"), grade = document.getElementById("ie-grade");
  var list = document.getElementById("ie-outline");
  if (!K || !W || !verdict || !grade || !list) return;
  W.type(document.getElementById("ie-type"));
  var lines = K.parts(K.raw("outline")).map(W.line), state = K.load();
  var placed = !!(state && state.done && !state.gaveUp), right = 0;
  lines.forEach(function (line, i) {
    var item = K.el(list, "li", "ie-out");
    if (line.label) K.el(item, "span", "ie-out-label", line.label);
    K.el(item, "span", "ie-out-text", line.text);
    if (!placed) return;
    var at = state.seq.indexOf(i);
    if (at === i) right += 1;
    item.classList.add(at === i ? "ie-ok" : "ie-bad");
    K.el(item, "span", "ie-out-mark", at === i ? "✓" : "✗ you: " + (at + 1));
  });
  if (placed) {
    verdict.textContent = right + " / " + lines.length + " in place";
    verdict.className = "ie-verdict " + (right === lines.length ? "ie-good" : "ie-wrong");
  } else {
    verdict.textContent = state && state.gaveUp ? "Not placed: learn the plan below" :
      "Not answered here: grade yourself";
    verdict.className = "ie-verdict ie-none";
  }
  if (state && state.graded) grade.textContent = "Omnia graded this card " + K.EASE[state.graded];
  var points = document.getElementById("ie-points");
  if (points) {
    K.parts(K.raw("points")).forEach(function (point) { K.el(points, "li", "", point); });
  }
  W.paragraphs(document.getElementById("ie-model"));
})();
</script>
```

### Draft

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    TASK1_MINUTES: 20,   // the clock for a Task 1 answer (the test's); past it, it counts on in amber
    TASK2_MINUTES: 40    // the clock for a Task 2 answer
  };
  /* ===== end of settings ===== */
</script>
{{#Outline}}{{#Parts}}
<div class="ie ie-writing" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span>{{#Type}}<span class="ie-chip" id="ie-type">{{Type}}</span>{{/Type}}<span class="ie-chip ie-new ie-hide" id="ie-new">New task</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-prompt ie-text">{{Prompt}}</div>
  {{#Figure}}<div class="ie-figure" id="ie-figure">{{Figure}}</div>{{/Figure}}
  <div class="ie-hint" id="ie-hint"></div>
  <textarea class="ie-box ie-essay" id="ie-box" rows="14" placeholder="Write your answer here"></textarea>
  <div class="ie-row"><span class="ie-words" id="ie-words"></span><span class="ie-spacer"></span><button type="button" class="ie-btn ie-primary" id="ie-done">Compare ▸</button></div>
  <div class="ie-foot"><span id="ie-how">Write the whole answer, then Ctrl+Enter to compare it with the model</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-task">{{Task}}</div><div id="ie-d-outline">{{Outline}}</div><div id="ie-d-prompt">{{Prompt}}</div><div id="ie-d-twin">{{Twin}}</div></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Draft front: the whole answer to the Prompt, on the test's clock (soft: past it, it counts on
   in amber) and with a word count, red under the task's minimum. Once the card is strong,
   Memory Stages may ask the Twin in the Prompt's place: a new task of the same type, so the
   answer is written, not recalled. Both hidden copies then read the Twin, and the model's
   Figure, which belongs to the other task, is hidden (a Task 1 Twin brings its own chart). */
(function () {
  var K = window.IELTSKit, W = window.IELTSWriting, root = document.getElementById("ie-card");
  var box = document.getElementById("ie-box"), words = document.getElementById("ie-words");
  var how = document.getElementById("ie-how"), hint = document.getElementById("ie-hint");
  if (!K || !W || !root || !box || !words || !how || !hint) return;
  W.type(document.getElementById("ie-type"));
  var swapped = !!K.raw("twin") && K.raw("prompt") === K.raw("twin");
  var figure = document.getElementById("ie-figure");
  if (swapped) {
    if (figure) figure.classList.add("ie-hide");
    document.getElementById("ie-new").classList.remove("ie-hide");
  }
  var labels = K.parts(K.raw("outline")).map(function (line) {
    return W.line(line).label;
  }).filter(Boolean);
  if (labels.length) hint.textContent = "Paragraphs: " + labels.join(" · ");
  var minutes = K.raw("task") === "1" ? CFG.TASK1_MINUTES : CFG.TASK2_MINUTES;
  K.clock(document.getElementById("ie-clock"), minutes * 60, {soft: true, prefix: "⏱ "});
  W.counter(box, words, W.least());
  var writing = W.box(root, box, document.getElementById("ie-done"), how, false);
  writing.state.swapped = swapped;
  K.save(writing.state);
})();
</script>
{{/Parts}}{{/Outline}}
```

```html back
<div class="ie ie-writing ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span>{{#Type}}<span class="ie-chip" id="ie-type">{{Type}}</span>{{/Type}}<span class="ie-chip ie-new ie-hide" id="ie-new">New task</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-why ie-hide" id="ie-twin-note">You wrote to a new task of the same type. The model answers the other task: compare how it is built, not what it says.</div>
  <div class="ie-compare" id="ie-compare">
    <div class="ie-hide" id="ie-mine"><div class="ie-label">Yours</div><div class="ie-prose" id="ie-yours"></div></div>
    <div><div class="ie-label" id="ie-model-label">Model</div><div class="ie-model" id="ie-model">{{Parts}}</div></div>
  </div>
  {{#KeyPhrases}}<div class="ie-label">Key phrases of the model</div><div class="ie-phrases" id="ie-phrases"></div>{{/KeyPhrases}}
  {{#Points}}<div class="ie-label">Check yours: untick what it misses</div><div class="ie-checks" id="ie-checks"></div><div class="ie-grade" id="ie-note"></div>{{/Points}}
  <details class="ie-fold"><summary>The model's task</summary><div class="ie-fold-body"><div class="ie-prompt">{{Prompt}}</div>{{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}</div></details>
  {{#Twin}}<details class="ie-fold ie-hide" id="ie-twin-fold"><summary>The task you wrote to</summary><div class="ie-fold-body">{{Twin}}</div></details>{{/Twin}}
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Marked in the model: its key phrases; ✓ beside each one yours uses too.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-task">{{Task}}</div><div id="ie-d-keyphrases">{{KeyPhrases}}</div><div id="ie-d-points">{{Points}}</div></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Draft back: yours beside the model, paragraph by paragraph, its key phrases marked (✓ when
   yours uses one too), then the Points to check yours against: each starts ticked; untick what
   yours misses, and the share kept is the card's quiz score. Written to the Twin, the model
   still answers the Prompt: it shows how such an answer is built. */
(function () {
  var K = window.IELTSKit, W = window.IELTSWriting;
  var verdict = document.getElementById("ie-verdict"), model = document.getElementById("ie-model");
  if (!K || !W || !verdict || !model) return;
  W.type(document.getElementById("ie-type"));
  var state = K.load(), text = state ? state.text || "" : "";
  var modelWords = W.paragraphs(model).reduce(function (n, p) {
    return n + W.count(p.textContent);
  }, 0);
  document.getElementById("ie-model-label").textContent = "Model · " + modelWords + " words";
  if (state) {
    var n = W.count(text), least = W.least();
    verdict.textContent = "Yours: " + n + " words (at least " + least + ") · " +
      K.fmt(state.elapsed);
    verdict.className = "ie-verdict " + (n < least ? "ie-wrong" : "ie-good");
    W.prose(document.getElementById("ie-yours"), text);
    document.getElementById("ie-mine").classList.remove("ie-hide");
    document.getElementById("ie-compare").classList.add("ie-two");
  } else {
    verdict.textContent = "Not written here: compare the model with your answer, then grade yourself";
    verdict.className = "ie-verdict ie-none";
  }
  if (state && state.swapped) {
    ["ie-new", "ie-twin-note", "ie-twin-fold"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.classList.remove("ie-hide");
    });
  }
  var mine = text.toLowerCase().replace(/[\s ]+/g, " ");
  var phrases = document.getElementById("ie-phrases");
  K.parts(K.raw("keyphrases")).forEach(function (phrase) {
    K.mark(model, phrase, "ie-keyphrase");
    if (!phrases) return;
    var used = !!state && mine.indexOf(phrase.toLowerCase().replace(/[\s ]+/g, " ")) >= 0;
    K.el(phrases, "span", "ie-phrase" + (used ? " ie-ok" : ""), (used ? "✓ " : "") + phrase);
  });
  var checks = document.getElementById("ie-checks"), note = document.getElementById("ie-note");
  if (checks && note) {
    W.checklist(checks, note, K.parts(K.raw("points")), "omnia:answer:quiz",
      state ? state.elapsed : 0);
  }
})();
</script>
```

### Exam

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    TASK1_MINUTES: 20,         // the time when ExamCard holds no number of minutes: Task 1,
    TASK2_MINUTES: 40,         // and Task 2
    AMBER_MINUTES: 5,          // the clock turns amber with this much time left,
    AMBER_SHARE: 0.25,         // or this share of the time, whichever is less
    FINISH_AT_TIME_UP: true,   // at 0:00 the answer is handed in, as in the test
    FLIP_AFTER_MS: 800         // after Hand in, the card turns over this long after
  };
  /* ===== end of settings ===== */
</script>
{{#ExamCard}}
<div class="ie ie-writing ie-exam ie-on-left" id="ie-exam">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span>{{#Type}}<span class="ie-chip" id="ie-type">{{Type}}</span>{{/Type}}
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-tabs"><button type="button" class="ie-tab" data-pane="left">Task</button><button type="button" class="ie-tab" data-pane="right">Answer</button></div>
  <div class="ie-split">
    <div class="ie-pane ie-pane-left" id="ie-left">
      <div class="ie-prompt ie-text">{{Prompt}}</div>
      {{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}
    </div>
    <div class="ie-pane ie-pane-right" id="ie-right">
      <textarea class="ie-box ie-sheet" id="ie-box" placeholder="Write your answer here"></textarea>
    </div>
  </div>
  <div class="ie-bar"><span class="ie-words" id="ie-words"></span><span class="ie-spacer"></span><button type="button" class="ie-btn ie-primary" id="ie-finish">Hand in</button></div>
  <div class="ie-result" id="ie-result"></div>
  <div class="ie-foot"><span id="ie-how">Select text in the task to highlight it · the model and the band rubric come after you hand in</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-examcard">{{ExamCard}}</div><div id="ie-d-task">{{Task}}</div><div id="ie-d-words">{{Words}}</div></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Writing Exam front: one task as on the computer-delivered test. The task on the left, the
   answer box on the right (tabs on a phone), the clock from ExamCard's minutes, the word
   count (red under the task's minimum), select-to-highlight in the task. Hand in (or 0:00)
   keeps the answer for the back and turns the card over; nothing is scored here: the back
   shows the model and you rate your answer against the band rubric. */
(function () {
  var K = window.IELTSKit, S = window.IELTSShell, W = window.IELTSWriting;
  var root = document.getElementById("ie-exam"), box = document.getElementById("ie-box");
  var words = document.getElementById("ie-words"), result = document.getElementById("ie-result");
  var how = document.getElementById("ie-how");
  if (!K || !S || !W || !root || !box || !words || !result || !how) return;
  W.type(document.getElementById("ie-type"));
  S.tabs(root);
  S.highlight([document.getElementById("ie-left")]);
  var least = W.least(), task1 = K.raw("task") === "1";
  W.counter(box, words, least);
  var sitting = S.sitting({
    root: root,
    minutes: parseFloat(K.raw("examcard")) || (task1 ? CFG.TASK1_MINUTES : CFG.TASK2_MINUTES),
    clock: document.getElementById("ie-clock"), amberMinutes: CFG.AMBER_MINUTES,
    amberShare: CFG.AMBER_SHARE, finishAtTimeUp: CFG.FINISH_AT_TIME_UP,
    button: document.getElementById("ie-finish"), finishLabel: "Hand in ▸",
    checkLabel: "Hand in", flipAfterMs: CFG.FLIP_AFTER_MS,
    collect: function () { return {text: box.value || ""}; },
    finished: function (state, live) {
      box.readOnly = true;
      root.classList.add("ie-done");
      var n = W.count(state.given.text);
      result.textContent = n + " words · handed in";
      result.className = "ie-result " + (n < least ? "ie-wrong" : "ie-good");
      if (!live) how.textContent = "Flip for the model and the band rubric, then grade yourself";
    }
  });
  box.addEventListener("input", sitting.changed);
})();
</script>
{{/ExamCard}}
```

```html back
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    TARGET_BAND: 7.5   // the band you aim for: your mean band against it grades the card
  };
  /* ===== end of settings ===== */
</script>
<div class="ie ie-writing ie-exam ie-back" id="ie-exam">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Writing</span><span class="ie-chip ie-kind">{{#Task}}Task {{Task}}{{/Task}}{{^Task}}Task{{/Task}}</span>{{#Type}}<span class="ie-chip" id="ie-type">{{Type}}</span>{{/Type}}
    <span class="ie-spacer"></span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-label">Your band, criterion by criterion: tap the one you reached</div>
  <div class="ie-rubric" id="ie-rubric"></div>
  <div class="ie-mean" id="ie-mean"></div>
  <div class="ie-grade" id="ie-grade"></div>
  <div class="omnia-slot" data-omnia="band_estimate"></div>
  <details class="ie-fold" id="ie-yours-fold" open><summary>Your answer</summary><div class="ie-fold-body ie-prose" id="ie-yours"></div></details>
  {{#Parts}}<details class="ie-fold"><summary>Model{{#ModelBand}} · band {{ModelBand}}{{/ModelBand}}</summary><div class="ie-fold-body"><div class="ie-model" id="ie-model">{{Parts}}</div>{{#ModelNote}}<div class="ie-why">{{ModelNote}}</div>{{/ModelNote}}</div></details>{{/Parts}}
  <details class="ie-fold"><summary>Task</summary><div class="ie-fold-body"><div class="ie-prompt">{{Prompt}}</div>{{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}</div></details>
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Rate it before you open the model; the mean against your target grades the card.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-task">{{Task}}</div><div id="ie-d-words">{{Words}}</div><div id="ie-d-rubric">{{Rubric}}</div></div>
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
/* ielts-writing:begin */
/* IELTS Writing: what the Writing cards share. Copy this block byte for byte into every side of
   every IELTS Writing card template, right after the kit (ielts-kit) and, on the Exam, the shell
   (ielts-shell). Fields are read through the kit, from the side's hidden data block. Nothing
   here grades free text: the learner's own answer is kept, shown beside the model, and checked
   by the learner (checklist), whose ticks a template may report as its quiz. */
window.IELTSWriting = (function () {
  var K = window.IELTSKit, W = {};
  var TYPES = {
    line: "Line graph", bar: "Bar chart", pie: "Pie charts", table: "Table",
    process: "Process", map: "Maps", mixed: "Mixed charts", opinion: "Opinion",
    discussion: "Discussion", problem: "Problem and solution",
    advantages: "Advantages and disadvantages", "two-part": "Two-part question"
  };

  /* The Type chip in words: "line" reads "Line graph". */
  W.type = function (chip) {
    if (!chip) return;
    var name = TYPES[String(chip.textContent).trim().toLowerCase()];
    if (name) chip.textContent = name;
  };
  /* A frame's [slots] in el as chips (its text). */
  W.slots = function (el) {
    if (!el) return;
    var text = el.textContent;
    el.textContent = "";
    text.split(/\[([^\]]*)\]/).forEach(function (piece, i) {
      if (i % 2) K.el(el, "span", "ie-slot", piece);
      else if (piece) el.appendChild(document.createTextNode(piece));
    });
  };
  /* Words as the test counts them: what stands between spaces, with a letter or a digit. */
  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) {
      return /[0-9A-Za-zÀ-ɏ]/.test(word);
    }).length;
  };
  /* The fewest words the task asks: the note's Words, else 150 (Task 1) or 250 (Task 2). */
  W.least = function () {
    return parseInt(K.raw("words"), 10) || (K.raw("task") === "1" ? 150 : 250);
  };
  /* A live count of box's words in el, red while under least. Returns the count now. */
  W.counter = function (box, el, least) {
    function paint() {
      var n = W.count(box.value);
      el.textContent = n + (n === 1 ? " word" : " words") + " · at least " + least;
      el.classList.toggle("ie-short", n < least);
      return n;
    }
    box.addEventListener("input", paint);
    paint();
    return paint;
  };
  /* A front's writing box: what is typed is kept for the back as it changes. Enter (oneLine,
     a sentence's box; Shift+Enter: a new line) or Ctrl+Enter, or the button, turns the card
     over; without Omnia, how says to flip. Returns {state, done}: state is {key, text,
     started, elapsed}. */
  W.box = function (root, box, button, how, oneLine) {
    var state = {key: K.key(), text: "", started: Date.now(), elapsed: 0};
    function keep() {
      state.text = box.value || "";
      state.elapsed = Date.now() - state.started;
      K.save(state);
    }
    function done() {
      keep();
      if (K.live()) K.flip(root, 0);
      else how.textContent = "Flip the card to compare yours with the model";
    }
    box.addEventListener("input", keep);
    box.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey || ev.altKey) return;
      if (!oneLine && !ev.ctrlKey && !ev.metaKey) return;
      if (ev.preventDefault) ev.preventDefault();
      done();
    });
    if (button) button.addEventListener("click", done);
    K.save(state);
    try { if (box.focus) box.focus(); } catch (e) { /* the learner taps the box */ }
    return {state: state, done: done};
  };
  /* What the learner wrote, in el, its lines kept. */
  W.prose = function (el, text) {
    el.textContent = text || "Nothing written";
    el.classList.toggle("ie-empty", !text);
  };
  /* An Outline line as {label, text}: "Intro: paraphrase" reads {label: "Intro", text:
     "paraphrase"}; a line with no label has label "". */
  W.line = function (line) {
    var m = /^([A-Za-z][A-Za-z0-9 ]{0,24}):\s+(.+)$/.exec(line);
    return m ? {label: m[1], text: m[2]} : {label: "", text: line};
  };
  /* A || field's HTML in el as paragraphs (a model's Parts); the paragraphs. */
  W.paragraphs = function (el) {
    if (!el) return [];
    var parts = K.parts(String(el.innerHTML || "")), out = [];
    el.textContent = "";
    parts.forEach(function (part) {
      var p = K.el(el, "p", "ie-par");
      p.innerHTML = part;
      out.push(p);
    });
    return out;
  };
  /* The self-check on a back, in box: items pre-ticked, the learner unticks what theirs misses
     (draw(el, item) fills an item; default: its text). The first touch reports ticked of all
     under message (the template's own quiz name) on every change, with elapsedMs; the grade
     Omnia gives is said in note. Left untouched, the button pressed grades the card. */
  W.checklist = function (box, note, items, message, elapsedMs, draw) {
    var ticked = items.map(function () { return true; }), touched = false, graded = 0;
    function count() {
      return ticked.filter(Boolean).length;
    }
    function paint() {
      var tally = count() + " of " + items.length + " ticked";
      note.textContent = !touched ? "All ticked: untick what yours misses, or grade with the buttons" :
        graded ? tally + " · Omnia graded this card " + K.EASE[graded] :
        tally + " · grade yourself with the buttons";
    }
    items.forEach(function (item, i) {
      var b = K.button(box, "ie-check ie-on"), mark = K.el(b, "span", "ie-tick", "✓");
      var body = K.el(b, "span", "ie-check-text");
      if (draw) draw(body, item);
      else body.textContent = item;
      b.addEventListener("click", function () {
        ticked[i] = !ticked[i];
        b.classList.toggle("ie-on", ticked[i]);
        mark.textContent = ticked[i] ? "✓" : "✗";
        touched = true;
        graded = 0;
        paint();
        K.report(message, count(), items.length, elapsedMs, function (ease) {
          graded = ease;
          paint();
        });
      });
    });
    if (items.length) paint();
  };
  return W;
})();
/* ielts-writing:end */
</script>
<script>
/* Writing Exam back: your answer's length and time, the rubric to rate it by (one row per
   criterion, "Criterion :: band 6 :: band 7 :: band 8"; tap the band you reached), and the
   model. Once every row has a band, the mean against CFG.TARGET_BAND is the share reported as
   the card's quiz, in hundredths: (mean - 5) / (target - 5), at most all of it. A card turned
   over before Hand in keeps what was written. */
(function () {
  var K = window.IELTSKit, S = window.IELTSShell, W = window.IELTSWriting;
  var verdict = document.getElementById("ie-verdict"), rubric = document.getElementById("ie-rubric");
  var mean = document.getElementById("ie-mean"), grade = document.getElementById("ie-grade");
  var yours = document.getElementById("ie-yours"), fold = document.getElementById("ie-yours-fold");
  if (!K || !S || !W || !verdict || !rubric || !mean || !grade || !yours || !fold) return;
  var BANDS = [6, 7, 8];
  var CRITERIA = ["Task", "Coherence and cohesion", "Vocabulary", "Grammar"];
  W.type(document.getElementById("ie-type"));
  W.paragraphs(document.getElementById("ie-model"));
  var state = S.review({}), least = W.least(), elapsed = 0;
  if (state) {
    var text = (state.given && state.given.text) || "", n = W.count(text), times = S.times(state);
    elapsed = state.elapsed;
    verdict.textContent = n + " words" + (n < least ? ", under " + least : "") + " · " +
      K.fmt(times.now) + (times.last !== null ? " (last time " + K.fmt(times.last) + ")" : "");
    verdict.className = "ie-verdict " + (n < least ? "ie-wrong" : "ie-good");
    W.prose(yours, text);
  } else {
    verdict.textContent = "Not written here: rate your own answer against the rubric";
    verdict.className = "ie-verdict ie-none";
    fold.classList.add("ie-hide");
  }
  var rows = K.parts(K.raw("rubric")).map(function (row) {
    var cells = row.split("::").map(function (cell) { return cell.trim(); });
    return {name: cells[0], says: cells.slice(1)};
  });
  if (!rows.length) rows = CRITERIA.map(function (name) { return {name: name, says: []}; });
  var picked = rows.map(function () { return 0; });
  rows.forEach(function (row, r) {
    var crit = K.el(rubric, "div", "ie-crit");
    K.el(crit, "div", "ie-crit-name", row.name);
    var cells = K.el(crit, "div", "ie-cells"), buttons = [];
    BANDS.forEach(function (band, b) {
      var cell = K.button(cells, "ie-cell", "", function () {
        picked[r] = picked[r] === band ? 0 : band;
        buttons.forEach(function (other, o) {
          other.classList.toggle("ie-picked", BANDS[o] === picked[r]);
        });
        sum();
      });
      K.el(cell, "b", "", String(band));
      if (row.says[b]) K.el(cell, "span", "", row.says[b]);
      buttons.push(cell);
    });
  });
  function sum() {
    grade.textContent = "";
    if (picked.some(function (band) { return !band; })) {
      mean.textContent = "";
      return;
    }
    var m = picked.reduce(function (a, b) { return a + b; }, 0) / picked.length;
    var share = Math.max(0, Math.min(1, (m - 5) / Math.max(CFG.TARGET_BAND - 5, 0.5)));
    mean.textContent = "Mean band " + (m % 1 ? String(m) : m.toFixed(1)) + " · your target " +
      CFG.TARGET_BAND;
    var sent = K.report("omnia:answer:quiz", Math.round(share * 100), 100, elapsed,
      function (ease) {
        if (ease) grade.textContent = "Omnia graded this card " + K.EASE[ease];
      });
    if (!sent) {
      grade.textContent = "Grade yourself: Good at your target, Hard half a band under it, " +
        "else Again";
    }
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

/* IELTS Writing's own: its colour, the writing boxes and the word count, the frame's slots, the
   checklists, Plan's tiles, yours beside the model, and the Exam's rubric. */
.card { --ie-skill: #6a4bd6; --ie-skill-bg: #efeafd; }
.card.nightMode, .card.night_mode, .nightMode .card, .night_mode .card { --ie-skill: #b7a2ff; --ie-skill-bg: #2a2246; }
.ie-prompt { font-size: 17px; line-height: 1.5; margin: 4px 0 10px; }
.ie-prompt.ie-small { font-size: 15px; color: var(--ie-ink-2); }
.ie-new { color: var(--ie-skill); background: var(--ie-skill-bg); }
.ie-frame { font-size: 18px; line-height: 1.6; background: var(--ie-soft); border: 1px dashed var(--ie-line); border-radius: 10px; padding: 8px 12px; margin: 4px 0 10px; }
.ie-frame.ie-small { font-size: 15px; }
.ie-slot { color: var(--ie-skill); background: var(--ie-skill-bg); border-radius: 6px; padding: 0 5px; font-style: italic; }
.ie-weak { font-style: italic; }
.ie-box { display: block; width: 100%; box-sizing: border-box; font: inherit; font-size: 17px; line-height: 1.5; color: var(--ie-ink); background: var(--ie-soft); border: 1.5px solid var(--ie-line); border-radius: 10px; padding: 8px 10px; margin: 8px 0 4px; resize: vertical; }
.ie-box:focus { outline: none; border-color: var(--ie-accent); }
.ie-box.ie-essay { min-height: 18em; }
.ie-box.ie-sheet { min-height: 55vh; margin: 0; }
.ie-words { font-size: 14px; font-weight: 600; color: var(--ie-ink-2); font-variant-numeric: tabular-nums; }
.ie-words.ie-short { color: var(--ie-bad); }
.ie-hint { font-size: 14px; color: var(--ie-ink-2); margin: 4px 0; }
.ie-hint:empty { display: none; }
.ie-prose { white-space: pre-wrap; font-size: 16px; line-height: 1.55; }
.ie-prose.ie-empty { color: var(--ie-ink-3); font-style: italic; }
.ie-task { font-size: 18px; font-weight: 500; line-height: 1.45; margin: 4px 0 10px; }
.ie-model-line { font-size: 18px; font-weight: 500; line-height: 1.45; background: var(--ie-ok-bg); border-left: 4px solid var(--ie-ok); border-radius: 12px; padding: 8px 14px; margin: 4px 0 10px; }
.ie-par { font-size: 16px; line-height: 1.55; margin: 0 0 10px; }
mark.ie-keyphrase { background: var(--ie-skill-bg); color: inherit; border-radius: 3px; box-shadow: 0 0 0 2px var(--ie-skill-bg); }
mark.ie-del { background: var(--ie-bad-bg); color: var(--ie-bad); text-decoration: line-through; }
mark.ie-ins { background: none; color: var(--ie-ok); font-weight: 700; text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 3px; }
.ie-compare { display: grid; grid-template-columns: 1fr; gap: 16px; }
.ie-compare.ie-two { grid-template-columns: 1fr 1fr; }
@media (max-width: 720px) { .ie-compare.ie-two { grid-template-columns: 1fr; } }
.mobile .ie-compare.ie-two { grid-template-columns: 1fr; }
.ie-checks { display: flex; flex-direction: column; gap: 4px; margin: 4px 0; }
.ie-check { display: flex; gap: 8px; align-items: baseline; text-align: left; font: inherit; font-size: 16px; color: var(--ie-ink); background: var(--ie-bad-bg); border: 1px solid var(--ie-line); border-radius: 8px; padding: 5px 10px; cursor: pointer; }
.ie-check.ie-on { background: var(--ie-ok-bg); }
.ie-tick { flex: none; width: 1.2em; font-weight: 800; color: var(--ie-bad); }
.ie-check.ie-on .ie-tick { color: var(--ie-ok); }
.ie-fix-from { text-decoration: line-through; color: var(--ie-bad); }
.ie-fix-arrow { color: var(--ie-ink-3); margin: 0 6px; }
.ie-fix-to { font-weight: 700; color: var(--ie-ok); }
.ie-fix-why { display: block; font-size: 14px; color: var(--ie-ink-2); }
.ie-phrases { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 8px; }
.ie-phrase { font-size: 14px; color: var(--ie-ink-2); background: var(--ie-chip); border-radius: 999px; padding: 3px 10px; }
.ie-phrase.ie-ok { color: var(--ie-ok); background: var(--ie-ok-bg); }
.ie-tiles { display: flex; flex-direction: column; gap: 6px; margin: 6px 0; }
.ie-tile { display: flex; gap: 10px; align-items: baseline; text-align: left; font: inherit; font-size: 16px; color: var(--ie-ink); background: var(--ie-card); border: 1.5px solid var(--ie-line); border-radius: 10px; padding: 8px 10px; cursor: pointer; }
.ie-tile:hover:not([disabled]) { border-color: var(--ie-accent); }
.ie-tile.ie-placed { border-color: var(--ie-accent); background: var(--ie-soft); }
.ie-tile.ie-placed .ie-key { background: var(--ie-accent); color: var(--ie-accent-ink); }
.ie-tile.ie-ok { border-color: var(--ie-ok); background: var(--ie-ok-bg); }
.ie-tile.ie-bad { border-color: var(--ie-bad); background: var(--ie-bad-bg); }
.ie-tile[disabled] { cursor: default; }
.ie-outline { margin: 4px 0 10px; padding-left: 1.6em; }
.ie-out { font-size: 16px; margin: 4px 0; padding: 2px 6px; border-radius: 8px; }
.ie-out.ie-ok { background: var(--ie-ok-bg); }
.ie-out.ie-bad { background: var(--ie-bad-bg); }
.ie-out-label { font-weight: 800; color: var(--ie-skill); margin-right: 6px; }
.ie-out-label::after { content: ":"; }
.ie-out-mark { font-weight: 800; margin-left: 6px; }
.ie-ok .ie-out-mark { color: var(--ie-ok); }
.ie-bad .ie-out-mark { color: var(--ie-bad); }
.ie-points { margin: 4px 0 10px; padding-left: 1.3em; font-size: 15px; color: var(--ie-ink-2); }
.ie-rubric { display: flex; flex-direction: column; gap: 10px; margin: 6px 0; }
.ie-crit-name { font-size: 15px; font-weight: 800; margin-bottom: 4px; }
.ie-cells { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.ie-cell { display: flex; flex-direction: column; gap: 2px; text-align: left; font: inherit; font-size: 13px; line-height: 1.35; color: var(--ie-ink-2); background: var(--ie-card); border: 1.5px solid var(--ie-line); border-radius: 10px; padding: 6px 8px; cursor: pointer; }
.ie-cell b { font-size: 16px; color: var(--ie-ink); }
.ie-cell.ie-picked { border-color: var(--ie-accent); background: var(--ie-soft); box-shadow: inset 0 0 0 1px var(--ie-accent); }
@media (max-width: 720px) { .ie-cells { grid-template-columns: 1fr; } }
.mobile .ie-cells { grid-template-columns: 1fr; }
.ie-mean { font-size: 17px; font-weight: 700; margin: 6px 0; }
.ie-mean:empty { display: none; }
```
