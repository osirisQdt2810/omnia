# Learning Quiz

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "learning-quiz",
  "title": "Learning Quiz",
  "summary": "A quiz note type for learning a technical subject one small step at a time. Each card asks one thing in one of 13 formats (predict the output, code cloze, spot the bug, put in order, worked and faded examples, estimates...) and grades itself: a pick among options, one typed value, lines tapped in order, or a key-point checklist. Answer Grading turns the result into the card's grade. One card per note; the cards are yours.",
  "summaries": {
    "vi": "Note type dạng quiz để học một môn kỹ thuật từng bước nhỏ. Mỗi thẻ hỏi một điều theo một trong 13 dạng (đoán kết quả, cloze mã, tìm lỗi, sắp xếp thứ tự, ví dụ giải sẵn và ví dụ khuyết dần, ước lượng...) và tự chấm: chọn một phương án, gõ một giá trị, chạm các dòng theo thứ tự, hoặc đánh dấu danh sách ý chính. Answer Grading biến kết quả thành điểm của thẻ. Mỗi note một thẻ; thẻ là của bạn."
  },
  "version": "1.5.0",
  "quick_asks": [
    {
      "id": "explain_simply",
      "name": {
        "en": "Explain it simply",
        "vi": "Giải thích dễ hiểu"
      },
      "text": "Explain this to me as if the idea were new to me ({{Track}}, {{Module}}). The question: {{Prompt}}. What the back explains: {{Explanation}}. Start with the idea in one plain sentence, then one everyday comparison, then how it works in at most four short steps, and end with where the comparison stops being true. Explain every technical word you use. Keep it short."
    },
    {
      "id": "why_not_others",
      "name": {
        "en": "Why not the other options",
        "vi": "Vì sao không chọn đáp án khác"
      },
      "text": "The question is: {{Prompt}}. {{Code}} The options: {{Options}}. The right answer: {{AnswerKey}}. The reasons given: {{OptionWhy}}. For each wrong option, give a bullet with the belief that makes someone pick it, why it is wrong here in one sentence, and in what situation it would be right, if there is one. End with the one difference that decides this question. Name the options by their words, not only their letters.",
      "cards": [
        "Quiz"
      ]
    },
    {
      "id": "in_practice",
      "name": {
        "en": "When it matters in practice",
        "vi": "Dùng thật khi nào"
      },
      "text": "The topic is {{Track}}, {{Module}}. The question: {{Prompt}}. What the back explains: {{Explanation}}. In short bullets, tell me: in one sentence, a real situation where knowing this changes a decision; what goes wrong when someone gets it wrong, and what they would see; one common misunderstanding; and what I should learn next because it builds on this. Say plainly what depends on the version or the setup. Keep it short: a list, not an essay."
    },
    {
      "id": "quiz_me",
      "name": {
        "en": "Quiz me further",
        "vi": "Đố tôi thêm"
      },
      "text": "Quiz me on the idea behind this question, not on its wording: {{Prompt}}. What it explains: {{Explanation}}. Ask one short question that applies the idea to a new situation. Ask only that one question and do not give its solution. When I reply, tell me whether I am right and why, in 2 sentences, then ask the next one, a little harder.",
      "remember": false
    }
  ],
  "changes": [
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
  "smart_notes": "",
  "guide": "guide.md",
  "guides": {
    "en": "guide.md",
    "vi": "guide.vi.md"
  },
  "recommended": [
    {
      "card": "Quiz",
      "feature": "Answer Grading",
      "setting": "On (Choice section)",
      "why": "It grades the card from the quiz's score."
    },
    {
      "card": "All cards",
      "feature": "Auto Flip",
      "setting": "Off for these decks (deck gear → Omnia: Auto-Flip…)",
      "why": "A quiz needs thinking time, and a Self card needs your judgement."
    },
    {
      "card": "Self",
      "feature": "Overdue Guard",
      "setting": "On",
      "why": "After a break it lowers a grade, unless you tick Choice under its Trusted answers."
    },
    {
      "card": "All cards",
      "feature": "Grading Status",
      "setting": "Label shown",
      "why": "It shows \"waiting for a quiz answer\" and who set the grade."
    },
    {
      "card": "All cards",
      "feature": "Deck options",
      "setting": "FSRS on, desired retention 0.90; new cards gathered by Deck, sorted Order gathered",
      "why": "The order you add the cards in is the order you learn them."
    }
  ]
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
    "Seq",
    "Format",
    "Grading",
    "Prompt",
    "Code",
    "Steps",
    "Options",
    "AnswerKey",
    "OptionWhy",
    "Answer",
    "Accept",
    "KeyPoints",
    "Explanation",
    "FigureFront",
    "FigureBack",
    "Prereq",
    "Source",
    "Verified",
    "QuizCard",
    "SelfCard"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Quiz

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    FLIP_AFTER_RIGHT_MS: 900,   // a right answer turns the card over after this long
    FLIP_AFTER_WRONG_MS: 2200   // a wrong one after this long, so you can read the result
  };
  /* ===== end of settings ===== */
</script>
{{#QuizCard}}
<div class="lq" id="lq-card">
  <div class="lq-top">
    {{#Track}}<span class="lq-chip">{{Track}}</span>{{/Track}}
    {{#Module}}<span class="lq-chip">{{Module}}</span>{{/Module}}
    {{#Seq}}<span class="lq-chip">{{Seq}}</span>{{/Seq}}
    <span class="lq-chip lq-fmt" id="lq-fmt"></span>
    <span class="lq-spacer"></span><span class="lq-chip lq-verify lq-hide" id="lq-verify">verify</span><span class="lq-chip lq-bar lq-hide" id="lq-bar"></span>
  </div>
  <div class="lq-prompt">{{Prompt}}</div>
  {{#Code}}<div class="lq-code">{{Code}}</div>{{/Code}}
  <div class="lq-todo" id="lq-todo"></div>
  {{#Steps}}<ol class="lq-steps" id="lq-steps"></ol>{{/Steps}}
  {{#FigureFront}}<div class="lq-fig">{{FigureFront}}</div>{{/FigureFront}}
  <div class="lq-widget" id="lq-widget"></div>
  <div class="lq-foot"><span id="lq-how"></span><span class="lq-id">{{ID}}</span></div>
</div>
<div class="lq-data">
  <div id="lq-d-id">{{ID}}</div><div id="lq-d-format">{{Format}}</div><div id="lq-d-grading">{{Grading}}</div>
  <div id="lq-d-steps">{{Steps}}</div><div id="lq-d-options">{{Options}}</div><div id="lq-d-answerkey">{{AnswerKey}}</div>
  <div id="lq-d-why">{{OptionWhy}}</div><div id="lq-d-answer">{{Answer}}</div><div id="lq-d-accept">{{Accept}}</div>
  <div id="lq-d-tags">{{Tags}}</div>
</div>
<script>
/* Learning Quiz: the shared helpers. The same block opens the script of every side of both
   card templates, so a side shown alone (a preview, another app) still has them.
   Fields are read from the hidden lq-data block through textContent, so a JSON field written
   HTML-escaped decodes. Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.LQ = (function () {
  var FORMATS = {
    CQ: "Concept check", PM: "Predict the output", PT: "Predict the value",
    KC: "Code cloze", PO: "Put in order", SB: "Spot the bug", WE: "Worked example",
    FE: "Faded example", EW: "Explain why", CC: "Compare", DL: "Label the diagram",
    SC: "Scenario", NE: "Estimate"
  };
  /* The "What to do" box. TODO is each format's own thinking, done before you answer; ANSWER is
     how you give the answer, by the way the card asks for it ("check": a Self card with key
     points; "self": you grade it). A step written as a list reads, by what the template can
     tell: its first item when Omnia passes card info (Answer Grading, on, grades the card);
     its second when the card can report its score (pycmd) but has no card info, where Answer
     Grading may grade it or not (it is off); its third when
     the card cannot report (another app). */
  var GRADED = ["The card turns over and grades itself.",
    "The card turns over and, with Answer Grading on, grades itself; otherwise grade yourself " +
      "with the buttons.",
    "On the back, grade yourself with the buttons."];
  var TODO = {
    CQ: ["Recall the term or fact the question asks for, before you look at any answer."],
    PM: ["Read the code line by line.",
      "Predict the exact output in your head, before you look at the options."],
    PT: ["Trace the code, on paper if it helps, and work out the one value it gives."],
    KC: ["Read the code around the gap, and say the missing piece in your head first."],
    PO: ["Picture the whole procedure, first step to last, before you tap a line."],
    SB: ["Find the line that is wrong, and say why it fails."],
    WE: ["Read each step and the reason it is there.",
      "Answer the question at the top aloud, in your own words."],
    FE: ["Read the worked steps and their reasons.",
      "Work out the blank steps (?) yourself, before anything else."],
    EW: ["Say two or three points aloud: what happens, and why."],
    CC: ["Name the one point where the two differ, before you look at the options."],
    DL: ["Name the part marked \"?\" in the figure, before you look at the options."],
    SC: ["Decide what you would do here, and why, before you look at the options."],
    NE: ["Work it out roughly, on paper if it helps: round each number first."]
  };
  var ANSWER = {
    choice: ["Press the number of your answer; 0 = I don't know, never a guess.", GRADED],
    typed: ["Type one value and press Enter; an empty Enter = I don't know.", GRADED],
    order: ["Tap the lines in the order they run, or press their numbers; 0 = I don't know.",
      GRADED],
    self: ["Flip the card and compare with the answer.", "Grade yourself with the buttons."],
    check: ["Flip the card.", ["Untick each key point you missed: that is your grade.",
      "Untick each key point you missed: with Answer Grading on, that is your grade; otherwise " +
        "grade yourself with the buttons.",
      "Untick each key point you missed, then grade yourself with the buttons."]]
  };
  var STORE = "lq.last";
  var L = {FORMATS: FORMATS, onKey: null};

  L.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    parent.appendChild(node);
    return node;
  };
  /* A field's text; the editor's non-breaking spaces read as plain ones. */
  L.raw = function (name) {
    var node = document.getElementById("lq-d-" + name);
    return node ? node.textContent.replace(/ /g, " ").trim() : "";
  };
  /* A list field: a JSON array, or items separated by || in a note typed by hand. */
  L.list = function (name) {
    var text = L.raw(name);
    if (text.charAt(0) === "[") {
      try {
        var items = JSON.parse(text);
        if (Array.isArray(items)) return items;
      } catch (e) { /* not JSON: read it as a || list */ }
    }
    return text.split("||").map(function (s) { return s.trim(); }).filter(Boolean);
  };
  /* An object field (JSON), or null. */
  L.json = function (name) {
    try {
      var value = JSON.parse(L.raw(name));
      return value && typeof value === "object" && !Array.isArray(value) ? value : null;
    } catch (e) { return null; }
  };
  /* Plain text into parent, with `backticks` as code. */
  L.inline = function (parent, text) {
    String(text).split("`").forEach(function (part, i) {
      if (part) L.el(parent, i % 2 ? "code" : "span", "", part);
    });
    return parent;
  };
  /* An option or a line: kept exactly, in monospace (asCode), or text with `code` spans. */
  L.optionText = function (parent, text, asCode) {
    if (asCode) L.el(parent, "pre", "lq-pre", text);
    else L.inline(L.el(parent, "span", "lq-text"), text);
  };
  /* A card's options are all code when its format's options are code or output (PM, KC, PO),
     or when one of them spans lines (a multi-line repr). */
  L.codeOptions = function (items) {
    return /^(PM|KC|PO)$/.test(L.raw("format").toUpperCase()) ||
      items.some(function (s) { return s.indexOf("\n") >= 0; });
  };
  /* What a Quiz card asks for: the Grading field, else guessed from the fields. */
  L.grading = function () {
    var g = L.raw("grading").toLowerCase();
    if (/^(choice|typed|order|self)$/.test(g)) return g;
    return L.list("options").length ? "choice" : "typed";
  };
  /* The right option's place in the stored order (AnswerKey A, B, ...), or -1. */
  L.answerIndex = function (count) {
    var key = L.raw("answerkey").toUpperCase();
    var i = key.length === 1 ? key.charCodeAt(0) - 65 : -1;
    return i >= 0 && i < count ? i : -1;
  };
  /* What Omnia tells the template about the card on screen (window.omniaCard), or null
     (Omnia missing, a preview, another app). */
  L.mastery = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note. */
  L.key = function () {
    var m = L.mastery();
    return m ? "card:" + m.card_id : "note:" + L.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page),
     with sessionStorage for apps that load the back as a new page. */
  L.save = function (state) {
    window.__lqLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  L.load = function () {
    var key = L.key(), state = window.__lqLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* 0..n-1 shuffled with the seed card_id:reps: the same on a redraw, new at each review.
     Without Omnia's card info, the stored order; an order card (scramble) is still shuffled,
     seeded by the note, and never left in the right order. */
  L.order = function (n, scramble) {
    var idx = [], i;
    for (i = 0; i < n; i++) idx.push(i);
    var m = L.mastery();
    var seed = m ? m.card_id + ":" + (m.reps || 0) : scramble ? "note:" + L.raw("id") : "";
    if (!seed) return idx;
    var next = random(seed);
    for (i = n - 1; i > 0; i--) {
      var j = Math.floor(next() * (i + 1)), tmp = idx[i];
      idx[i] = idx[j];
      idx[j] = tmp;
    }
    if (scramble && n > 1 && idx.every(function (v, p) { return v === p; })) idx.push(idx.shift());
    return idx;
  };
  /* A seeded generator: the FNV-1a hash of the seed, then mulberry32. */
  function random(seed) {
    var a = 2166136261;
    for (var i = 0; i < seed.length; i++) a = Math.imul(a ^ seed.charCodeAt(i), 16777619);
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      var x = Math.imul(a ^ (a >>> 15), 1 | a);
      x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
      return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
    };
  }
  /* The chip row: the format's name, "verify" on a note tagged verify, and its hiring bar from a
     bar::hire or bar::strong-hire tag (the stronger when it has both). */
  L.chips = function () {
    var chip = document.getElementById("lq-fmt"), code = L.raw("format");
    if (chip) {
      chip.textContent = FORMATS[code.toUpperCase()] || code;
      if (!code) chip.classList.add("lq-hide");
    }
    var flag = document.getElementById("lq-verify");
    if (flag && /(^|\s)verify(\s|$)/i.test(L.raw("tags"))) flag.classList.remove("lq-hide");
    var bar = document.getElementById("lq-bar"), level = "";
    L.raw("tags").split(/\s+/).forEach(function (tag) {
      var m = /^bar::(strong-hire|hire)(?:::|$)/i.exec(tag);
      if (m && level !== "strong-hire") level = m[1].toLowerCase();
    });
    if (bar && level) {
      bar.textContent = level === "strong-hire" ? "Strong-hire bar" : "Hire bar";
      bar.classList.add("lq-bar-" + level);
      bar.classList.remove("lq-hide");
    }
  };
  /* Worked steps with their sub-goal labels; a blank step shows "?". */
  L.steps = function () {
    var box = document.getElementById("lq-steps");
    if (!box) return;
    L.list("steps").forEach(function (step) {
      var s = typeof step === "string" ? {text: step, blank: step === "?"} : step || {};
      var li = L.el(box, "li", s.blank ? "lq-step lq-blank" : "lq-step");
      if (s.label) L.el(li, "span", "lq-step-label", String(s.label));
      L.inline(L.el(li, "span", "lq-step-text"), s.blank ? "?" : String(s.text || ""));
    });
  };
  /* The "What to do" box for a card answered `way`: the format's steps, then how to answer.
     Its grading step is picked as ANSWER's comment says: by card info, else pycmd, else you.
     In full while the card is new or young (answered fewer than two times before, or no card
     info from Omnia); on a familiar card, folded to one line, its key step, that a click opens.
     The click keeps the focus where it was, so a typed card's input still has the keyboard. */
  L.todo = function (way) {
    var box = document.getElementById("lq-todo");
    if (!box) return;
    var m = L.mastery(), who = typeof pycmd !== "function" ? 2 : m ? 0 : 1;
    var think = TODO[L.raw("format").toUpperCase()] || [];
    var steps = think.concat(ANSWER[way] || []).map(function (s) {
      return typeof s === "string" ? s : s[who];
    });
    var fold = L.el(box, "details", "lq-todo-box"), head = L.el(fold, "summary", "lq-todo-head");
    head.addEventListener("mousedown", function (ev) { ev.preventDefault(); });
    L.el(head, "span", "lq-todo-label", "What to do");
    L.el(head, "span", "lq-todo-hint", think.length ? think[think.length - 1] : steps[0]);
    var list = L.el(fold, "ol", "lq-todo-steps");
    steps.forEach(function (s) { L.el(list, "li", "", s); });
    fold.open = !m || (m.reps || 0) < 2;
  };
  /* Keys for the widget in root: fn(key) returns true when it used the key. One listener for
     the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, so a key never reaches a card that is gone. */
  L.keys = function (root, fn) {
    L.onKey = fn ? {root: root, fn: fn} : null;
  };
  if (!window.__lqKeysBound) {
    window.__lqKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.LQ && window.LQ.onKey, tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (tag === "INPUT" || tag === "TEXTAREA") return;
      if (hook.fn(ev.key)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  return L;
})();
window.LQ.chips();
</script>
<script>
/* Quiz front: draws the card's widget (choice, typed or order), checks the answer, reports
   the score to Omnia (its answer events: Answer Grading grades it) and turns the card over. */
(function () {
  var L = window.LQ, root = document.getElementById("lq-widget");
  var how = document.getElementById("lq-how") || {};
  if (!L || !root) return;
  var live = typeof pycmd === "function", started = Date.now(), grading = L.grading();
  var state = {key: L.key(), grading: grading, done: false};
  L.save(state);
  L.steps();
  L.todo(grading);

  /* The compact score message. It names the card, so a late report never grades another. */
  function report(right) {
    if (!live) return;
    var m = L.mastery();
    var message = "omnia:answer:quiz:" + (right ? 1 : 0) + ":1:" + (Date.now() - started) +
      (m ? ":" + m.card_id : "");
    try {
      pycmd(message, function (reply) {
        state.graded = reply && reply.ok ? reply.ease || 0 : 0;
        L.save(state);
      });
    } catch (e) { /* the buttons then grade the card */ }
  }
  function finish(right, text) {
    state.done = true;
    state.right = right;
    L.keys(root, null);
    root.classList.add("lq-done");
    L.el(root, "div", "lq-result " + (right ? "lq-good" : "lq-wrong"), text);
    how.textContent = live ? "" : "Flip to see why, then grade yourself";
    L.save(state);
    report(right);
    if (live) {
      setTimeout(function () {
        if (root.isConnected) pycmd("ans");
      }, right ? CFG.FLIP_AFTER_RIGHT_MS : CFG.FLIP_AFTER_WRONG_MS);
    }
  }
  function problem(text) {
    L.el(root, "div", "lq-problem", text);
    how.textContent = "Flip when ready";
  }
  function controls(label, onClick) {
    var row = L.el(root, "div", "lq-row"), button = L.el(row, "button", "lq-btn", label);
    button.type = "button";
    button.addEventListener("click", onClick);
    return row;
  }
  function digits(n, onDigit) {
    L.keys(root, function (key) {
      var d = /^[0-9]$/.test(key) ? +key : -1;
      if (d < 0 || d > n) return false;
      onDigit(d);
      return true;
    });
  }
  /* Answered aloud: Omnia's Voice Answer reads what was said against what this card declares
     here (a choice, a value, an order) and posts it as an "omnia-voice" event, applied exactly
     as the tap or the key would be. One listener per page, pointed at the card on screen. */
  function aloud(kind, options, apply) {
    if (!live) return;
    var m = L.mastery(), card = m ? m.card_id : null;
    var data = {kind: kind, options: options};
    if (card) data.card_id = card;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
    } catch (e) { return; }
    window.lqVoice = function (d) {
      // Said to this card only: an answer for another card (a late one) changes nothing here.
      if (card && d.card_id !== undefined && String(d.card_id) !== String(card)) return;
      if (root.isConnected && !state.done && d.understood) apply(d);
    };
    if (!window.lqVoiceListening) {
      window.lqVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.lqVoice) window.lqVoice(ev.detail || {});
      });
    }
  }

  /* choice: shuffled options, keys 1-n, 0 = I don't know */
  function askChoice() {
    var options = L.list("options").map(String), why = L.list("why").map(String);
    var n = options.length, answer = L.answerIndex(n);
    if (n < 2 || answer < 0) return problem("This card needs Options and an AnswerKey (A, B, ...).");
    var order = L.order(n, false), asCode = L.codeOptions(options), buttons = [], bodies = [];
    var box = L.el(root, "div", "lq-opts");
    state.order = order;
    order.forEach(function (idx, pos) {
      var b = L.el(box, "button", "lq-opt");
      b.type = "button";
      L.el(b, "span", "lq-n", String(pos + 1));
      bodies[idx] = L.el(b, "span", "lq-body");
      L.optionText(bodies[idx], options[idx], asCode);
      b.addEventListener("click", function () { pick(idx); });
      buttons[idx] = b;
    });
    controls("0 · I don't know", function () { pick(-1); });
    how.textContent = "Keys 1–" + n + " pick · 0 = I don't know";
    digits(n, function (d) { pick(d ? order[d - 1] : -1); });
    aloud("choice", order.map(function (idx) { return options[idx]; }), function (d) {
      pick(d.dont_know ? -1 : order[d.index]);
    });
    function pick(idx) {
      if (state.done) return;
      var right = idx === answer, explained = idx < 0 ? answer : idx;
      buttons.forEach(function (b, i) {
        b.disabled = true;
        if (i === answer) b.classList.add("lq-ok");
        else if (i === idx) b.classList.add("lq-bad");
      });
      if (idx >= 0) buttons[idx].classList.add("lq-picked");
      if (why[explained]) L.inline(L.el(bodies[explained], "span", "lq-why"), why[explained]);
      state.picked = idx;
      finish(right, right ? "✓ Right" : (idx < 0 ? "" : "✗ ") + "The answer is " +
        (order.indexOf(answer) + 1));
    }
  }

  /* typed: one value, compared as a number (or True/False) */
  function askTyped() {
    var acc = accept();
    if (!acc) return problem("This card needs Accept or a numeric Answer.");
    var row = L.el(root, "div", "lq-typed"), input = L.el(row, "input", "lq-input");
    input.type = "text";
    input.setAttribute("autocomplete", "off");
    input.setAttribute("autocapitalize", "off");
    input.setAttribute("spellcheck", "false");
    input.setAttribute("placeholder", "one value");
    var go = L.el(row, "button", "lq-btn lq-primary", "Check");
    go.type = "button";
    how.textContent = "Type one value, then Enter · empty Enter = I don't know";
    input.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter") return;
      ev.preventDefault();
      ev.stopPropagation();
      check();
    });
    go.addEventListener("click", check);
    /* The words that answer it besides a number: Accept's other spellings, and True/False
       for a boolean. Anything else said is not understood, and Voice Answer asks again. */
    var words = acc.also.concat(typeof acc.value === "boolean" ? ["true", "false"] : []);
    aloud("number", words, function (d) {
      var value = d.dont_know ? "" : typeof d.value === "number" ? String(d.value) : d.text;
      // A sentence that is no value is never checked (it would fail at once): the box stays
      // armed, for a key or the next spoken answer.
      var word = words.indexOf(squash(value)) >= 0;
      if (!d.dont_know && typeof d.value !== "number" && !word && !matches(value, acc)) return;
      input.value = value;
      check();
    });
    function check() {
      if (state.done) return;
      var text = String(input.value || "").trim(), right = text !== "" && matches(text, acc);
      state.typed = text;
      input.disabled = go.disabled = true;
      input.classList.add(right ? "lq-ok" : "lq-bad");
      finish(right, right ? "✓ Right" : (text ? "✗ " : "") + "The answer is " + acc.shown);
    }
    try { input.focus(); } catch (e) { /* some previews cannot focus */ }
  }
  /* Accept is {"value", "abs_tol" | "rel_tol", "also": [...]}; without it, the Answer field
     is the value. Tolerances read like Python's math.isclose (rel_tol 1e-9 by default). */
  function accept() {
    var a = L.json("accept") || {}, answer = L.raw("answer");
    var given = a.value !== undefined && a.value !== null;
    var value = scalar(given ? String(a.value) : answer);
    if (value === null) return null;
    return {
      value: value,
      abs: Number(a.abs_tol) || 0,
      rel: a.rel_tol !== undefined ? Number(a.rel_tol) || 0 : 1e-9,
      also: (Array.isArray(a.also) ? a.also : []).map(squash),
      shown: answer || String(a.value)
    };
  }
  /* One value as Python prints it: spaces dropped, Fraction(a, b) read as a/b, a/b,
     True/False, scientific notation; null when it is none of these. */
  function scalar(text) {
    var s = squash(text), fraction = /^fraction\(([^,]+),([^,]+)\)$/.exec(s);
    if (fraction) s = fraction[1] + "/" + fraction[2];
    if (s === "true" || s === "false") return s === "true";
    var parts = /^([^/]+)\/([^/]+)$/.exec(s);
    if (parts) {
      var a = number(parts[1]), b = number(parts[2]);
      return a === null || b === null || b === 0 ? null : a / b;
    }
    return number(s);
  }
  function number(s) {
    return /^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/.test(s) ? parseFloat(s) : null;
  }
  function squash(text) {
    return String(text).replace(/[\s ]+/g, "").toLowerCase();
  }
  function matches(text, acc) {
    if (acc.also.indexOf(squash(text)) >= 0) return true;
    var x = scalar(text), v = acc.value;
    if (x === null) return false;
    if (typeof x === "boolean" || typeof v === "boolean") return x === v;
    return Math.abs(x - v) <= Math.max(acc.rel * Math.max(Math.abs(x), Math.abs(v)), acc.abs);
  }
  L.accept = accept;
  L.matches = matches;

  /* order: tap the lines in order; all in place is right, anything else is wrong */
  function askOrder() {
    var lines = L.list("options").map(String), n = lines.length;
    if (n < 2) return problem("This card needs at least two lines in Options.");
    var shown = L.order(n, true), asCode = L.codeOptions(lines), tapped = [], rows = [];
    var box = L.el(root, "div", "lq-opts lq-order");
    state.order = shown;
    shown.forEach(function (idx, pos) {
      var b = L.el(box, "button", "lq-opt");
      b.type = "button";
      L.el(b, "span", "lq-n", String(pos + 1));
      L.optionText(L.el(b, "span", "lq-body"), lines[idx], asCode);
      rows[idx] = {button: b, place: L.el(b, "span", "lq-place")};
      b.addEventListener("click", function () { tap(idx); });
    });
    var row = controls("0 · I don't know", function () { done(true); });
    var reset = L.el(row, "button", "lq-btn", "Reset");
    reset.type = "button";
    reset.addEventListener("click", function () {
      if (state.done) return;
      tapped = [];
      paint();
    });
    how.textContent = "Tap the lines in order · keys 1–" + n + " · 0 = I don't know";
    digits(n, function (d) {
      if (d) tap(shown[d - 1]);
      else done(true);
    });
    aloud("order", shown.map(function (idx) { return lines[idx]; }), function (d) {
      if (d.dont_know) return done(true);
      tapped = [];
      d.sequence.forEach(function (pos) { tap(shown[pos]); });
    });
    function paint() {
      rows.forEach(function (r, idx) {
        var p = tapped.indexOf(idx);
        r.place.textContent = p >= 0 ? String(p + 1) : "";
        r.button.classList.toggle("lq-tapped", p >= 0);
      });
    }
    function tap(idx) {
      if (state.done || tapped.indexOf(idx) >= 0) return;
      tapped.push(idx);
      paint();
      if (tapped.length === n) done(false);
    }
    function done(gaveUp) {
      if (state.done) return;
      var inPlace = 0;
      rows.forEach(function (r, idx) {
        var p = gaveUp ? -1 : tapped.indexOf(idx);
        r.button.disabled = true;
        r.button.classList.add(gaveUp ? "lq-missed" : p === idx ? "lq-ok" : "lq-bad");
        if (p === idx) inPlace++;
        else r.place.textContent = (p >= 0 ? p + 1 + " → " : "→ ") + (idx + 1);
      });
      state.tapped = gaveUp ? null : tapped;
      state.inPlace = inPlace;
      var right = inPlace === n;
      finish(right, right ? "✓ Right order" : gaveUp ? "Each line shows its right place" :
        "✗ " + inPlace + " of " + n + " in place");
    }
  }

  if (grading === "typed") askTyped();
  else if (grading === "order") askOrder();
  else if (grading === "self") how.textContent = "Answer in your head or aloud, then flip";
  else askChoice();
})();
</script>
{{/QuizCard}}

```

```html back
{{#QuizCard}}
<div class="lq lq-back" id="lq-card">
  <div class="lq-top">
    {{#Track}}<span class="lq-chip">{{Track}}</span>{{/Track}}
    {{#Module}}<span class="lq-chip">{{Module}}</span>{{/Module}}
    {{#Seq}}<span class="lq-chip">{{Seq}}</span>{{/Seq}}
    <span class="lq-chip lq-fmt" id="lq-fmt"></span>
    <span class="lq-spacer"></span><span class="lq-chip lq-verify lq-hide" id="lq-verify">verify</span><span class="lq-chip lq-bar lq-hide" id="lq-bar"></span>
  </div>
  <div class="lq-prompt lq-small">{{Prompt}}</div>
  {{#Code}}<div class="lq-code lq-small">{{Code}}</div>{{/Code}}
  <div class="lq-result" id="lq-result"></div>
  <div class="lq-review" id="lq-review"></div>
  {{#Answer}}<div class="lq-model" id="lq-model">{{Answer}}</div>{{/Answer}}
  {{#FigureBack}}<div class="lq-fig">{{FigureBack}}</div>{{/FigureBack}}{{^FigureBack}}{{#FigureFront}}<div class="lq-fig">{{FigureFront}}</div>{{/FigureFront}}{{/FigureBack}}
  {{#Explanation}}<div class="lq-expl">{{Explanation}}</div>{{/Explanation}}
  <div class="lq-grade" id="lq-grade"></div>
  <div class="lq-meta">{{#Prereq}}<span>builds on {{Prereq}}</span>{{/Prereq}}{{#Source}}<span>{{Source}}</span>{{/Source}}{{#Verified}}<span>checked: {{Verified}}</span>{{/Verified}}<span class="lq-id">{{ID}}</span></div>
</div>
<div class="lq-data">
  <div id="lq-d-id">{{ID}}</div><div id="lq-d-format">{{Format}}</div><div id="lq-d-grading">{{Grading}}</div>
  <div id="lq-d-options">{{Options}}</div><div id="lq-d-answerkey">{{AnswerKey}}</div><div id="lq-d-why">{{OptionWhy}}</div>
  <div id="lq-d-answer">{{Answer}}</div><div id="lq-d-accept">{{Accept}}</div><div id="lq-d-tags">{{Tags}}</div>
</div>
<script>
/* Learning Quiz: the shared helpers. The same block opens the script of every side of both
   card templates, so a side shown alone (a preview, another app) still has them.
   Fields are read from the hidden lq-data block through textContent, so a JSON field written
   HTML-escaped decodes. Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.LQ = (function () {
  var FORMATS = {
    CQ: "Concept check", PM: "Predict the output", PT: "Predict the value",
    KC: "Code cloze", PO: "Put in order", SB: "Spot the bug", WE: "Worked example",
    FE: "Faded example", EW: "Explain why", CC: "Compare", DL: "Label the diagram",
    SC: "Scenario", NE: "Estimate"
  };
  /* The "What to do" box. TODO is each format's own thinking, done before you answer; ANSWER is
     how you give the answer, by the way the card asks for it ("check": a Self card with key
     points; "self": you grade it). A step written as a list reads, by what the template can
     tell: its first item when Omnia passes card info (Answer Grading, on, grades the card);
     its second when the card can report its score (pycmd) but has no card info, where Answer
     Grading may grade it or not (it is off); its third when
     the card cannot report (another app). */
  var GRADED = ["The card turns over and grades itself.",
    "The card turns over and, with Answer Grading on, grades itself; otherwise grade yourself " +
      "with the buttons.",
    "On the back, grade yourself with the buttons."];
  var TODO = {
    CQ: ["Recall the term or fact the question asks for, before you look at any answer."],
    PM: ["Read the code line by line.",
      "Predict the exact output in your head, before you look at the options."],
    PT: ["Trace the code, on paper if it helps, and work out the one value it gives."],
    KC: ["Read the code around the gap, and say the missing piece in your head first."],
    PO: ["Picture the whole procedure, first step to last, before you tap a line."],
    SB: ["Find the line that is wrong, and say why it fails."],
    WE: ["Read each step and the reason it is there.",
      "Answer the question at the top aloud, in your own words."],
    FE: ["Read the worked steps and their reasons.",
      "Work out the blank steps (?) yourself, before anything else."],
    EW: ["Say two or three points aloud: what happens, and why."],
    CC: ["Name the one point where the two differ, before you look at the options."],
    DL: ["Name the part marked \"?\" in the figure, before you look at the options."],
    SC: ["Decide what you would do here, and why, before you look at the options."],
    NE: ["Work it out roughly, on paper if it helps: round each number first."]
  };
  var ANSWER = {
    choice: ["Press the number of your answer; 0 = I don't know, never a guess.", GRADED],
    typed: ["Type one value and press Enter; an empty Enter = I don't know.", GRADED],
    order: ["Tap the lines in the order they run, or press their numbers; 0 = I don't know.",
      GRADED],
    self: ["Flip the card and compare with the answer.", "Grade yourself with the buttons."],
    check: ["Flip the card.", ["Untick each key point you missed: that is your grade.",
      "Untick each key point you missed: with Answer Grading on, that is your grade; otherwise " +
        "grade yourself with the buttons.",
      "Untick each key point you missed, then grade yourself with the buttons."]]
  };
  var STORE = "lq.last";
  var L = {FORMATS: FORMATS, onKey: null};

  L.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    parent.appendChild(node);
    return node;
  };
  /* A field's text; the editor's non-breaking spaces read as plain ones. */
  L.raw = function (name) {
    var node = document.getElementById("lq-d-" + name);
    return node ? node.textContent.replace(/ /g, " ").trim() : "";
  };
  /* A list field: a JSON array, or items separated by || in a note typed by hand. */
  L.list = function (name) {
    var text = L.raw(name);
    if (text.charAt(0) === "[") {
      try {
        var items = JSON.parse(text);
        if (Array.isArray(items)) return items;
      } catch (e) { /* not JSON: read it as a || list */ }
    }
    return text.split("||").map(function (s) { return s.trim(); }).filter(Boolean);
  };
  /* An object field (JSON), or null. */
  L.json = function (name) {
    try {
      var value = JSON.parse(L.raw(name));
      return value && typeof value === "object" && !Array.isArray(value) ? value : null;
    } catch (e) { return null; }
  };
  /* Plain text into parent, with `backticks` as code. */
  L.inline = function (parent, text) {
    String(text).split("`").forEach(function (part, i) {
      if (part) L.el(parent, i % 2 ? "code" : "span", "", part);
    });
    return parent;
  };
  /* An option or a line: kept exactly, in monospace (asCode), or text with `code` spans. */
  L.optionText = function (parent, text, asCode) {
    if (asCode) L.el(parent, "pre", "lq-pre", text);
    else L.inline(L.el(parent, "span", "lq-text"), text);
  };
  /* A card's options are all code when its format's options are code or output (PM, KC, PO),
     or when one of them spans lines (a multi-line repr). */
  L.codeOptions = function (items) {
    return /^(PM|KC|PO)$/.test(L.raw("format").toUpperCase()) ||
      items.some(function (s) { return s.indexOf("\n") >= 0; });
  };
  /* What a Quiz card asks for: the Grading field, else guessed from the fields. */
  L.grading = function () {
    var g = L.raw("grading").toLowerCase();
    if (/^(choice|typed|order|self)$/.test(g)) return g;
    return L.list("options").length ? "choice" : "typed";
  };
  /* The right option's place in the stored order (AnswerKey A, B, ...), or -1. */
  L.answerIndex = function (count) {
    var key = L.raw("answerkey").toUpperCase();
    var i = key.length === 1 ? key.charCodeAt(0) - 65 : -1;
    return i >= 0 && i < count ? i : -1;
  };
  /* What Omnia tells the template about the card on screen (window.omniaCard), or null
     (Omnia missing, a preview, another app). */
  L.mastery = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note. */
  L.key = function () {
    var m = L.mastery();
    return m ? "card:" + m.card_id : "note:" + L.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page),
     with sessionStorage for apps that load the back as a new page. */
  L.save = function (state) {
    window.__lqLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  L.load = function () {
    var key = L.key(), state = window.__lqLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* 0..n-1 shuffled with the seed card_id:reps: the same on a redraw, new at each review.
     Without Omnia's card info, the stored order; an order card (scramble) is still shuffled,
     seeded by the note, and never left in the right order. */
  L.order = function (n, scramble) {
    var idx = [], i;
    for (i = 0; i < n; i++) idx.push(i);
    var m = L.mastery();
    var seed = m ? m.card_id + ":" + (m.reps || 0) : scramble ? "note:" + L.raw("id") : "";
    if (!seed) return idx;
    var next = random(seed);
    for (i = n - 1; i > 0; i--) {
      var j = Math.floor(next() * (i + 1)), tmp = idx[i];
      idx[i] = idx[j];
      idx[j] = tmp;
    }
    if (scramble && n > 1 && idx.every(function (v, p) { return v === p; })) idx.push(idx.shift());
    return idx;
  };
  /* A seeded generator: the FNV-1a hash of the seed, then mulberry32. */
  function random(seed) {
    var a = 2166136261;
    for (var i = 0; i < seed.length; i++) a = Math.imul(a ^ seed.charCodeAt(i), 16777619);
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      var x = Math.imul(a ^ (a >>> 15), 1 | a);
      x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
      return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
    };
  }
  /* The chip row: the format's name, "verify" on a note tagged verify, and its hiring bar from a
     bar::hire or bar::strong-hire tag (the stronger when it has both). */
  L.chips = function () {
    var chip = document.getElementById("lq-fmt"), code = L.raw("format");
    if (chip) {
      chip.textContent = FORMATS[code.toUpperCase()] || code;
      if (!code) chip.classList.add("lq-hide");
    }
    var flag = document.getElementById("lq-verify");
    if (flag && /(^|\s)verify(\s|$)/i.test(L.raw("tags"))) flag.classList.remove("lq-hide");
    var bar = document.getElementById("lq-bar"), level = "";
    L.raw("tags").split(/\s+/).forEach(function (tag) {
      var m = /^bar::(strong-hire|hire)(?:::|$)/i.exec(tag);
      if (m && level !== "strong-hire") level = m[1].toLowerCase();
    });
    if (bar && level) {
      bar.textContent = level === "strong-hire" ? "Strong-hire bar" : "Hire bar";
      bar.classList.add("lq-bar-" + level);
      bar.classList.remove("lq-hide");
    }
  };
  /* Worked steps with their sub-goal labels; a blank step shows "?". */
  L.steps = function () {
    var box = document.getElementById("lq-steps");
    if (!box) return;
    L.list("steps").forEach(function (step) {
      var s = typeof step === "string" ? {text: step, blank: step === "?"} : step || {};
      var li = L.el(box, "li", s.blank ? "lq-step lq-blank" : "lq-step");
      if (s.label) L.el(li, "span", "lq-step-label", String(s.label));
      L.inline(L.el(li, "span", "lq-step-text"), s.blank ? "?" : String(s.text || ""));
    });
  };
  /* The "What to do" box for a card answered `way`: the format's steps, then how to answer.
     Its grading step is picked as ANSWER's comment says: by card info, else pycmd, else you.
     In full while the card is new or young (answered fewer than two times before, or no card
     info from Omnia); on a familiar card, folded to one line, its key step, that a click opens.
     The click keeps the focus where it was, so a typed card's input still has the keyboard. */
  L.todo = function (way) {
    var box = document.getElementById("lq-todo");
    if (!box) return;
    var m = L.mastery(), who = typeof pycmd !== "function" ? 2 : m ? 0 : 1;
    var think = TODO[L.raw("format").toUpperCase()] || [];
    var steps = think.concat(ANSWER[way] || []).map(function (s) {
      return typeof s === "string" ? s : s[who];
    });
    var fold = L.el(box, "details", "lq-todo-box"), head = L.el(fold, "summary", "lq-todo-head");
    head.addEventListener("mousedown", function (ev) { ev.preventDefault(); });
    L.el(head, "span", "lq-todo-label", "What to do");
    L.el(head, "span", "lq-todo-hint", think.length ? think[think.length - 1] : steps[0]);
    var list = L.el(fold, "ol", "lq-todo-steps");
    steps.forEach(function (s) { L.el(list, "li", "", s); });
    fold.open = !m || (m.reps || 0) < 2;
  };
  /* Keys for the widget in root: fn(key) returns true when it used the key. One listener for
     the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, so a key never reaches a card that is gone. */
  L.keys = function (root, fn) {
    L.onKey = fn ? {root: root, fn: fn} : null;
  };
  if (!window.__lqKeysBound) {
    window.__lqKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.LQ && window.LQ.onKey, tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (tag === "INPUT" || tag === "TEXTAREA") return;
      if (hook.fn(ev.key)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  return L;
})();
window.LQ.chips();
</script>
<script>
/* Quiz back: what you answered on the front, every option with its why, and who grades the
   card. */
(function () {
  var L = window.LQ, review = document.getElementById("lq-review");
  var result = document.getElementById("lq-result");
  if (!L || !review || !result) return;
  var EASE = ["", "Again", "Hard", "Good", "Easy"];
  var s = L.load(), grading = L.grading(), answered = !!(s && s.done);

  function say(text, cls) {
    result.textContent = text;
    result.className = "lq-result " + cls;
  }
  function line(text, why, asCode, cls, mark, number) {
    var row = L.el(review, "div", "lq-opt lq-static " + cls);
    L.el(row, "span", "lq-n", String(number));
    var body = L.el(row, "span", "lq-body");
    L.optionText(body, text, asCode);
    if (why) L.inline(L.el(body, "span", "lq-why"), why);
    if (mark) L.el(row, "span", "lq-mark", mark);
  }
  function choiceBack() {
    var options = L.list("options").map(String), why = L.list("why").map(String);
    var n = options.length, answer = L.answerIndex(n);
    var order = s && s.order && s.order.length === n ? s.order : L.order(n, false);
    var asCode = L.codeOptions(options);
    if (answered) {
      var at = order.indexOf(answer) + 1;
      if (s.picked < 0) say("You did not know · the answer is " + at, "lq-wrong");
      else say("You picked " + (order.indexOf(s.picked) + 1) +
        (s.right ? " · right" : " · the answer is " + at), s.right ? "lq-good" : "lq-wrong");
    }
    order.forEach(function (idx, pos) {
      var cls = idx === answer ? "lq-ok" : answered && s.picked === idx ? "lq-bad" : "lq-off";
      if (answered && s.picked === idx) cls += " lq-picked";
      line(options[idx], why[idx], asCode, cls, answer < 0 ? "" : idx === answer ? "✓" : "✗", pos + 1);
    });
  }
  function typedBack() {
    var acc = L.json("accept") || {}, given = acc.value !== undefined && acc.value !== null;
    var shown = L.raw("answer") || (given ? String(acc.value) : "");
    if (answered) {
      if (!s.typed) say("You did not know · the answer is " + shown, "lq-wrong");
      else say("You typed " + s.typed + (s.right ? " · right" : " · the answer is " + shown),
        s.right ? "lq-good" : "lq-wrong");
    }
    var box = L.el(review, "div", "lq-value");
    L.el(box, "span", "lq-value-main", shown);
    var rules = [];
    if (Number(acc.rel_tol) > 0) rules.push("within ±" + +(acc.rel_tol * 100).toPrecision(6) + "%");
    if (Number(acc.abs_tol) > 0) rules.push("within ±" + acc.abs_tol);
    if (Array.isArray(acc.also) && acc.also.length) rules.push("also " + acc.also.join(", "));
    if (rules.length) L.el(box, "span", "lq-value-rule", rules.join(" · "));
    var model = document.getElementById("lq-model");
    if (model) model.classList.add("lq-hide");
  }
  function orderBack() {
    var lines = L.list("options").map(String), why = L.list("why").map(String);
    var n = lines.length, tapped = answered && s.tapped ? s.tapped : null;
    var asCode = L.codeOptions(lines);
    if (answered) {
      say(s.right ? "Your order · right" : tapped ? "Your order: " + s.inPlace + " of " + n +
        " in place" : "You did not know the order", s.right ? "lq-good" : "lq-wrong");
    }
    L.el(review, "div", "lq-label", "The right order");
    lines.forEach(function (text, i) {
      var p = tapped ? tapped.indexOf(i) : -1;
      var cls = !tapped ? "lq-off" : p === i ? "lq-ok" : "lq-bad";
      line(text, why[i], asCode, cls, !tapped ? "" : p === i ? "✓" : "you: " + (p + 1), i + 1);
    });
  }

  if (grading === "typed") typedBack();
  else if (grading === "order") orderBack();
  else if (grading !== "self") choiceBack();
  if (!answered) say("Not answered: grade yourself", "lq-none");
  var note = document.getElementById("lq-grade");
  if (note && answered) {
    note.textContent = s.graded ? "Omnia grades this card " + EASE[s.graded] + " from your answer" :
      "Grade yourself with the buttons";
  }
})();
</script>
{{/QuizCard}}

```

### Self

```html front
{{#SelfCard}}
<div class="lq" id="lq-card">
  <div class="lq-top">
    {{#Track}}<span class="lq-chip">{{Track}}</span>{{/Track}}
    {{#Module}}<span class="lq-chip">{{Module}}</span>{{/Module}}
    {{#Seq}}<span class="lq-chip">{{Seq}}</span>{{/Seq}}
    <span class="lq-chip lq-fmt" id="lq-fmt"></span>
    <span class="lq-spacer"></span><span class="lq-chip lq-verify lq-hide" id="lq-verify">verify</span><span class="lq-chip lq-bar lq-hide" id="lq-bar"></span>
  </div>
  <div class="lq-prompt">{{Prompt}}</div>
  {{#Code}}<div class="lq-code">{{Code}}</div>{{/Code}}
  <div class="lq-todo" id="lq-todo"></div>
  {{#Steps}}<ol class="lq-steps" id="lq-steps"></ol>{{/Steps}}
  {{#FigureFront}}<div class="lq-fig">{{FigureFront}}</div>{{/FigureFront}}
  <div class="lq-foot"><span>Answer in your head or aloud, then flip.</span><span class="lq-id">{{ID}}</span></div>
</div>
<div class="lq-data">
  <div id="lq-d-id">{{ID}}</div><div id="lq-d-format">{{Format}}</div><div id="lq-d-steps">{{Steps}}</div>
  <div id="lq-d-checklist">{{#KeyPoints}}1{{/KeyPoints}}</div><div id="lq-d-tags">{{Tags}}</div>
</div>
<script>
/* Learning Quiz: the shared helpers. The same block opens the script of every side of both
   card templates, so a side shown alone (a preview, another app) still has them.
   Fields are read from the hidden lq-data block through textContent, so a JSON field written
   HTML-escaped decodes. Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.LQ = (function () {
  var FORMATS = {
    CQ: "Concept check", PM: "Predict the output", PT: "Predict the value",
    KC: "Code cloze", PO: "Put in order", SB: "Spot the bug", WE: "Worked example",
    FE: "Faded example", EW: "Explain why", CC: "Compare", DL: "Label the diagram",
    SC: "Scenario", NE: "Estimate"
  };
  /* The "What to do" box. TODO is each format's own thinking, done before you answer; ANSWER is
     how you give the answer, by the way the card asks for it ("check": a Self card with key
     points; "self": you grade it). A step written as a list reads, by what the template can
     tell: its first item when Omnia passes card info (Answer Grading, on, grades the card);
     its second when the card can report its score (pycmd) but has no card info, where Answer
     Grading may grade it or not (it is off); its third when
     the card cannot report (another app). */
  var GRADED = ["The card turns over and grades itself.",
    "The card turns over and, with Answer Grading on, grades itself; otherwise grade yourself " +
      "with the buttons.",
    "On the back, grade yourself with the buttons."];
  var TODO = {
    CQ: ["Recall the term or fact the question asks for, before you look at any answer."],
    PM: ["Read the code line by line.",
      "Predict the exact output in your head, before you look at the options."],
    PT: ["Trace the code, on paper if it helps, and work out the one value it gives."],
    KC: ["Read the code around the gap, and say the missing piece in your head first."],
    PO: ["Picture the whole procedure, first step to last, before you tap a line."],
    SB: ["Find the line that is wrong, and say why it fails."],
    WE: ["Read each step and the reason it is there.",
      "Answer the question at the top aloud, in your own words."],
    FE: ["Read the worked steps and their reasons.",
      "Work out the blank steps (?) yourself, before anything else."],
    EW: ["Say two or three points aloud: what happens, and why."],
    CC: ["Name the one point where the two differ, before you look at the options."],
    DL: ["Name the part marked \"?\" in the figure, before you look at the options."],
    SC: ["Decide what you would do here, and why, before you look at the options."],
    NE: ["Work it out roughly, on paper if it helps: round each number first."]
  };
  var ANSWER = {
    choice: ["Press the number of your answer; 0 = I don't know, never a guess.", GRADED],
    typed: ["Type one value and press Enter; an empty Enter = I don't know.", GRADED],
    order: ["Tap the lines in the order they run, or press their numbers; 0 = I don't know.",
      GRADED],
    self: ["Flip the card and compare with the answer.", "Grade yourself with the buttons."],
    check: ["Flip the card.", ["Untick each key point you missed: that is your grade.",
      "Untick each key point you missed: with Answer Grading on, that is your grade; otherwise " +
        "grade yourself with the buttons.",
      "Untick each key point you missed, then grade yourself with the buttons."]]
  };
  var STORE = "lq.last";
  var L = {FORMATS: FORMATS, onKey: null};

  L.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    parent.appendChild(node);
    return node;
  };
  /* A field's text; the editor's non-breaking spaces read as plain ones. */
  L.raw = function (name) {
    var node = document.getElementById("lq-d-" + name);
    return node ? node.textContent.replace(/ /g, " ").trim() : "";
  };
  /* A list field: a JSON array, or items separated by || in a note typed by hand. */
  L.list = function (name) {
    var text = L.raw(name);
    if (text.charAt(0) === "[") {
      try {
        var items = JSON.parse(text);
        if (Array.isArray(items)) return items;
      } catch (e) { /* not JSON: read it as a || list */ }
    }
    return text.split("||").map(function (s) { return s.trim(); }).filter(Boolean);
  };
  /* An object field (JSON), or null. */
  L.json = function (name) {
    try {
      var value = JSON.parse(L.raw(name));
      return value && typeof value === "object" && !Array.isArray(value) ? value : null;
    } catch (e) { return null; }
  };
  /* Plain text into parent, with `backticks` as code. */
  L.inline = function (parent, text) {
    String(text).split("`").forEach(function (part, i) {
      if (part) L.el(parent, i % 2 ? "code" : "span", "", part);
    });
    return parent;
  };
  /* An option or a line: kept exactly, in monospace (asCode), or text with `code` spans. */
  L.optionText = function (parent, text, asCode) {
    if (asCode) L.el(parent, "pre", "lq-pre", text);
    else L.inline(L.el(parent, "span", "lq-text"), text);
  };
  /* A card's options are all code when its format's options are code or output (PM, KC, PO),
     or when one of them spans lines (a multi-line repr). */
  L.codeOptions = function (items) {
    return /^(PM|KC|PO)$/.test(L.raw("format").toUpperCase()) ||
      items.some(function (s) { return s.indexOf("\n") >= 0; });
  };
  /* What a Quiz card asks for: the Grading field, else guessed from the fields. */
  L.grading = function () {
    var g = L.raw("grading").toLowerCase();
    if (/^(choice|typed|order|self)$/.test(g)) return g;
    return L.list("options").length ? "choice" : "typed";
  };
  /* The right option's place in the stored order (AnswerKey A, B, ...), or -1. */
  L.answerIndex = function (count) {
    var key = L.raw("answerkey").toUpperCase();
    var i = key.length === 1 ? key.charCodeAt(0) - 65 : -1;
    return i >= 0 && i < count ? i : -1;
  };
  /* What Omnia tells the template about the card on screen (window.omniaCard), or null
     (Omnia missing, a preview, another app). */
  L.mastery = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note. */
  L.key = function () {
    var m = L.mastery();
    return m ? "card:" + m.card_id : "note:" + L.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page),
     with sessionStorage for apps that load the back as a new page. */
  L.save = function (state) {
    window.__lqLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  L.load = function () {
    var key = L.key(), state = window.__lqLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* 0..n-1 shuffled with the seed card_id:reps: the same on a redraw, new at each review.
     Without Omnia's card info, the stored order; an order card (scramble) is still shuffled,
     seeded by the note, and never left in the right order. */
  L.order = function (n, scramble) {
    var idx = [], i;
    for (i = 0; i < n; i++) idx.push(i);
    var m = L.mastery();
    var seed = m ? m.card_id + ":" + (m.reps || 0) : scramble ? "note:" + L.raw("id") : "";
    if (!seed) return idx;
    var next = random(seed);
    for (i = n - 1; i > 0; i--) {
      var j = Math.floor(next() * (i + 1)), tmp = idx[i];
      idx[i] = idx[j];
      idx[j] = tmp;
    }
    if (scramble && n > 1 && idx.every(function (v, p) { return v === p; })) idx.push(idx.shift());
    return idx;
  };
  /* A seeded generator: the FNV-1a hash of the seed, then mulberry32. */
  function random(seed) {
    var a = 2166136261;
    for (var i = 0; i < seed.length; i++) a = Math.imul(a ^ seed.charCodeAt(i), 16777619);
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      var x = Math.imul(a ^ (a >>> 15), 1 | a);
      x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
      return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
    };
  }
  /* The chip row: the format's name, "verify" on a note tagged verify, and its hiring bar from a
     bar::hire or bar::strong-hire tag (the stronger when it has both). */
  L.chips = function () {
    var chip = document.getElementById("lq-fmt"), code = L.raw("format");
    if (chip) {
      chip.textContent = FORMATS[code.toUpperCase()] || code;
      if (!code) chip.classList.add("lq-hide");
    }
    var flag = document.getElementById("lq-verify");
    if (flag && /(^|\s)verify(\s|$)/i.test(L.raw("tags"))) flag.classList.remove("lq-hide");
    var bar = document.getElementById("lq-bar"), level = "";
    L.raw("tags").split(/\s+/).forEach(function (tag) {
      var m = /^bar::(strong-hire|hire)(?:::|$)/i.exec(tag);
      if (m && level !== "strong-hire") level = m[1].toLowerCase();
    });
    if (bar && level) {
      bar.textContent = level === "strong-hire" ? "Strong-hire bar" : "Hire bar";
      bar.classList.add("lq-bar-" + level);
      bar.classList.remove("lq-hide");
    }
  };
  /* Worked steps with their sub-goal labels; a blank step shows "?". */
  L.steps = function () {
    var box = document.getElementById("lq-steps");
    if (!box) return;
    L.list("steps").forEach(function (step) {
      var s = typeof step === "string" ? {text: step, blank: step === "?"} : step || {};
      var li = L.el(box, "li", s.blank ? "lq-step lq-blank" : "lq-step");
      if (s.label) L.el(li, "span", "lq-step-label", String(s.label));
      L.inline(L.el(li, "span", "lq-step-text"), s.blank ? "?" : String(s.text || ""));
    });
  };
  /* The "What to do" box for a card answered `way`: the format's steps, then how to answer.
     Its grading step is picked as ANSWER's comment says: by card info, else pycmd, else you.
     In full while the card is new or young (answered fewer than two times before, or no card
     info from Omnia); on a familiar card, folded to one line, its key step, that a click opens.
     The click keeps the focus where it was, so a typed card's input still has the keyboard. */
  L.todo = function (way) {
    var box = document.getElementById("lq-todo");
    if (!box) return;
    var m = L.mastery(), who = typeof pycmd !== "function" ? 2 : m ? 0 : 1;
    var think = TODO[L.raw("format").toUpperCase()] || [];
    var steps = think.concat(ANSWER[way] || []).map(function (s) {
      return typeof s === "string" ? s : s[who];
    });
    var fold = L.el(box, "details", "lq-todo-box"), head = L.el(fold, "summary", "lq-todo-head");
    head.addEventListener("mousedown", function (ev) { ev.preventDefault(); });
    L.el(head, "span", "lq-todo-label", "What to do");
    L.el(head, "span", "lq-todo-hint", think.length ? think[think.length - 1] : steps[0]);
    var list = L.el(fold, "ol", "lq-todo-steps");
    steps.forEach(function (s) { L.el(list, "li", "", s); });
    fold.open = !m || (m.reps || 0) < 2;
  };
  /* Keys for the widget in root: fn(key) returns true when it used the key. One listener for
     the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, so a key never reaches a card that is gone. */
  L.keys = function (root, fn) {
    L.onKey = fn ? {root: root, fn: fn} : null;
  };
  if (!window.__lqKeysBound) {
    window.__lqKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.LQ && window.LQ.onKey, tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (tag === "INPUT" || tag === "TEXTAREA") return;
      if (hook.fn(ev.key)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  return L;
})();
window.LQ.chips();
</script>
<script>
/* Self front: the worked steps, what to do, and when the question was shown (the back
   reports how long recalling it took). Only a note with key points has a checklist on the back;
   the front sees whether it has some, never the points themselves. */
(function () {
  var L = window.LQ;
  if (!L) return;
  L.steps();
  L.todo(L.raw("checklist") ? "check" : "self");
  L.save({key: L.key(), shownAt: Date.now()});
})();
</script>
{{/SelfCard}}

```

```html back
{{#SelfCard}}
<div class="lq lq-back" id="lq-card">
  <div class="lq-top">
    {{#Track}}<span class="lq-chip">{{Track}}</span>{{/Track}}
    {{#Module}}<span class="lq-chip">{{Module}}</span>{{/Module}}
    {{#Seq}}<span class="lq-chip">{{Seq}}</span>{{/Seq}}
    <span class="lq-chip lq-fmt" id="lq-fmt"></span>
    <span class="lq-spacer"></span><span class="lq-chip lq-verify lq-hide" id="lq-verify">verify</span><span class="lq-chip lq-bar lq-hide" id="lq-bar"></span>
  </div>
  <div class="lq-prompt lq-small">{{Prompt}}</div>
  {{#Code}}<div class="lq-code lq-small">{{Code}}</div>{{/Code}}
  {{#Answer}}<div class="lq-label">Model answer</div><div class="lq-model">{{Answer}}</div>{{/Answer}}
  {{#KeyPoints}}<div class="lq-label">Key points</div><div class="lq-check" id="lq-check"></div><div class="lq-hint" id="lq-check-note"></div>{{/KeyPoints}}
  {{#FigureBack}}<div class="lq-fig">{{FigureBack}}</div>{{/FigureBack}}{{^FigureBack}}{{#FigureFront}}<div class="lq-fig">{{FigureFront}}</div>{{/FigureFront}}{{/FigureBack}}
  {{#Explanation}}<div class="lq-expl">{{Explanation}}</div>{{/Explanation}}
  <div class="lq-meta">{{#Prereq}}<span>builds on {{Prereq}}</span>{{/Prereq}}{{#Source}}<span>{{Source}}</span>{{/Source}}{{#Verified}}<span>checked: {{Verified}}</span>{{/Verified}}<span class="lq-id">{{ID}}</span></div>
</div>
<div class="lq-data">
  <div id="lq-d-id">{{ID}}</div><div id="lq-d-format">{{Format}}</div><div id="lq-d-keypoints">{{KeyPoints}}</div>
  <div id="lq-d-tags">{{Tags}}</div>
</div>
<script>
/* Learning Quiz: the shared helpers. The same block opens the script of every side of both
   card templates, so a side shown alone (a preview, another app) still has them.
   Fields are read from the hidden lq-data block through textContent, so a JSON field written
   HTML-escaped decodes. Never write a field reference inside a script: Anki fills it in, even
   inside a comment. */
window.LQ = (function () {
  var FORMATS = {
    CQ: "Concept check", PM: "Predict the output", PT: "Predict the value",
    KC: "Code cloze", PO: "Put in order", SB: "Spot the bug", WE: "Worked example",
    FE: "Faded example", EW: "Explain why", CC: "Compare", DL: "Label the diagram",
    SC: "Scenario", NE: "Estimate"
  };
  /* The "What to do" box. TODO is each format's own thinking, done before you answer; ANSWER is
     how you give the answer, by the way the card asks for it ("check": a Self card with key
     points; "self": you grade it). A step written as a list reads, by what the template can
     tell: its first item when Omnia passes card info (Answer Grading, on, grades the card);
     its second when the card can report its score (pycmd) but has no card info, where Answer
     Grading may grade it or not (it is off); its third when
     the card cannot report (another app). */
  var GRADED = ["The card turns over and grades itself.",
    "The card turns over and, with Answer Grading on, grades itself; otherwise grade yourself " +
      "with the buttons.",
    "On the back, grade yourself with the buttons."];
  var TODO = {
    CQ: ["Recall the term or fact the question asks for, before you look at any answer."],
    PM: ["Read the code line by line.",
      "Predict the exact output in your head, before you look at the options."],
    PT: ["Trace the code, on paper if it helps, and work out the one value it gives."],
    KC: ["Read the code around the gap, and say the missing piece in your head first."],
    PO: ["Picture the whole procedure, first step to last, before you tap a line."],
    SB: ["Find the line that is wrong, and say why it fails."],
    WE: ["Read each step and the reason it is there.",
      "Answer the question at the top aloud, in your own words."],
    FE: ["Read the worked steps and their reasons.",
      "Work out the blank steps (?) yourself, before anything else."],
    EW: ["Say two or three points aloud: what happens, and why."],
    CC: ["Name the one point where the two differ, before you look at the options."],
    DL: ["Name the part marked \"?\" in the figure, before you look at the options."],
    SC: ["Decide what you would do here, and why, before you look at the options."],
    NE: ["Work it out roughly, on paper if it helps: round each number first."]
  };
  var ANSWER = {
    choice: ["Press the number of your answer; 0 = I don't know, never a guess.", GRADED],
    typed: ["Type one value and press Enter; an empty Enter = I don't know.", GRADED],
    order: ["Tap the lines in the order they run, or press their numbers; 0 = I don't know.",
      GRADED],
    self: ["Flip the card and compare with the answer.", "Grade yourself with the buttons."],
    check: ["Flip the card.", ["Untick each key point you missed: that is your grade.",
      "Untick each key point you missed: with Answer Grading on, that is your grade; otherwise " +
        "grade yourself with the buttons.",
      "Untick each key point you missed, then grade yourself with the buttons."]]
  };
  var STORE = "lq.last";
  var L = {FORMATS: FORMATS, onKey: null};

  L.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    parent.appendChild(node);
    return node;
  };
  /* A field's text; the editor's non-breaking spaces read as plain ones. */
  L.raw = function (name) {
    var node = document.getElementById("lq-d-" + name);
    return node ? node.textContent.replace(/ /g, " ").trim() : "";
  };
  /* A list field: a JSON array, or items separated by || in a note typed by hand. */
  L.list = function (name) {
    var text = L.raw(name);
    if (text.charAt(0) === "[") {
      try {
        var items = JSON.parse(text);
        if (Array.isArray(items)) return items;
      } catch (e) { /* not JSON: read it as a || list */ }
    }
    return text.split("||").map(function (s) { return s.trim(); }).filter(Boolean);
  };
  /* An object field (JSON), or null. */
  L.json = function (name) {
    try {
      var value = JSON.parse(L.raw(name));
      return value && typeof value === "object" && !Array.isArray(value) ? value : null;
    } catch (e) { return null; }
  };
  /* Plain text into parent, with `backticks` as code. */
  L.inline = function (parent, text) {
    String(text).split("`").forEach(function (part, i) {
      if (part) L.el(parent, i % 2 ? "code" : "span", "", part);
    });
    return parent;
  };
  /* An option or a line: kept exactly, in monospace (asCode), or text with `code` spans. */
  L.optionText = function (parent, text, asCode) {
    if (asCode) L.el(parent, "pre", "lq-pre", text);
    else L.inline(L.el(parent, "span", "lq-text"), text);
  };
  /* A card's options are all code when its format's options are code or output (PM, KC, PO),
     or when one of them spans lines (a multi-line repr). */
  L.codeOptions = function (items) {
    return /^(PM|KC|PO)$/.test(L.raw("format").toUpperCase()) ||
      items.some(function (s) { return s.indexOf("\n") >= 0; });
  };
  /* What a Quiz card asks for: the Grading field, else guessed from the fields. */
  L.grading = function () {
    var g = L.raw("grading").toLowerCase();
    if (/^(choice|typed|order|self)$/.test(g)) return g;
    return L.list("options").length ? "choice" : "typed";
  };
  /* The right option's place in the stored order (AnswerKey A, B, ...), or -1. */
  L.answerIndex = function (count) {
    var key = L.raw("answerkey").toUpperCase();
    var i = key.length === 1 ? key.charCodeAt(0) - 65 : -1;
    return i >= 0 && i < count ? i : -1;
  };
  /* What Omnia tells the template about the card on screen (window.omniaCard), or null
     (Omnia missing, a preview, another app). */
  L.mastery = function () {
    var m = window.omniaCard;
    return m && m.card_id ? m : null;
  };
  /* Whose attempt it is: the card on screen, else the note. */
  L.key = function () {
    var m = L.mastery();
    return m ? "card:" + m.card_id : "note:" + L.raw("id");
  };
  /* The attempt goes from front to back in a window global (the reviewer keeps its page),
     with sessionStorage for apps that load the back as a new page. */
  L.save = function (state) {
    window.__lqLast = state;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
  };
  L.load = function () {
    var key = L.key(), state = window.__lqLast;
    if (!state || state.key !== key) {
      try { state = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { state = null; }
    }
    return state && state.key === key ? state : null;
  };
  /* 0..n-1 shuffled with the seed card_id:reps: the same on a redraw, new at each review.
     Without Omnia's card info, the stored order; an order card (scramble) is still shuffled,
     seeded by the note, and never left in the right order. */
  L.order = function (n, scramble) {
    var idx = [], i;
    for (i = 0; i < n; i++) idx.push(i);
    var m = L.mastery();
    var seed = m ? m.card_id + ":" + (m.reps || 0) : scramble ? "note:" + L.raw("id") : "";
    if (!seed) return idx;
    var next = random(seed);
    for (i = n - 1; i > 0; i--) {
      var j = Math.floor(next() * (i + 1)), tmp = idx[i];
      idx[i] = idx[j];
      idx[j] = tmp;
    }
    if (scramble && n > 1 && idx.every(function (v, p) { return v === p; })) idx.push(idx.shift());
    return idx;
  };
  /* A seeded generator: the FNV-1a hash of the seed, then mulberry32. */
  function random(seed) {
    var a = 2166136261;
    for (var i = 0; i < seed.length; i++) a = Math.imul(a ^ seed.charCodeAt(i), 16777619);
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      var x = Math.imul(a ^ (a >>> 15), 1 | a);
      x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
      return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
    };
  }
  /* The chip row: the format's name, "verify" on a note tagged verify, and its hiring bar from a
     bar::hire or bar::strong-hire tag (the stronger when it has both). */
  L.chips = function () {
    var chip = document.getElementById("lq-fmt"), code = L.raw("format");
    if (chip) {
      chip.textContent = FORMATS[code.toUpperCase()] || code;
      if (!code) chip.classList.add("lq-hide");
    }
    var flag = document.getElementById("lq-verify");
    if (flag && /(^|\s)verify(\s|$)/i.test(L.raw("tags"))) flag.classList.remove("lq-hide");
    var bar = document.getElementById("lq-bar"), level = "";
    L.raw("tags").split(/\s+/).forEach(function (tag) {
      var m = /^bar::(strong-hire|hire)(?:::|$)/i.exec(tag);
      if (m && level !== "strong-hire") level = m[1].toLowerCase();
    });
    if (bar && level) {
      bar.textContent = level === "strong-hire" ? "Strong-hire bar" : "Hire bar";
      bar.classList.add("lq-bar-" + level);
      bar.classList.remove("lq-hide");
    }
  };
  /* Worked steps with their sub-goal labels; a blank step shows "?". */
  L.steps = function () {
    var box = document.getElementById("lq-steps");
    if (!box) return;
    L.list("steps").forEach(function (step) {
      var s = typeof step === "string" ? {text: step, blank: step === "?"} : step || {};
      var li = L.el(box, "li", s.blank ? "lq-step lq-blank" : "lq-step");
      if (s.label) L.el(li, "span", "lq-step-label", String(s.label));
      L.inline(L.el(li, "span", "lq-step-text"), s.blank ? "?" : String(s.text || ""));
    });
  };
  /* The "What to do" box for a card answered `way`: the format's steps, then how to answer.
     Its grading step is picked as ANSWER's comment says: by card info, else pycmd, else you.
     In full while the card is new or young (answered fewer than two times before, or no card
     info from Omnia); on a familiar card, folded to one line, its key step, that a click opens.
     The click keeps the focus where it was, so a typed card's input still has the keyboard. */
  L.todo = function (way) {
    var box = document.getElementById("lq-todo");
    if (!box) return;
    var m = L.mastery(), who = typeof pycmd !== "function" ? 2 : m ? 0 : 1;
    var think = TODO[L.raw("format").toUpperCase()] || [];
    var steps = think.concat(ANSWER[way] || []).map(function (s) {
      return typeof s === "string" ? s : s[who];
    });
    var fold = L.el(box, "details", "lq-todo-box"), head = L.el(fold, "summary", "lq-todo-head");
    head.addEventListener("mousedown", function (ev) { ev.preventDefault(); });
    L.el(head, "span", "lq-todo-label", "What to do");
    L.el(head, "span", "lq-todo-hint", think.length ? think[think.length - 1] : steps[0]);
    var list = L.el(fold, "ol", "lq-todo-steps");
    steps.forEach(function (s) { L.el(list, "li", "", s); });
    fold.open = !m || (m.reps || 0) < 2;
  };
  /* Keys for the widget in root: fn(key) returns true when it used the key. One listener for
     the page's whole life (the reviewer keeps its page from card to card); it answers only
     while root is on screen, so a key never reaches a card that is gone. */
  L.keys = function (root, fn) {
    L.onKey = fn ? {root: root, fn: fn} : null;
  };
  if (!window.__lqKeysBound) {
    window.__lqKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var hook = window.LQ && window.LQ.onKey, tag = ev.target && ev.target.tagName;
      if (!hook || !hook.root.isConnected || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (tag === "INPUT" || tag === "TEXTAREA") return;
      if (hook.fn(ev.key)) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
  }
  return L;
})();
window.LQ.chips();
</script>
<script>
/* Self back: the key-point checklist. Every point starts ticked; the first touch starts
   reporting ticked/total to Omnia (its answer events) on every change, in the bridge's JSON form.
   Left untouched, the button you press grades the card. */
(function () {
  var L = window.LQ, box = document.getElementById("lq-check");
  var note = document.getElementById("lq-check-note");
  if (!L || !box || !note) return;
  var EASE = ["", "Again", "Hard", "Good", "Easy"];
  var points = L.list("keypoints").map(String), shown = L.load(), live = typeof pycmd === "function";
  var recallMs = shown && shown.shownAt ? Math.max(0, Date.now() - shown.shownAt) : 0;
  var ticked = points.map(function () { return true; }), touched = false, graded = 0;

  function count() {
    return ticked.filter(Boolean).length;
  }
  function report() {
    if (!live) return;
    var m = L.mastery(), data = {correct: count(), total: points.length, elapsed_ms: recallMs};
    if (m) data.card_id = m.card_id;
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "answer", op: "quiz", data: data}), function (reply) {
        graded = reply && reply.ok ? reply.ease || 0 : 0;
        paint();
      });
    } catch (e) { /* the buttons then grade the card */ }
  }
  function paint() {
    var tally = count() + " of " + points.length + " recalled";
    note.textContent = !touched ? "All ticked: untick what you missed, or grade with the buttons" :
      graded ? tally + " · Omnia grades this card " + EASE[graded] : tally + " · grade yourself with the buttons";
  }
  points.forEach(function (text, i) {
    var b = L.el(box, "button", "lq-point lq-on"), mark = L.el(b, "span", "lq-tick", "✓");
    b.type = "button";
    L.inline(L.el(b, "span", "lq-point-text"), text);
    b.addEventListener("click", function () {
      ticked[i] = !ticked[i];
      b.classList.toggle("lq-on", ticked[i]);
      mark.textContent = ticked[i] ? "✓" : "✗";
      touched = true;
      paint();
      report();
    });
  });
  paint();
})();
</script>
{{/SelfCard}}

```

## Styling

```css
/* Learning Quiz: light and night mode (Anki's .nightMode / .night_mode), phone widths, and the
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

```
