# IELTS Speaking

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "ielts-speaking",
  "title": "IELTS Speaking",
  "summary": "IELTS Speaking in one note type. A question note makes cards that open one after another: Ask (the examiner asks; you answer aloud in your own words, using the answer's key phrases), Shadow (say a model answer after it, part by part) and, for a Part 2 card, Talk (a minute to prepare, then two minutes on the test's clock). An exam note makes one Exam card: a whole test, Part 1, Part 2 and Part 3, in the examiner's voice, then you rate yourself on the four criteria. Smart Notes makes the audio. No notes are included: add your own. Not affiliated with or endorsed by the IELTS partners.",
  "summaries": {
    "vi": "IELTS Speaking trong một note type. Một note câu hỏi tạo các thẻ lần lượt mở ra: Ask (giám khảo hỏi; bạn trả lời thành tiếng bằng lời của mình, dùng các cụm từ khóa của câu trả lời), Shadow (nói theo một câu trả lời mẫu, từng phần một) và, với thẻ đề Part 2, Talk (một phút chuẩn bị, rồi nói hai phút theo đồng hồ của bài thi). Một note bài thi tạo một thẻ Exam: cả một bài thi, Part 1, Part 2 và Part 3, bằng giọng giám khảo, rồi bạn tự chấm mình theo bốn tiêu chí. Smart Notes tạo audio. Mẫu không kèm note nào: hãy thêm note của bạn. Không liên kết với, cũng không được các đối tác IELTS chứng thực."
  },
  "version": "1.2.2",
  "quick_asks": [
    {
      "id": "say_it_better",
      "name": {
        "en": "Other ways to say it",
        "vi": "Cách nói khác"
      },
      "text": "The IELTS Speaking question is “{{Prompt}}”. A model answer: {{Answer}}. Useful phrases in it: {{KeyPhrases}}. Pick the three most useful. For each, give a bullet with two other ways a native speaker says it, when they would choose each, and one short example on another topic. Prefer what people really say to rare words. Keep it short.",
      "cards": [
        "Ask",
        "Talk",
        "Shadow"
      ]
    },
    {
      "id": "say_more",
      "name": {
        "en": "How to say more",
        "vi": "Nói dài hơn thế nào"
      },
      "text": "I answer this IELTS Speaking question too briefly: “{{Prompt}}” (Part {{Part}}). The points to cover: {{Bullets}}. An idea I can use: {{Idea}}. Show me how to make the answer longer without padding: three bullets, each one way to go further (a reason, an example from life, a contrast with the past) with one example sentence I could say here. End with a phrase that gives me a moment to think. Do not write a whole answer.",
      "cards": [
        "Ask",
        "Talk"
      ]
    },
    {
      "id": "stress",
      "name": {
        "en": "Stress and rhythm",
        "vi": "Trọng âm và nhịp"
      },
      "text": "I am repeating this answer aloud for IELTS Speaking: {{Answer}}. Take its two sentences that are hardest to say well. For each, write it with the stressed words in bold and a slash where a speaker pauses, then say which words a native speaker joins or makes weak. End with the one sound in this answer to be most careful with. Keep it short.",
      "cards": [
        "Shadow"
      ]
    },
    {
      "id": "examiner",
      "name": {
        "en": "Be the examiner",
        "vi": "Đóng vai giám khảo"
      },
      "text": "I am practising IELTS Speaking; ask me questions the way an examiner does. The question was “{{Prompt}}” (topic: {{Topic}}). Follow-up questions you can start from: {{FollowUps}}. Ask me one new follow-up question and nothing else. When I reply, say in two or three short bullets what was good, what one change would help most, and how a native speaker would say that part; then ask the next question.",
      "cards": [
        "Ask",
        "Talk"
      ],
      "remember": false
    }
  ],
  "changes": [
    {
      "version": "1.2.2",
      "en": [
        "The audio tool it shares with IELTS Listening now reads a lesson's narrator too; Speaking's own cards and audio stay the same."
      ],
      "vi": [
        "Công cụ tạo audio dùng chung với IELTS Listening giờ đọc cả lời người dẫn của bài học; thẻ và audio của Speaking vẫn như cũ."
      ]
    },
    {
      "version": "1.2.1",
      "en": [
        "The audio tool it shares with IELTS Listening can now voice a whole lesson; Speaking's own cards and audio stay the same."
      ],
      "vi": [
        "Công cụ tạo audio dùng chung với IELTS Listening giờ đọc được trọn một bài học; thẻ và audio của Speaking vẫn như cũ."
      ]
    },
    {
      "version": "1.2.0",
      "en": [
        "Four quick asks for the Assistant's panel: press 💬 while reviewing for other ways to say it, ways to say more, the stress and rhythm of an answer, or an examiner who asks you follow-up questions.",
        "They are yours to edit or delete in the Assistant, under Quick asks; an update never brings one back."
      ],
      "vi": [
        "Bốn câu hỏi nhanh cho bảng của Trợ lý: nhấn 💬 khi đang ôn để xem cách nói khác, cách nói dài hơn, trọng âm và nhịp của câu trả lời, hoặc để Trợ lý đóng vai giám khảo hỏi thêm bạn.",
        "Bạn sửa hay xóa chúng tùy ý trong Trợ lý, mục Câu hỏi nhanh; bản cập nhật không thêm lại câu đã xóa."
      ]
    },
    {
      "version": "1.1.0",
      "en": [
        "The Exam card's back can estimate your band with AI, for all but Pronunciation: a band for each criterion, why, and up to three things to fix. Rate yourself, then press Estimate my band.",
        "It needs Voice Answer on: the microphone opens for each answer of the test, and Voice Answer's speech model writes it down.",
        "It is an estimate, not an official score, and never grades the card. Switch it off, or pick its model, under Note type features: Band Estimate."
      ],
      "vi": [
        "Mặt sau thẻ Exam có thể ước lượng band của bạn bằng AI, trừ Pronunciation: band cho từng tiêu chí, lý do, và tối đa ba điểm cần sửa. Hãy tự chấm, rồi bấm Ước lượng band.",
        "Cần bật Voice Answer: micro mở ở mỗi câu trả lời của bài thi, và model giọng nói của Voice Answer chép lại câu đó.",
        "Đó là ước lượng, không phải điểm chính thức, và không bao giờ chấm thẻ. Tắt nó, hoặc chọn model cho nó, ở Tính năng của note type: Band Estimate."
      ]
    },
    {
      "version": "1.0.3",
      "en": [
        "Internal rename; nothing to do."
      ],
      "vi": [
        "Đổi tên nội bộ; bạn không cần làm gì."
      ]
    },
    {
      "version": "1.0.2",
      "en": [
        "Smart Notes makes Answer audio only on notes with an Answer and Parts audio only on notes with Parts, so exam notes and questions without Parts are no longer tagged omnia::gen::blocked. A note tagged before loses the tag the next time you generate its audio."
      ],
      "vi": [
        "Smart Notes chỉ tạo Answer audio trên note có Answer và Parts audio trên note có Parts, nên note bài thi và các câu hỏi không có Parts không còn bị gắn tag omnia::gen::blocked. Note đã bị gắn tag trước đó sẽ được gỡ tag ở lần tới bạn tạo audio cho nó."
      ]
    },
    {
      "version": "1.0.1",
      "en": [
        "The Exam card's back now shows the model answers, folded under your ratings: each question of the test, then its band-8 answer with the key phrases marked and ▶ to hear it."
      ],
      "vi": [
        "Mặt sau của thẻ Exam giờ hiện các câu trả lời mẫu, gập lại bên dưới phần bạn tự chấm: từng câu hỏi của bài thi, rồi câu trả lời band 8 của nó với các cụm từ khóa được đánh dấu và ▶ để nghe."
      ]
    },
    {
      "version": "1.0.0",
      "en": [
        "First version: Ask, Shadow and Talk cards train an answer's key phrases, its rhythm and Part 2's two minutes, and an Exam card sits a whole test in the examiner's voice, then you rate yourself on the four criteria."
      ],
      "vi": [
        "Phiên bản đầu tiên: các thẻ Ask, Shadow và Talk luyện các cụm từ khóa của câu trả lời, nhịp nói của nó và hai phút của Part 2, còn thẻ Exam cho bạn làm cả một bài thi bằng giọng giám khảo, rồi tự chấm mình theo bốn tiêu chí."
      ]
    }
  ],
  "smart_notes": "smart_notes.json",
  "memory_stage": {
    "unlock_stability_days": 10,
    "unlock_retrievability": 0.85,
    "daily_unlock_cap": 10,
    "templates": {
      "Ask": {
        "answer_field": "KeyPhrases",
        "group_field": "Part",
        "distinct_field": "Topic",
        "cue_style": "fill_blanks"
      },
      "Shadow": {
        "unlocks_after": "Ask"
      },
      "Talk": {
        "unlocks_after": "Shadow"
      }
    }
  },
  "settings": {
    "answer_grading": {
      "cards": {
        "Ask": {
          "again_ease": "no",
          "fail_ease": "no",
          "pass_ease": "no",
          "high_ease": "no"
        },
        "Exam": {
          "choice_good_from": 0.95,
          "choice_hard_from": 0.79,
          "choice_slow_seconds": 0
        }
      }
    },
    "voice_answer": {
      "cards": {
        "Ask": {
          "answer_fields": "Answer",
          "key_phrases_field": "KeyPhrases",
          "mode": "auto",
          "grade_from_coverage": true,
          "say_verdict": true,
          "move_on_when_right": true
        },
        "Shadow": {
          "answer_fields": "Answer",
          "key_phrases_field": "",
          "mode": "auto",
          "grade_from_coverage": true,
          "say_verdict": true,
          "move_on_when_right": true
        },
        "Talk": {
          "answer_fields": "Answer",
          "key_phrases_field": "KeyPhrases",
          "mode": "manual",
          "grade_from_coverage": true,
          "say_verdict": true,
          "move_on_when_right": true
        }
      },
      "off": [
        ""
      ]
    },
    "auto_flip": {
      "cards": {
        "*": {
          "mode": "semi_auto"
        }
      },
      "off": [
        "Talk",
        "Exam"
      ]
    },
    "audio_speed": {
      "off": [
        "Exam"
      ]
    }
  },
  "recommended": [
    {
      "card": "Ask, Shadow, Talk",
      "feature": "Memory Stages",
      "setting": "On (set up by Install): Ask offers four sets of key phrases to pick the one that fits the question (the others from other questions of the same part, never the same topic), then the phrases with letters blanked, then nothing. Shadow opens after Ask, Talk after Shadow. For this note type: secure at 10 days and 85%, 10 notes unlocked a day",
      "why": "It asks Ask from the easiest form up and opens each question's next card once the one before is secure."
    },
    {
      "card": "Ask, Shadow",
      "feature": "Voice Answer",
      "setting": "On for Ask, Shadow and Talk (set up by Install): Ask and Talk check the key phrases (KeyPhrases), Shadow the model answer word by word; Grade spoken answers, Auto (hands-free) on Ask and Shadow, Say the verdict, Move on when it was right. Off for the Exam card",
      "why": "It hears your answer and grades it from the key phrases you used, so an answer in your own words is graded, not a recited one."
    },
    {
      "card": "Talk",
      "feature": "Voice Answer",
      "setting": "Manual on the Talk card (set up by Install): press 🎤 when you start talking and again when you stop",
      "why": "Hands-free listening would end your take during the silent minute you prepare; a manual take runs up to two minutes, Part 2's length."
    },
    {
      "card": "Ask, Shadow",
      "feature": "Step-through",
      "setting": "On (set up by Install): a Part 2 or Part 3 answer with Parts is asked, or shadowed, one part at a time",
      "why": "A long answer is easier to recall, and to grade, part by part."
    },
    {
      "card": "Ask, Talk, Exam",
      "feature": "Conversation View",
      "setting": "On (set up by Install): 💬 shows a Part 2 card with its Part 3 questions, a question with its follow-ups, and an Exam's questions; ▶ runs them aloud",
      "why": "You practise the discussion as the examiner leads it."
    },
    {
      "card": "Ask",
      "feature": "Answer Grading",
      "setting": "For the Ask card: every Typing band set to No (set up by Install); a pick is still graded",
      "why": "Voice Answer types what you said into the box and grades the key phrases in it; the box's letter-by-letter comparison never replaces that grade, whatever the grading order."
    },
    {
      "card": "Exam",
      "feature": "Answer Grading",
      "setting": "For the Exam card: Good from 95%, Hard from 79%, Slower than 0 (off)",
      "why": "Your bands on the four criteria give a mean: at your target band it is Good, half a band under it Hard, lower Again."
    },
    {
      "card": "Ask, Shadow",
      "feature": "Auto Flip",
      "setting": "Semi-auto: move on only (set up by Install); off for the Talk and Exam cards",
      "why": "You turn the card over yourself and it moves on from the answer; Talk asks a rounding-off question on its back and the Exam's bands need their time."
    },
    {
      "card": "Ask, Shadow, Talk",
      "feature": "Audio Speed",
      "setting": "On; off for the Exam card (set up by Install)",
      "why": "It slows the model while you learn it; the Exam speaks at the test's own speed."
    },
    {
      "card": "All cards",
      "feature": "Smart Notes",
      "setting": "Generate for this note type: Prompt audio (the examiner's voice; an Exam's questions one clip each), Answer audio and Parts audio (the model's voice)",
      "why": "The cards play their own audio; Smart Notes makes it with free Edge voices."
    },
    {
      "card": "All cards",
      "feature": "Overdue Guard",
      "setting": "On",
      "why": "After a long break it lowers a grade, unless it came from a trusted answer (spoken, or a quiz)."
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
      "setting": "FSRS on, desired retention 0.85; Ask, Shadow and Talk in IELTS::4 Speaking::1 Learning, the Exam in IELTS::4 Speaking::2 Exam",
      "why": "The IELTS bundle's Study Path opens an Exam once most of its section's Ask cards are secure."
    }
  ],
  "features": {
    "thread_view": {
      "default_on": true,
      "note_type": {
        "question_field": "Prompt",
        "answer_field": "Answer",
        "fallback_field": "Idea",
        "follow_ups_field": "FollowUps",
        "key_phrases_field": "KeyPhrases",
        "mock_field": "ExamCard",
        "rubric_field": "Rubric"
      }
    },
    "step_through": {
      "default_on": true,
      "note_type": {
        "parts_field": "Parts",
        "answer_field": "Parts",
        "key_phrases_field": "KeyPhrases"
      }
    },
    "band_estimate": {
      "default_on": true,
      "note_type": {
        "skill": "speaking"
      }
    }
  }
}
```

## Note type

```json note-type
{
  "name": "IELTS Speaking",
  "fields": [
    "ID",
    "Kind",
    "Part",
    "Topic",
    "Prompt",
    "Bullets",
    "Idea",
    "KeyPhrases",
    "Answer",
    "Parts",
    "RunCues",
    "FollowUps",
    "Prompt audio",
    "Answer audio",
    "Parts audio",
    "ExamCard",
    "Test",
    "Rubric",
    "VI",
    "Source",
    "Verified"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Ask

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    START_DELAY_MS: 300,    // the examiner's question plays this long after the card shows
    AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#Prompt}}
<div class="ie ie-speaking" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Speaking</span><span class="ie-chip ie-kind">{{#Part}}Part {{Part}}{{/Part}}{{^Part}}Ask{{/Part}}</span>{{#Topic}}<span class="ie-chip" id="ie-topic">{{Topic}}</span>{{/Topic}}
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}<span class="omnia-slot" data-omnia="thread_view"></span>
  </div>
  <div class="ie-label">The examiner asks</div>
  <div class="ie-question" id="ie-question">{{Prompt}}</div>
  {{#Bullets}}<div class="ie-cuecard"><div class="ie-label">You should say</div><ul class="ie-bullets" id="ie-bullets"></ul></div>{{/Bullets}}
  <div class="ie-row"><button type="button" class="ie-play" id="ie-play" data-aud="prompt">▶ Examiner</button><span class="ie-status">R asks it again</span></div>
  <div class="ie-steps ie-hide" id="ie-step" data-omnia-step="1"></div>
  <div class="ie-foot"><span id="ie-how">Answer aloud in your own words, then flip.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-bullets">{{Bullets}}</div><div id="ie-d-parts">{{Parts}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="prompt">{{Prompt audio}}</span><span data-aud="parts">{{Parts audio}}</span></div>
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
</script>
<script>
/* ielts-speaking:begin */
/* IELTS Speaking: what the Speaking cards share. Copy this block byte for byte into every side
   of every IELTS Speaking card template, right after the kit (ielts-kit), the audio player
   (ielts-audio) and, on the Exam, the shell (ielts-shell). Fields are read through the kit,
   from the side's hidden data block. A || field (Bullets, KeyPhrases, Parts, RunCues,
   FollowUps) is a list; an Exam's FollowUps labels each question with its part: P1: lines, one
   P2: <the card> · <a point> · <a point>, then P3: lines. */
window.IELTSSpeaking = (function () {
  var K = window.IELTSKit, P = {};
  var MARKS = {ok: "ie-s-ok", half: "ie-s-half", miss: "ie-s-miss"};

  /* The Topic chip in words: "morning-routine" reads "morning routine". */
  P.topic = function (chip) {
    if (chip) chip.textContent = String(chip.textContent).replace(/[-_]+/g, " ").trim();
  };
  /* items as the rows of the list el (each with the class cls); the rows. */
  P.list = function (el, items, cls) {
    if (!el) return [];
    el.textContent = "";
    return items.map(function (item) { return K.el(el, "li", cls || "", item); });
  };
  /* The phrases as chips in el. */
  P.chips = function (el, phrases) {
    if (!el) return;
    el.textContent = "";
    phrases.forEach(function (phrase) { K.el(el, "span", "ie-phrase", phrase); });
  };
  /* Part k's badge: 1 to 20 circled, then (21). */
  P.badge = function (k) {
    return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")";
  };
  /* A model answer in el: texts are its parts (its Parts, or the whole Answer as one), each with
     its badge when there are two or more, the phrases marked (ie-keyphrase), and a play button
     for part k when play is given and clips[k] exists. One {row, mark, text} per part. */
  P.model = function (el, texts, phrases, clips, play) {
    el.textContent = "";
    var many = texts.length > 1;
    return texts.map(function (text, k) {
      var row = K.el(el, "div", many ? "ie-part ie-parted" : "ie-part");
      if (many) K.el(row, "span", "ie-num", P.badge(k));
      var mark = K.el(row, "span", "ie-mark");
      var body = K.el(row, "span", "ie-part-text", text);
      phrases.forEach(function (phrase) { K.mark(body, phrase, "ie-keyphrase"); });
      if (play && clips && clips[k]) {
        var b = K.button(row, "ie-play ie-play-part", "▶", function () { play(k); });
        b.setAttribute("aria-label", "Play part " + (k + 1));
      }
      return {row: row, mark: mark, text: body};
    });
  };
  /* Omnia's scores on the rows model() drew (parts: Step-through's answer side): each part's
     mark, its key phrases said or missed, its share. */
  P.scored = function (rows, parts) {
    parts.forEach(function (p, k) {
      var r = rows[k];
      if (!r || !p) return;
      r.mark.textContent = p.symbol || "";
      r.mark.className = "ie-mark " + (MARKS[p.mark] || "");
      if (p.phrases && p.phrases.length) {
        K.unmark(r.text, "ie-keyphrase");
        p.phrases.forEach(function (x) {
          K.mark(r.text, x.phrase, x.said ? "ie-said" : "ie-missed");
        });
      }
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(r.row, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
  };
  /* What was said for each part, in box (a <details> with an <ol>), in words (Omnia's labels:
     you_said, skipped, not_scored). */
  P.said = function (box, parts, words) {
    if (!box) return;
    var w = words || {}, list = box.querySelector("ol"), head = box.querySelector("summary");
    if (head && w.you_said) head.textContent = w.you_said;
    list.textContent = "";
    parts.forEach(function (p, k) {
      var li = K.el(list, "li", "ie-said-item");
      K.el(li, "span", "ie-num", P.badge(k));
      var none = p.score === null ? w.not_scored || "(not scored)" : w.skipped || "(skipped)";
      K.el(li, p.heard ? "span" : "em", "ie-said-text", p.heard ? "“" + p.heard + "”" : none);
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(li, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
    box.classList.remove("ie-hide");
  };
  /* A back's part scores: run(payload) with Step-through's answer side for the card on screen
     (window.omniaStep, or its omnia-step event). The listener is Interview Speaking's
     (window.ivStepBack, one per page), so a page that showed either note type's backs hands
     it to the back on screen. */
  P.stepBack = function (run) {
    function take(o) {
      if (!o || o.side !== "answer") return;
      var m = K.card();
      if (m && String(o.card_id) !== String(m.card_id)) return;
      if ((o.parts || []).filter(function (p) { return p && p.text; }).length < 2) return;
      run(o);
    }
    window.ivStepBack = {omnia: take};
    if (!window.ivStepBackListening) {
      window.ivStepBackListening = true;
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
  };
  /* Which of items this review shows, the same on every redraw of it: drawn from the card (else
     the note's ID), the review count and salt. -1 when there are none. */
  P.pick = function (items, salt) {
    if (!items.length) return -1;
    var m = K.card(), reps = m && typeof m.reps === "number" ? m.reps : 0;
    var seed = (m ? m.card_id : K.raw("id")) + "|" + salt + "|" + reps, h = 2166136261 >>> 0;
    for (var i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h % items.length;
  };
  /* An Exam's FollowUps as its questions, in order: {part, text, cue, points}. "P2: Describe a
     park · where it is · why you go" reads part 2, cue "Describe a park" and the points after
     it; a line with no label keeps the part of the line before it (Part 1 at first). */
  P.exam = function (text) {
    var part = 1;
    return K.parts(text).map(function (line) {
      var m = /^P([1-3])\s*:\s*([\s\S]*)$/i.exec(line);
      if (m) {
        part = parseInt(m[1], 10);
        line = m[2].trim();
      }
      var bits = part === 2 ? line.split(/\s*·\s*/).filter(Boolean) : [line];
      return {part: part, text: line, cue: bits[0] || line, points: bits.slice(1)};
    });
  };
  return P;
})();
/* ielts-speaking:end */
</script>
<script>
/* ielts-step:begin */
/* IELTS Speaking step-through: a long answer (its Parts) asked one part at a time on a front.
   Copy this block byte for byte into the Ask and Shadow fronts, after ielts-speaking.
   walk(o) - o: box (the step container, data-omnia-step), mode ("ask": answer the part, then it
     is revealed and its clip plays; "shadow": its clip plays first and you say it after it),
     texts (the parts), clips (Parts audio, one per part), how (the foot line), started() (the
     walk is drawn). Returns {start, active, replay}: start() draws the walk without Omnia.
   Without Omnia: say each part, then → or N (or Next part ›) reveals it and asks the next;
   Show all reveals the rest. With Omnia's Step-through (it hands the page window.omniaStep and
   an "omnia-step" event once the card is drawn), each part is asked as Memory Stages asks the
   card (a pick, a cue, a box; on Shadow, said), Voice Answer hears it ("next" or "done" ends
   it), each part is scored as it is revealed, and Enter asks the next part until the last.
   The page globals are Interview Speaking's (window.ivStep, ivVoice and one listener each per
   page), so a page that showed either note type's cards dispatches to the card on screen. */
window.IELTSStep = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, P = window.IELTSSpeaking;
  var WORDS = {
    part_of: "Part {n} of {total}", next: "Next part ›", show_all: "Show all",
    flip: "Show the whole answer", say: "Say part {n} aloud, then press → or N.",
    shadow: "Say part {n} after it, then press → or N.", say_voice: "", type: "",
    type_here: "", pick: "", cue: "Cue", heard: "", scoring: "",
    how: "Answer each part, then press → or N for the next.",
    how_shadow: "Say each part after its clip, then press → or N for the next.",
    done: "Every part is revealed. Flip the card to see the whole answer."
  };

  function walk(o) {
    var box = o.box, shadow = o.mode === "shadow", live = typeof pycmd === "function";
    var W = {}, rows = [], parts = {}, player = null;
    Object.keys(WORDS).forEach(function (key) { W[key] = WORDS[key]; });
    var S = {
      parts: o.texts.map(function (text) { return {text: text, form: "say"}; }),
      k: 0, done: [], heard: [], took: [], typed: [], data: null, finished: false,
      built: false, lastEnter: 0
    };
    function word(key, n) {
      return String(W[key] || "").replace("{n}", n).replace("{total}", S.parts.length);
    }
    function plain(s) {
      return String(s || "").replace(/\s+/g, " ").trim();
    }

    /* ---- drawing ------------------------------------------------------------------------ */
    function build() {
      S.built = true;
      box.textContent = "";
      rows = [];
      var head = K.el(box, "div", "ie-step-head");
      parts.dots = K.el(head, "div", "ie-dots");
      S.parts.forEach(function () { K.el(parts.dots, "span", "ie-dot"); });
      parts.count = K.el(head, "span", "ie-step-count");
      parts.all = K.button(head, "ie-btn ie-step-all", W.show_all, function () { showAll(); });
      var list = K.el(box, "ol", "ie-step-list");
      S.parts.forEach(function (p, k) {
        var row = K.el(list, "li", "ie-step ie-todo");
        K.el(row, "span", "ie-num", P.badge(k));
        var body = K.el(row, "div", "ie-step-body");
        rows.push({row: row, ask: K.el(body, "div", "ie-step-ask"),
          model: K.el(body, "div", "ie-step-model")});
      });
      var actions = K.el(box, "div", "ie-row");
      parts.next = K.button(actions, "ie-btn ie-primary ie-step-next", W.next,
        function () { next(); });
      K.el(actions, "span", "ie-status", "→ / N");
      parts.final = K.el(box, "div", "ie-step-final ie-hide");
      box.classList.remove("ie-hide");
      if (o.how) o.how.textContent = word(shadow ? "how_shadow" : "how");
      if (o.started) o.started();
      paint();
    }
    function paint() {
      for (var k = 0; k < S.parts.length; k++) {
        var now = k === S.k && !S.finished;
        rows[k].row.className = "ie-step " + (S.done[k] ? "ie-did" : now ? "ie-now" : "ie-todo");
        parts.dots.children[k].className = "ie-dot" + (S.done[k] ? " ie-did" : now ? " ie-now" : "");
      }
      parts.count.textContent = S.finished ? "" : word("part_of", S.k + 1);
      parts.all.classList.toggle("ie-hide", S.finished);
      parts.next.textContent = S.finished ? W.flip : W.next;
      parts.next.classList.toggle("ie-hide", S.finished && !live);
      if (!S.finished) askPart(S.k);
      else if (S.data) expect({kind: "text", until: S.data.until || []});
    }

    /* What part k asks: on Shadow its clip first, then said; else picked, cued, typed or said. */
    function askPart(k) {
      var r = rows[k], p = S.parts[k], d = S.data;
      if (r.asked) return;
      r.asked = true;
      r.ask.textContent = "";
      S.started = Date.now();
      if (shadow) {
        var heard = o.clips[k];
        var said = K.el(r.ask, "div", heard ? "ie-step-text ie-blur" : "ie-step-text", p.text);
        said.addEventListener("click", function () { said.classList.remove("ie-blur"); });
        K.el(r.ask, "div", "ie-step-hint",
          word(heard ? (d ? (d.voice ? "say_voice" : "say") : "shadow") : "say", k + 1));
        r.heard = K.el(r.ask, "div", "ie-step-heard ie-hide");
        playClip(k);
        expect({kind: "text", until: d ? d.until || [] : []});
        return;
      }
      if (!d) {
        K.el(r.ask, "div", "ie-step-hint", word("say", k + 1));
        return;
      }
      if (p.form === "choice" && p.options) {
        K.el(r.ask, "div", "ie-step-hint", word("pick", k + 1));
        var opts = K.el(r.ask, "div", "ie-choices ie-step-opts");
        p.options.forEach(function (text, i) {
          var b = K.button(opts, "ie-choice", "", function () { pick(k, i); });
          K.el(b, "span", "ie-key", String.fromCharCode(65 + i));
          K.el(b, "span", "", text);
        });
        expect({kind: "choice", options: p.options});
        return;
      }
      if (p.form === "cue" && p.cue) {
        var cue = K.el(r.ask, "div", "ie-step-cue");
        K.el(cue, "span", "ie-label", W.cue);
        K.el(cue, "span", "", p.cue);
      }
      if (p.form === "cue" || p.form === "type") {
        K.el(r.ask, "div", "ie-step-hint", word("type", k + 1));
        var input = K.el(r.ask, "textarea", "ie-step-input");
        input.setAttribute("rows", "3");
        input.setAttribute("placeholder", W.type_here || "");
        input.addEventListener("keydown", function (e) {
          if (e.key === "Enter" && !e.shiftKey) {
            if (e.preventDefault) e.preventDefault();
            enter();
          }
          if (e.stopPropagation) e.stopPropagation();
        });
        input.addEventListener("input", function () { S.typed[k] = true; });
        r.input = input;
        try { if (input.focus) input.focus(); } catch (e) { /* the learner taps the box */ }
      } else {
        K.el(r.ask, "div", "ie-step-hint", word(d.voice ? "say_voice" : "say", k + 1));
      }
      r.heard = K.el(r.ask, "div", "ie-step-heard ie-hide");
      expect({kind: "text", until: d.until || []});
    }
    /* Omnia's Voice Answer: what this part is answered with (one at a time). */
    function expect(data) {
      var d = S.data;
      if (!d || !d.voice || !live) return;
      data.card_id = d.card_id;
      try {
        pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
      } catch (e) { /* the part is still answered by its keys */ }
    }

    /* ---- answering ---------------------------------------------------------------------- */
    function pick(k, i) {
      if (k !== S.k || S.done[k]) return;
      var b = rows[k].ask.querySelectorAll(".ie-choice");
      for (var at = 0; at < b.length; at++) {
        b[at].disabled = true;
        if (at === i) b[at].classList.add("ie-picked");
      }
      settle(k, {kind: "choice", option: i}, S.parts[k].options[i]);
    }
    function heard(k, text, latency) {
      var r = rows[k];
      S.heard[k] = plain((S.heard[k] || "") + " " + text);
      if (S.took[k] === undefined && latency !== undefined) S.took[k] = latency;
      if (r.input && !S.typed[k]) r.input.value = S.heard[k];
      if (r.heard && S.heard[k]) {
        r.heard.textContent = (W.heard ? W.heard + " " : "") + "“" + S.heard[k] + "”";
        r.heard.classList.remove("ie-hide");
      }
    }
    /* What part k was given, as Omnia scores it. */
    function given(k) {
      var p = S.parts[k], r = rows[k], said = plain(S.heard[k]);
      if (p.form === "choice" && !shadow) return {kind: "skipped"};
      var typed = r.input ? plain(r.input.value) : "";
      if (typed && (S.typed[k] || !said)) return {kind: "typed", text: typed};
      if (said) return {kind: "said", text: said, latency_s: S.took[k]};
      if (r.input) return {kind: "skipped"};
      return {kind: "self"};
    }
    function next() {
      if (S.finished) {
        if (live) K.flip(box, 0);
        return;
      }
      var g = given(S.k);
      settle(S.k, g, g.text);
    }
    function enter() {
      if (!S.built) return;
      var now = Date.now();
      if (now - S.lastEnter < 350) return;   /* Enter can come twice: the page's and Omnia's */
      S.lastEnter = now;
      next();
    }
    /* Reveal part k (on Ask with its clip), report it, and ask the next one. */
    function settle(k, report, label) {
      if (S.done[k] || S.finished) return;
      S.done[k] = true;
      var r = rows[k], p = S.parts[k];
      r.ask.textContent = "";
      r.model.textContent = "";
      var line = K.el(r.model, "div", "ie-step-line");
      r.mark = K.el(line, "span", "ie-mark");
      K.el(line, "span", "ie-step-said-model", p.text);
      if (o.clips[k]) {
        var again = K.button(line, "ie-play ie-play-part", "▶", function () { playClip(k); });
        again.setAttribute("aria-label", "Play part " + (k + 1));
      }
      if (label) K.el(r.model, "div", "ie-step-said", "“" + label + "”");
      if (S.data && S.data.graded) {
        r.score = K.el(line, "span", "ie-score ie-pending", W.scoring || "…");
      }
      if (!shadow) playClip(k);
      S.k = k + 1;
      S.finished = S.k >= S.parts.length;
      paint();
      if (S.finished) finishedLine();
      if (S.data) send("part", report, k);
    }
    function showAll() {
      if (S.finished) return;
      for (var k = S.k; k < S.parts.length; k++) {
        S.done[k] = true;
        rows[k].ask.textContent = "";
        K.el(rows[k].model, "div", "ie-step-line", S.parts[k].text);
      }
      S.finished = true;
      paint();
      finishedLine();
      if (S.data) send("finish", null, -1);
    }
    function finishedLine() {
      parts.final.textContent = W.done;
      parts.final.classList.remove("ie-hide");
    }
    function playClip(k) {
      if (player) player.stop();
      player = o.clips[k] ? A.play([o.clips[k]], {}) : null;
    }

    /* ---- Omnia: scores ------------------------------------------------------------------ */
    function send(op, report, k) {
      if (!live) return;
      var data = report || {};
      if (report) {
        data.card_id = S.data.card_id;
        data.k = k;
      }
      try {
        pycmd("omnia:" + JSON.stringify({plugin: "step_through", op: op, data: data}), apply);
      } catch (e) { /* the walk goes on unscored */ }
    }
    function apply(reply) {
      if (!reply || !reply.ok || !box.isConnected) return;
      var part = reply.part, r = part && rows[part.k];
      if (r && r.mark) {
        r.mark.textContent = part.symbol || "";
        r.mark.className = "ie-mark ie-s-" + (part.mark || "none");
      }
      if (r && r.score) {
        r.score.textContent = part.percent || "";
        r.score.className = "ie-score ie-s-" + (part.mark || "none");
      }
      if (reply.final) {
        parts.final.textContent = reply.final.words;
        parts.final.className = "ie-step-final ie-scored";
      }
    }

    /* ---- Omnia hands this page its parts -------------------------------------------------- */
    function take(d) {
      if (!d || d.side !== "question" || !box.isConnected) return;
      var m = K.card();
      if (m && String(d.card_id) !== String(m.card_id)) return;
      if (S.k > 0 || S.done.length) return;   /* already walking: keep what is on screen */
      var listed = (d.parts || []).filter(function (p) { return p && p.text; });
      if (listed.length < 2) return;
      S.data = d;
      Object.keys(d.labels || {}).forEach(function (key) {
        if (d.labels[key]) W[key] = d.labels[key];
      });
      S.parts = listed;
      build();
    }
    function voice(d) {
      if (!S.built || !box.isConnected || !S.data) return;
      if (d.card_id !== undefined && String(d.card_id) !== String(S.data.card_id)) return;
      if (S.finished) {
        if (d.understood) K.flip(box, 0);   /* "next" once more: the back */
        return;
      }
      var k = S.k, p = S.parts[k];
      if (p.form === "choice" && !shadow) {
        if (d.understood && d.index !== null && d.index !== undefined) pick(k, d.index);
        else if (d.dont_know) settle(k, {kind: "skipped"});
        return;
      }
      if (d.partial) {
        if (d.answer) heard(k, d.answer, d.latency_s);
        return;
      }
      if (!d.understood) return;
      if (d.dont_know && !plain(S.heard[k])) {
        settle(k, {kind: "skipped"});
        return;
      }
      if (d.answer && !d.dont_know) heard(k, d.answer, d.latency_s);
      var g = given(k);
      settle(k, g, g.text);
    }
    window.ivStep = {
      enter: enter,
      next: next,
      key: function (e) {
        if (!S.built || !box.isConnected || e.ctrlKey || e.metaKey || e.altKey) return;
        var tag = e.target && e.target.tagName;
        if (tag === "INPUT" || tag === "TEXTAREA") return;
        if (e.key === "ArrowRight" || e.key === "n" || e.key === "N") {
          if (e.preventDefault) e.preventDefault();
          next();
        }
      },
      omnia: take,
      voice: voice
    };
    window.ivVoice = function (d) { if (window.ivStep) window.ivStep.voice(d); };
    if (!window.ivStepListening) {
      window.ivStepListening = true;
      document.addEventListener("keydown", function (e) {
        if (window.ivStep) window.ivStep.key(e);
      });
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStep) window.ivStep.omnia(ev.detail || {});
      });
    }
    if (!window.ivVoiceListening) {
      window.ivVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ivVoice) window.ivVoice(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaCard) take(window.omniaStep);
    return {
      start: function () { if (!S.built && S.parts.length >= 2) build(); },
      active: function () { return S.built; },
      replay: function () { playClip(Math.min(S.k, S.parts.length - 1)); }
    };
  }
  return {walk: walk};
})();
/* ielts-step:end */
</script>
<script>
/* Ask front: the examiner's question, read aloud (▶ or R asks it again), and a Part 2 card's
   points. Answer aloud, in your own words. With Omnia, Memory Stages asks it from its key
   phrases (pick the set that fits, then their first letters, then nothing), Voice Answer hears
   you and grades the key phrases you used, and an answer with Parts (Part 2 and 3) is asked
   part by part by Step-through. Without Omnia, such an answer is asked part by part here: say a
   part, then → reveals it and plays its clip. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, P = window.IELTSSpeaking;
  var T = window.IELTSStep, root = document.getElementById("ie-card");
  var play = document.getElementById("ie-play"), steps = document.getElementById("ie-step");
  var how = document.getElementById("ie-how");
  if (!K || !A || !P || !T || !root || !play || !steps || !how) return;
  P.topic(document.getElementById("ie-topic"));
  P.list(document.getElementById("ie-bullets"), K.parts(K.raw("bullets")));
  var asked = A.clips("prompt"), parts = A.clips("parts");
  A.aiVoice(document.getElementById("ie-ai"), asked.concat(parts));
  function run() {
    if (asked.length) A.play(asked, {});
  }
  A.replayWith(run);
  play.addEventListener("click", run);
  if (!asked.length) play.classList.add("ie-hide");
  var walk = T.walk({box: steps, mode: "ask", texts: K.parts(K.raw("parts")), clips: parts,
    how: how});
  if (!K.live()) walk.start();
  setTimeout(function () {
    if (root.isConnected) run();
  }, CFG.START_DELAY_MS);
})();
</script>
{{/Prompt}}
```

```html back
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    MODEL_PLAYS: true,      // the model plays once by itself when the front did not play it part by part
    AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
<div class="ie ie-speaking ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Speaking</span><span class="ie-chip ie-kind">{{#Part}}Part {{Part}}{{/Part}}{{^Part}}Ask{{/Part}}</span>{{#Topic}}<span class="ie-chip" id="ie-topic">{{Topic}}</span>{{/Topic}}
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}<span class="omnia-slot" data-omnia="thread_view"></span>
  </div>
  <div class="ie-question ie-small">{{Prompt}}</div>
  <div class="ie-verdict ie-hide" id="ie-verdict"></div>
  {{#Idea}}<div class="ie-label">The idea</div><div class="ie-idea">{{Idea}}</div>{{/Idea}}
  <div class="ie-label">A model answer</div>
  <div class="ie-model" id="ie-model">{{Answer}}</div>
  <div class="ie-row"><button type="button" class="ie-play" id="ie-play" data-aud="answer">▶ Model</button><span class="ie-status">R plays it again: shadow it once</span></div>
  {{#KeyPhrases}}<div class="ie-label">Key phrases to use</div><div class="ie-phrases" id="ie-phrases"></div>{{/KeyPhrases}}
  <details class="ie-fold ie-hide" id="ie-said"><summary>What you said</summary><div class="ie-fold-body"><ol class="ie-said-list"></ol></div></details>
  {{#FollowUps}}<div class="ie-label">The examiner may ask next</div><ul class="ie-followups" id="ie-followups"></ul>{{/FollowUps}}
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Again: no answer · Hard: an answer with few of its phrases · Good: your own answer with them · Easy: fluent too.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-answer">{{Answer}}</div><div id="ie-d-parts">{{Parts}}</div><div id="ie-d-keyphrases">{{KeyPhrases}}</div><div id="ie-d-followups">{{FollowUps}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="answer">{{Answer audio}}</span><span data-aud="parts">{{Parts audio}}</span></div>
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
</script>
<script>
/* ielts-speaking:begin */
/* IELTS Speaking: what the Speaking cards share. Copy this block byte for byte into every side
   of every IELTS Speaking card template, right after the kit (ielts-kit), the audio player
   (ielts-audio) and, on the Exam, the shell (ielts-shell). Fields are read through the kit,
   from the side's hidden data block. A || field (Bullets, KeyPhrases, Parts, RunCues,
   FollowUps) is a list; an Exam's FollowUps labels each question with its part: P1: lines, one
   P2: <the card> · <a point> · <a point>, then P3: lines. */
window.IELTSSpeaking = (function () {
  var K = window.IELTSKit, P = {};
  var MARKS = {ok: "ie-s-ok", half: "ie-s-half", miss: "ie-s-miss"};

  /* The Topic chip in words: "morning-routine" reads "morning routine". */
  P.topic = function (chip) {
    if (chip) chip.textContent = String(chip.textContent).replace(/[-_]+/g, " ").trim();
  };
  /* items as the rows of the list el (each with the class cls); the rows. */
  P.list = function (el, items, cls) {
    if (!el) return [];
    el.textContent = "";
    return items.map(function (item) { return K.el(el, "li", cls || "", item); });
  };
  /* The phrases as chips in el. */
  P.chips = function (el, phrases) {
    if (!el) return;
    el.textContent = "";
    phrases.forEach(function (phrase) { K.el(el, "span", "ie-phrase", phrase); });
  };
  /* Part k's badge: 1 to 20 circled, then (21). */
  P.badge = function (k) {
    return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")";
  };
  /* A model answer in el: texts are its parts (its Parts, or the whole Answer as one), each with
     its badge when there are two or more, the phrases marked (ie-keyphrase), and a play button
     for part k when play is given and clips[k] exists. One {row, mark, text} per part. */
  P.model = function (el, texts, phrases, clips, play) {
    el.textContent = "";
    var many = texts.length > 1;
    return texts.map(function (text, k) {
      var row = K.el(el, "div", many ? "ie-part ie-parted" : "ie-part");
      if (many) K.el(row, "span", "ie-num", P.badge(k));
      var mark = K.el(row, "span", "ie-mark");
      var body = K.el(row, "span", "ie-part-text", text);
      phrases.forEach(function (phrase) { K.mark(body, phrase, "ie-keyphrase"); });
      if (play && clips && clips[k]) {
        var b = K.button(row, "ie-play ie-play-part", "▶", function () { play(k); });
        b.setAttribute("aria-label", "Play part " + (k + 1));
      }
      return {row: row, mark: mark, text: body};
    });
  };
  /* Omnia's scores on the rows model() drew (parts: Step-through's answer side): each part's
     mark, its key phrases said or missed, its share. */
  P.scored = function (rows, parts) {
    parts.forEach(function (p, k) {
      var r = rows[k];
      if (!r || !p) return;
      r.mark.textContent = p.symbol || "";
      r.mark.className = "ie-mark " + (MARKS[p.mark] || "");
      if (p.phrases && p.phrases.length) {
        K.unmark(r.text, "ie-keyphrase");
        p.phrases.forEach(function (x) {
          K.mark(r.text, x.phrase, x.said ? "ie-said" : "ie-missed");
        });
      }
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(r.row, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
  };
  /* What was said for each part, in box (a <details> with an <ol>), in words (Omnia's labels:
     you_said, skipped, not_scored). */
  P.said = function (box, parts, words) {
    if (!box) return;
    var w = words || {}, list = box.querySelector("ol"), head = box.querySelector("summary");
    if (head && w.you_said) head.textContent = w.you_said;
    list.textContent = "";
    parts.forEach(function (p, k) {
      var li = K.el(list, "li", "ie-said-item");
      K.el(li, "span", "ie-num", P.badge(k));
      var none = p.score === null ? w.not_scored || "(not scored)" : w.skipped || "(skipped)";
      K.el(li, p.heard ? "span" : "em", "ie-said-text", p.heard ? "“" + p.heard + "”" : none);
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(li, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
    box.classList.remove("ie-hide");
  };
  /* A back's part scores: run(payload) with Step-through's answer side for the card on screen
     (window.omniaStep, or its omnia-step event). The listener is Interview Speaking's
     (window.ivStepBack, one per page), so a page that showed either note type's backs hands
     it to the back on screen. */
  P.stepBack = function (run) {
    function take(o) {
      if (!o || o.side !== "answer") return;
      var m = K.card();
      if (m && String(o.card_id) !== String(m.card_id)) return;
      if ((o.parts || []).filter(function (p) { return p && p.text; }).length < 2) return;
      run(o);
    }
    window.ivStepBack = {omnia: take};
    if (!window.ivStepBackListening) {
      window.ivStepBackListening = true;
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
  };
  /* Which of items this review shows, the same on every redraw of it: drawn from the card (else
     the note's ID), the review count and salt. -1 when there are none. */
  P.pick = function (items, salt) {
    if (!items.length) return -1;
    var m = K.card(), reps = m && typeof m.reps === "number" ? m.reps : 0;
    var seed = (m ? m.card_id : K.raw("id")) + "|" + salt + "|" + reps, h = 2166136261 >>> 0;
    for (var i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h % items.length;
  };
  /* An Exam's FollowUps as its questions, in order: {part, text, cue, points}. "P2: Describe a
     park · where it is · why you go" reads part 2, cue "Describe a park" and the points after
     it; a line with no label keeps the part of the line before it (Part 1 at first). */
  P.exam = function (text) {
    var part = 1;
    return K.parts(text).map(function (line) {
      var m = /^P([1-3])\s*:\s*([\s\S]*)$/i.exec(line);
      if (m) {
        part = parseInt(m[1], 10);
        line = m[2].trim();
      }
      var bits = part === 2 ? line.split(/\s*·\s*/).filter(Boolean) : [line];
      return {part: part, text: line, cue: bits[0] || line, points: bits.slice(1)};
    });
  };
  return P;
})();
/* ielts-speaking:end */
</script>
<script>
/* Ask back: the idea, the model answer part by part with its key phrases marked (▶ for each
   part with a clip in Parts audio), ▶ for the whole model (it plays once by itself when the
   front did not play it part by part), the key phrases, and what the examiner may ask next.
   With Omnia's Step-through, each part gets its mark (✓ ◐ ✗) and its key phrases said or
   missed, the card's score shows on top, and What you said lists each part. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, P = window.IELTSSpeaking;
  var root = document.getElementById("ie-card"), model = document.getElementById("ie-model");
  var play = document.getElementById("ie-play"), verdict = document.getElementById("ie-verdict");
  if (!K || !A || !P || !root || !model || !play || !verdict) return;
  P.topic(document.getElementById("ie-topic"));
  var texts = K.parts(K.raw("parts")), stepped = texts.length > 1;
  var whole = A.clips("answer"), parts = A.clips("parts");
  A.aiVoice(document.getElementById("ie-ai"), whole.concat(parts));
  var rows = P.model(model, stepped ? texts : [K.raw("answer")],
    K.parts(K.raw("keyphrases")), parts, function (k) { A.play([parts[k]], {}); });
  P.chips(document.getElementById("ie-phrases"), K.parts(K.raw("keyphrases")));
  P.list(document.getElementById("ie-followups"), K.parts(K.raw("followups")));
  function run() {
    if (whole.length) A.play(whole, {});
  }
  A.replayWith(run);
  play.addEventListener("click", run);
  if (!whole.length) play.classList.add("ie-hide");
  else if (CFG.MODEL_PLAYS && !stepped) run();
  P.stepBack(function (o) {
    if (!root.isConnected) return;
    P.scored(rows, o.parts);
    if (o.final && o.final.words) {
      verdict.textContent = o.final.words;
      verdict.classList.remove("ie-hide");
    }
    if (o.graded) P.said(document.getElementById("ie-said"), o.parts, o.labels);
  });
})();
</script>
```

### Shadow

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    START_DELAY_MS: 300,    // the model starts this long after the card shows
    AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#Answer audio}}
<div class="ie ie-speaking" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Speaking</span><span class="ie-chip ie-kind">Shadow</span>{{#Part}}<span class="ie-chip">Part {{Part}}</span>{{/Part}}
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}<span class="omnia-slot" data-omnia="thread_view"></span>
  </div>
  {{#Prompt}}<div class="ie-context">{{Prompt}}</div>{{/Prompt}}
  <div class="ie-ask">Listen, then say it after the model, with its rhythm.</div>
  <div class="ie-row" id="ie-controls"><button type="button" class="ie-play" id="ie-play" data-aud="answer">▶ Model</button><button type="button" class="ie-btn" id="ie-show">Show the text</button><span class="ie-status">R plays it again</span></div>
  <div class="ie-shadow ie-blur" id="ie-text">{{Answer}}</div>
  <div class="ie-steps ie-hide" id="ie-step" data-omnia-step="1"></div>
  <div class="ie-foot"><span id="ie-how">Say it twice, at its speed, then flip.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-parts">{{Parts}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="answer">{{Answer audio}}</span><span data-aud="parts">{{Parts audio}}</span></div>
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
</script>
<script>
/* ielts-speaking:begin */
/* IELTS Speaking: what the Speaking cards share. Copy this block byte for byte into every side
   of every IELTS Speaking card template, right after the kit (ielts-kit), the audio player
   (ielts-audio) and, on the Exam, the shell (ielts-shell). Fields are read through the kit,
   from the side's hidden data block. A || field (Bullets, KeyPhrases, Parts, RunCues,
   FollowUps) is a list; an Exam's FollowUps labels each question with its part: P1: lines, one
   P2: <the card> · <a point> · <a point>, then P3: lines. */
window.IELTSSpeaking = (function () {
  var K = window.IELTSKit, P = {};
  var MARKS = {ok: "ie-s-ok", half: "ie-s-half", miss: "ie-s-miss"};

  /* The Topic chip in words: "morning-routine" reads "morning routine". */
  P.topic = function (chip) {
    if (chip) chip.textContent = String(chip.textContent).replace(/[-_]+/g, " ").trim();
  };
  /* items as the rows of the list el (each with the class cls); the rows. */
  P.list = function (el, items, cls) {
    if (!el) return [];
    el.textContent = "";
    return items.map(function (item) { return K.el(el, "li", cls || "", item); });
  };
  /* The phrases as chips in el. */
  P.chips = function (el, phrases) {
    if (!el) return;
    el.textContent = "";
    phrases.forEach(function (phrase) { K.el(el, "span", "ie-phrase", phrase); });
  };
  /* Part k's badge: 1 to 20 circled, then (21). */
  P.badge = function (k) {
    return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")";
  };
  /* A model answer in el: texts are its parts (its Parts, or the whole Answer as one), each with
     its badge when there are two or more, the phrases marked (ie-keyphrase), and a play button
     for part k when play is given and clips[k] exists. One {row, mark, text} per part. */
  P.model = function (el, texts, phrases, clips, play) {
    el.textContent = "";
    var many = texts.length > 1;
    return texts.map(function (text, k) {
      var row = K.el(el, "div", many ? "ie-part ie-parted" : "ie-part");
      if (many) K.el(row, "span", "ie-num", P.badge(k));
      var mark = K.el(row, "span", "ie-mark");
      var body = K.el(row, "span", "ie-part-text", text);
      phrases.forEach(function (phrase) { K.mark(body, phrase, "ie-keyphrase"); });
      if (play && clips && clips[k]) {
        var b = K.button(row, "ie-play ie-play-part", "▶", function () { play(k); });
        b.setAttribute("aria-label", "Play part " + (k + 1));
      }
      return {row: row, mark: mark, text: body};
    });
  };
  /* Omnia's scores on the rows model() drew (parts: Step-through's answer side): each part's
     mark, its key phrases said or missed, its share. */
  P.scored = function (rows, parts) {
    parts.forEach(function (p, k) {
      var r = rows[k];
      if (!r || !p) return;
      r.mark.textContent = p.symbol || "";
      r.mark.className = "ie-mark " + (MARKS[p.mark] || "");
      if (p.phrases && p.phrases.length) {
        K.unmark(r.text, "ie-keyphrase");
        p.phrases.forEach(function (x) {
          K.mark(r.text, x.phrase, x.said ? "ie-said" : "ie-missed");
        });
      }
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(r.row, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
  };
  /* What was said for each part, in box (a <details> with an <ol>), in words (Omnia's labels:
     you_said, skipped, not_scored). */
  P.said = function (box, parts, words) {
    if (!box) return;
    var w = words || {}, list = box.querySelector("ol"), head = box.querySelector("summary");
    if (head && w.you_said) head.textContent = w.you_said;
    list.textContent = "";
    parts.forEach(function (p, k) {
      var li = K.el(list, "li", "ie-said-item");
      K.el(li, "span", "ie-num", P.badge(k));
      var none = p.score === null ? w.not_scored || "(not scored)" : w.skipped || "(skipped)";
      K.el(li, p.heard ? "span" : "em", "ie-said-text", p.heard ? "“" + p.heard + "”" : none);
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(li, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
    box.classList.remove("ie-hide");
  };
  /* A back's part scores: run(payload) with Step-through's answer side for the card on screen
     (window.omniaStep, or its omnia-step event). The listener is Interview Speaking's
     (window.ivStepBack, one per page), so a page that showed either note type's backs hands
     it to the back on screen. */
  P.stepBack = function (run) {
    function take(o) {
      if (!o || o.side !== "answer") return;
      var m = K.card();
      if (m && String(o.card_id) !== String(m.card_id)) return;
      if ((o.parts || []).filter(function (p) { return p && p.text; }).length < 2) return;
      run(o);
    }
    window.ivStepBack = {omnia: take};
    if (!window.ivStepBackListening) {
      window.ivStepBackListening = true;
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
  };
  /* Which of items this review shows, the same on every redraw of it: drawn from the card (else
     the note's ID), the review count and salt. -1 when there are none. */
  P.pick = function (items, salt) {
    if (!items.length) return -1;
    var m = K.card(), reps = m && typeof m.reps === "number" ? m.reps : 0;
    var seed = (m ? m.card_id : K.raw("id")) + "|" + salt + "|" + reps, h = 2166136261 >>> 0;
    for (var i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h % items.length;
  };
  /* An Exam's FollowUps as its questions, in order: {part, text, cue, points}. "P2: Describe a
     park · where it is · why you go" reads part 2, cue "Describe a park" and the points after
     it; a line with no label keeps the part of the line before it (Part 1 at first). */
  P.exam = function (text) {
    var part = 1;
    return K.parts(text).map(function (line) {
      var m = /^P([1-3])\s*:\s*([\s\S]*)$/i.exec(line);
      if (m) {
        part = parseInt(m[1], 10);
        line = m[2].trim();
      }
      var bits = part === 2 ? line.split(/\s*·\s*/).filter(Boolean) : [line];
      return {part: part, text: line, cue: bits[0] || line, points: bits.slice(1)};
    });
  };
  return P;
})();
/* ielts-speaking:end */
</script>
<script>
/* ielts-step:begin */
/* IELTS Speaking step-through: a long answer (its Parts) asked one part at a time on a front.
   Copy this block byte for byte into the Ask and Shadow fronts, after ielts-speaking.
   walk(o) - o: box (the step container, data-omnia-step), mode ("ask": answer the part, then it
     is revealed and its clip plays; "shadow": its clip plays first and you say it after it),
     texts (the parts), clips (Parts audio, one per part), how (the foot line), started() (the
     walk is drawn). Returns {start, active, replay}: start() draws the walk without Omnia.
   Without Omnia: say each part, then → or N (or Next part ›) reveals it and asks the next;
   Show all reveals the rest. With Omnia's Step-through (it hands the page window.omniaStep and
   an "omnia-step" event once the card is drawn), each part is asked as Memory Stages asks the
   card (a pick, a cue, a box; on Shadow, said), Voice Answer hears it ("next" or "done" ends
   it), each part is scored as it is revealed, and Enter asks the next part until the last.
   The page globals are Interview Speaking's (window.ivStep, ivVoice and one listener each per
   page), so a page that showed either note type's cards dispatches to the card on screen. */
window.IELTSStep = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, P = window.IELTSSpeaking;
  var WORDS = {
    part_of: "Part {n} of {total}", next: "Next part ›", show_all: "Show all",
    flip: "Show the whole answer", say: "Say part {n} aloud, then press → or N.",
    shadow: "Say part {n} after it, then press → or N.", say_voice: "", type: "",
    type_here: "", pick: "", cue: "Cue", heard: "", scoring: "",
    how: "Answer each part, then press → or N for the next.",
    how_shadow: "Say each part after its clip, then press → or N for the next.",
    done: "Every part is revealed. Flip the card to see the whole answer."
  };

  function walk(o) {
    var box = o.box, shadow = o.mode === "shadow", live = typeof pycmd === "function";
    var W = {}, rows = [], parts = {}, player = null;
    Object.keys(WORDS).forEach(function (key) { W[key] = WORDS[key]; });
    var S = {
      parts: o.texts.map(function (text) { return {text: text, form: "say"}; }),
      k: 0, done: [], heard: [], took: [], typed: [], data: null, finished: false,
      built: false, lastEnter: 0
    };
    function word(key, n) {
      return String(W[key] || "").replace("{n}", n).replace("{total}", S.parts.length);
    }
    function plain(s) {
      return String(s || "").replace(/\s+/g, " ").trim();
    }

    /* ---- drawing ------------------------------------------------------------------------ */
    function build() {
      S.built = true;
      box.textContent = "";
      rows = [];
      var head = K.el(box, "div", "ie-step-head");
      parts.dots = K.el(head, "div", "ie-dots");
      S.parts.forEach(function () { K.el(parts.dots, "span", "ie-dot"); });
      parts.count = K.el(head, "span", "ie-step-count");
      parts.all = K.button(head, "ie-btn ie-step-all", W.show_all, function () { showAll(); });
      var list = K.el(box, "ol", "ie-step-list");
      S.parts.forEach(function (p, k) {
        var row = K.el(list, "li", "ie-step ie-todo");
        K.el(row, "span", "ie-num", P.badge(k));
        var body = K.el(row, "div", "ie-step-body");
        rows.push({row: row, ask: K.el(body, "div", "ie-step-ask"),
          model: K.el(body, "div", "ie-step-model")});
      });
      var actions = K.el(box, "div", "ie-row");
      parts.next = K.button(actions, "ie-btn ie-primary ie-step-next", W.next,
        function () { next(); });
      K.el(actions, "span", "ie-status", "→ / N");
      parts.final = K.el(box, "div", "ie-step-final ie-hide");
      box.classList.remove("ie-hide");
      if (o.how) o.how.textContent = word(shadow ? "how_shadow" : "how");
      if (o.started) o.started();
      paint();
    }
    function paint() {
      for (var k = 0; k < S.parts.length; k++) {
        var now = k === S.k && !S.finished;
        rows[k].row.className = "ie-step " + (S.done[k] ? "ie-did" : now ? "ie-now" : "ie-todo");
        parts.dots.children[k].className = "ie-dot" + (S.done[k] ? " ie-did" : now ? " ie-now" : "");
      }
      parts.count.textContent = S.finished ? "" : word("part_of", S.k + 1);
      parts.all.classList.toggle("ie-hide", S.finished);
      parts.next.textContent = S.finished ? W.flip : W.next;
      parts.next.classList.toggle("ie-hide", S.finished && !live);
      if (!S.finished) askPart(S.k);
      else if (S.data) expect({kind: "text", until: S.data.until || []});
    }

    /* What part k asks: on Shadow its clip first, then said; else picked, cued, typed or said. */
    function askPart(k) {
      var r = rows[k], p = S.parts[k], d = S.data;
      if (r.asked) return;
      r.asked = true;
      r.ask.textContent = "";
      S.started = Date.now();
      if (shadow) {
        var heard = o.clips[k];
        var said = K.el(r.ask, "div", heard ? "ie-step-text ie-blur" : "ie-step-text", p.text);
        said.addEventListener("click", function () { said.classList.remove("ie-blur"); });
        K.el(r.ask, "div", "ie-step-hint",
          word(heard ? (d ? (d.voice ? "say_voice" : "say") : "shadow") : "say", k + 1));
        r.heard = K.el(r.ask, "div", "ie-step-heard ie-hide");
        playClip(k);
        expect({kind: "text", until: d ? d.until || [] : []});
        return;
      }
      if (!d) {
        K.el(r.ask, "div", "ie-step-hint", word("say", k + 1));
        return;
      }
      if (p.form === "choice" && p.options) {
        K.el(r.ask, "div", "ie-step-hint", word("pick", k + 1));
        var opts = K.el(r.ask, "div", "ie-choices ie-step-opts");
        p.options.forEach(function (text, i) {
          var b = K.button(opts, "ie-choice", "", function () { pick(k, i); });
          K.el(b, "span", "ie-key", String.fromCharCode(65 + i));
          K.el(b, "span", "", text);
        });
        expect({kind: "choice", options: p.options});
        return;
      }
      if (p.form === "cue" && p.cue) {
        var cue = K.el(r.ask, "div", "ie-step-cue");
        K.el(cue, "span", "ie-label", W.cue);
        K.el(cue, "span", "", p.cue);
      }
      if (p.form === "cue" || p.form === "type") {
        K.el(r.ask, "div", "ie-step-hint", word("type", k + 1));
        var input = K.el(r.ask, "textarea", "ie-step-input");
        input.setAttribute("rows", "3");
        input.setAttribute("placeholder", W.type_here || "");
        input.addEventListener("keydown", function (e) {
          if (e.key === "Enter" && !e.shiftKey) {
            if (e.preventDefault) e.preventDefault();
            enter();
          }
          if (e.stopPropagation) e.stopPropagation();
        });
        input.addEventListener("input", function () { S.typed[k] = true; });
        r.input = input;
        try { if (input.focus) input.focus(); } catch (e) { /* the learner taps the box */ }
      } else {
        K.el(r.ask, "div", "ie-step-hint", word(d.voice ? "say_voice" : "say", k + 1));
      }
      r.heard = K.el(r.ask, "div", "ie-step-heard ie-hide");
      expect({kind: "text", until: d.until || []});
    }
    /* Omnia's Voice Answer: what this part is answered with (one at a time). */
    function expect(data) {
      var d = S.data;
      if (!d || !d.voice || !live) return;
      data.card_id = d.card_id;
      try {
        pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data}));
      } catch (e) { /* the part is still answered by its keys */ }
    }

    /* ---- answering ---------------------------------------------------------------------- */
    function pick(k, i) {
      if (k !== S.k || S.done[k]) return;
      var b = rows[k].ask.querySelectorAll(".ie-choice");
      for (var at = 0; at < b.length; at++) {
        b[at].disabled = true;
        if (at === i) b[at].classList.add("ie-picked");
      }
      settle(k, {kind: "choice", option: i}, S.parts[k].options[i]);
    }
    function heard(k, text, latency) {
      var r = rows[k];
      S.heard[k] = plain((S.heard[k] || "") + " " + text);
      if (S.took[k] === undefined && latency !== undefined) S.took[k] = latency;
      if (r.input && !S.typed[k]) r.input.value = S.heard[k];
      if (r.heard && S.heard[k]) {
        r.heard.textContent = (W.heard ? W.heard + " " : "") + "“" + S.heard[k] + "”";
        r.heard.classList.remove("ie-hide");
      }
    }
    /* What part k was given, as Omnia scores it. */
    function given(k) {
      var p = S.parts[k], r = rows[k], said = plain(S.heard[k]);
      if (p.form === "choice" && !shadow) return {kind: "skipped"};
      var typed = r.input ? plain(r.input.value) : "";
      if (typed && (S.typed[k] || !said)) return {kind: "typed", text: typed};
      if (said) return {kind: "said", text: said, latency_s: S.took[k]};
      if (r.input) return {kind: "skipped"};
      return {kind: "self"};
    }
    function next() {
      if (S.finished) {
        if (live) K.flip(box, 0);
        return;
      }
      var g = given(S.k);
      settle(S.k, g, g.text);
    }
    function enter() {
      if (!S.built) return;
      var now = Date.now();
      if (now - S.lastEnter < 350) return;   /* Enter can come twice: the page's and Omnia's */
      S.lastEnter = now;
      next();
    }
    /* Reveal part k (on Ask with its clip), report it, and ask the next one. */
    function settle(k, report, label) {
      if (S.done[k] || S.finished) return;
      S.done[k] = true;
      var r = rows[k], p = S.parts[k];
      r.ask.textContent = "";
      r.model.textContent = "";
      var line = K.el(r.model, "div", "ie-step-line");
      r.mark = K.el(line, "span", "ie-mark");
      K.el(line, "span", "ie-step-said-model", p.text);
      if (o.clips[k]) {
        var again = K.button(line, "ie-play ie-play-part", "▶", function () { playClip(k); });
        again.setAttribute("aria-label", "Play part " + (k + 1));
      }
      if (label) K.el(r.model, "div", "ie-step-said", "“" + label + "”");
      if (S.data && S.data.graded) {
        r.score = K.el(line, "span", "ie-score ie-pending", W.scoring || "…");
      }
      if (!shadow) playClip(k);
      S.k = k + 1;
      S.finished = S.k >= S.parts.length;
      paint();
      if (S.finished) finishedLine();
      if (S.data) send("part", report, k);
    }
    function showAll() {
      if (S.finished) return;
      for (var k = S.k; k < S.parts.length; k++) {
        S.done[k] = true;
        rows[k].ask.textContent = "";
        K.el(rows[k].model, "div", "ie-step-line", S.parts[k].text);
      }
      S.finished = true;
      paint();
      finishedLine();
      if (S.data) send("finish", null, -1);
    }
    function finishedLine() {
      parts.final.textContent = W.done;
      parts.final.classList.remove("ie-hide");
    }
    function playClip(k) {
      if (player) player.stop();
      player = o.clips[k] ? A.play([o.clips[k]], {}) : null;
    }

    /* ---- Omnia: scores ------------------------------------------------------------------ */
    function send(op, report, k) {
      if (!live) return;
      var data = report || {};
      if (report) {
        data.card_id = S.data.card_id;
        data.k = k;
      }
      try {
        pycmd("omnia:" + JSON.stringify({plugin: "step_through", op: op, data: data}), apply);
      } catch (e) { /* the walk goes on unscored */ }
    }
    function apply(reply) {
      if (!reply || !reply.ok || !box.isConnected) return;
      var part = reply.part, r = part && rows[part.k];
      if (r && r.mark) {
        r.mark.textContent = part.symbol || "";
        r.mark.className = "ie-mark ie-s-" + (part.mark || "none");
      }
      if (r && r.score) {
        r.score.textContent = part.percent || "";
        r.score.className = "ie-score ie-s-" + (part.mark || "none");
      }
      if (reply.final) {
        parts.final.textContent = reply.final.words;
        parts.final.className = "ie-step-final ie-scored";
      }
    }

    /* ---- Omnia hands this page its parts -------------------------------------------------- */
    function take(d) {
      if (!d || d.side !== "question" || !box.isConnected) return;
      var m = K.card();
      if (m && String(d.card_id) !== String(m.card_id)) return;
      if (S.k > 0 || S.done.length) return;   /* already walking: keep what is on screen */
      var listed = (d.parts || []).filter(function (p) { return p && p.text; });
      if (listed.length < 2) return;
      S.data = d;
      Object.keys(d.labels || {}).forEach(function (key) {
        if (d.labels[key]) W[key] = d.labels[key];
      });
      S.parts = listed;
      build();
    }
    function voice(d) {
      if (!S.built || !box.isConnected || !S.data) return;
      if (d.card_id !== undefined && String(d.card_id) !== String(S.data.card_id)) return;
      if (S.finished) {
        if (d.understood) K.flip(box, 0);   /* "next" once more: the back */
        return;
      }
      var k = S.k, p = S.parts[k];
      if (p.form === "choice" && !shadow) {
        if (d.understood && d.index !== null && d.index !== undefined) pick(k, d.index);
        else if (d.dont_know) settle(k, {kind: "skipped"});
        return;
      }
      if (d.partial) {
        if (d.answer) heard(k, d.answer, d.latency_s);
        return;
      }
      if (!d.understood) return;
      if (d.dont_know && !plain(S.heard[k])) {
        settle(k, {kind: "skipped"});
        return;
      }
      if (d.answer && !d.dont_know) heard(k, d.answer, d.latency_s);
      var g = given(k);
      settle(k, g, g.text);
    }
    window.ivStep = {
      enter: enter,
      next: next,
      key: function (e) {
        if (!S.built || !box.isConnected || e.ctrlKey || e.metaKey || e.altKey) return;
        var tag = e.target && e.target.tagName;
        if (tag === "INPUT" || tag === "TEXTAREA") return;
        if (e.key === "ArrowRight" || e.key === "n" || e.key === "N") {
          if (e.preventDefault) e.preventDefault();
          next();
        }
      },
      omnia: take,
      voice: voice
    };
    window.ivVoice = function (d) { if (window.ivStep) window.ivStep.voice(d); };
    if (!window.ivStepListening) {
      window.ivStepListening = true;
      document.addEventListener("keydown", function (e) {
        if (window.ivStep) window.ivStep.key(e);
      });
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStep) window.ivStep.omnia(ev.detail || {});
      });
    }
    if (!window.ivVoiceListening) {
      window.ivVoiceListening = true;
      document.addEventListener("omnia-voice", function (ev) {
        if (window.ivVoice) window.ivVoice(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaCard) take(window.omniaStep);
    return {
      start: function () { if (!S.built && S.parts.length >= 2) build(); },
      active: function () { return S.built; },
      replay: function () { playClip(Math.min(S.k, S.parts.length - 1)); }
    };
  }
  return {walk: walk};
})();
/* ielts-step:end */
</script>
<script>
/* Shadow front: the model answer to shadow, its text blurred (tap it, or Show the text). An
   answer with no Parts plays whole: say it after the model, twice, at its speed. An answer with
   Parts and a clip for each is shadowed part by part: a part plays, you say it after it, then →
   (with Omnia, also "next") reveals it and plays the next. With Omnia's Step-through, Voice
   Answer scores each part as you say it. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, P = window.IELTSSpeaking;
  var T = window.IELTSStep, root = document.getElementById("ie-card");
  var play = document.getElementById("ie-play"), show = document.getElementById("ie-show");
  var text = document.getElementById("ie-text"), steps = document.getElementById("ie-step");
  var how = document.getElementById("ie-how");
  if (!K || !A || !P || !T || !root || !play || !show || !text || !steps || !how) return;
  var whole = A.clips("answer"), parts = A.clips("parts"), texts = K.parts(K.raw("parts"));
  A.aiVoice(document.getElementById("ie-ai"), whole.concat(parts));
  function reveal() {
    text.classList.remove("ie-blur");
    show.classList.add("ie-hide");
  }
  show.addEventListener("click", reveal);
  text.addEventListener("click", reveal);
  var walk = T.walk({box: steps, mode: "shadow", texts: texts, clips: parts, how: how,
    started: function () {
      text.classList.add("ie-hide");
      show.classList.add("ie-hide");
    }});
  function run() {
    if (whole.length) A.play(whole, {});
  }
  A.replayWith(function () {
    if (walk.active()) walk.replay();
    else run();
  });
  play.addEventListener("click", run);
  setTimeout(function () {
    if (!root.isConnected || walk.active()) return;
    if (!K.live() && texts.length > 1 && parts.length === texts.length) walk.start();
    else run();
  }, CFG.START_DELAY_MS);
})();
</script>
{{/Answer audio}}
```

```html back
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
<div class="ie ie-speaking ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Speaking</span><span class="ie-chip ie-kind">Shadow</span>{{#Part}}<span class="ie-chip">Part {{Part}}</span>{{/Part}}
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}<span class="omnia-slot" data-omnia="thread_view"></span>
  </div>
  {{#Prompt}}<div class="ie-context">{{Prompt}}</div>{{/Prompt}}
  <div class="ie-verdict ie-hide" id="ie-verdict"></div>
  <div class="ie-label">What the model says</div>
  <div class="ie-model" id="ie-model">{{Answer}}</div>
  <div class="ie-row"><button type="button" class="ie-play" id="ie-play" data-aud="answer">▶ Again</button><span class="ie-status">Once more, a little faster: match its stress</span></div>
  <details class="ie-fold ie-hide" id="ie-said"><summary>What you said</summary><div class="ie-fold-body"><ol class="ie-said-list"></ol></div></details>
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Again: you could not keep up · Good: with its rhythm and stress · Easy: from the sound alone.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-answer">{{Answer}}</div><div id="ie-d-parts">{{Parts}}</div><div id="ie-d-keyphrases">{{KeyPhrases}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="answer">{{Answer audio}}</span><span data-aud="parts">{{Parts audio}}</span></div>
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
</script>
<script>
/* ielts-speaking:begin */
/* IELTS Speaking: what the Speaking cards share. Copy this block byte for byte into every side
   of every IELTS Speaking card template, right after the kit (ielts-kit), the audio player
   (ielts-audio) and, on the Exam, the shell (ielts-shell). Fields are read through the kit,
   from the side's hidden data block. A || field (Bullets, KeyPhrases, Parts, RunCues,
   FollowUps) is a list; an Exam's FollowUps labels each question with its part: P1: lines, one
   P2: <the card> · <a point> · <a point>, then P3: lines. */
window.IELTSSpeaking = (function () {
  var K = window.IELTSKit, P = {};
  var MARKS = {ok: "ie-s-ok", half: "ie-s-half", miss: "ie-s-miss"};

  /* The Topic chip in words: "morning-routine" reads "morning routine". */
  P.topic = function (chip) {
    if (chip) chip.textContent = String(chip.textContent).replace(/[-_]+/g, " ").trim();
  };
  /* items as the rows of the list el (each with the class cls); the rows. */
  P.list = function (el, items, cls) {
    if (!el) return [];
    el.textContent = "";
    return items.map(function (item) { return K.el(el, "li", cls || "", item); });
  };
  /* The phrases as chips in el. */
  P.chips = function (el, phrases) {
    if (!el) return;
    el.textContent = "";
    phrases.forEach(function (phrase) { K.el(el, "span", "ie-phrase", phrase); });
  };
  /* Part k's badge: 1 to 20 circled, then (21). */
  P.badge = function (k) {
    return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")";
  };
  /* A model answer in el: texts are its parts (its Parts, or the whole Answer as one), each with
     its badge when there are two or more, the phrases marked (ie-keyphrase), and a play button
     for part k when play is given and clips[k] exists. One {row, mark, text} per part. */
  P.model = function (el, texts, phrases, clips, play) {
    el.textContent = "";
    var many = texts.length > 1;
    return texts.map(function (text, k) {
      var row = K.el(el, "div", many ? "ie-part ie-parted" : "ie-part");
      if (many) K.el(row, "span", "ie-num", P.badge(k));
      var mark = K.el(row, "span", "ie-mark");
      var body = K.el(row, "span", "ie-part-text", text);
      phrases.forEach(function (phrase) { K.mark(body, phrase, "ie-keyphrase"); });
      if (play && clips && clips[k]) {
        var b = K.button(row, "ie-play ie-play-part", "▶", function () { play(k); });
        b.setAttribute("aria-label", "Play part " + (k + 1));
      }
      return {row: row, mark: mark, text: body};
    });
  };
  /* Omnia's scores on the rows model() drew (parts: Step-through's answer side): each part's
     mark, its key phrases said or missed, its share. */
  P.scored = function (rows, parts) {
    parts.forEach(function (p, k) {
      var r = rows[k];
      if (!r || !p) return;
      r.mark.textContent = p.symbol || "";
      r.mark.className = "ie-mark " + (MARKS[p.mark] || "");
      if (p.phrases && p.phrases.length) {
        K.unmark(r.text, "ie-keyphrase");
        p.phrases.forEach(function (x) {
          K.mark(r.text, x.phrase, x.said ? "ie-said" : "ie-missed");
        });
      }
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(r.row, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
  };
  /* What was said for each part, in box (a <details> with an <ol>), in words (Omnia's labels:
     you_said, skipped, not_scored). */
  P.said = function (box, parts, words) {
    if (!box) return;
    var w = words || {}, list = box.querySelector("ol"), head = box.querySelector("summary");
    if (head && w.you_said) head.textContent = w.you_said;
    list.textContent = "";
    parts.forEach(function (p, k) {
      var li = K.el(list, "li", "ie-said-item");
      K.el(li, "span", "ie-num", P.badge(k));
      var none = p.score === null ? w.not_scored || "(not scored)" : w.skipped || "(skipped)";
      K.el(li, p.heard ? "span" : "em", "ie-said-text", p.heard ? "“" + p.heard + "”" : none);
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(li, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
    box.classList.remove("ie-hide");
  };
  /* A back's part scores: run(payload) with Step-through's answer side for the card on screen
     (window.omniaStep, or its omnia-step event). The listener is Interview Speaking's
     (window.ivStepBack, one per page), so a page that showed either note type's backs hands
     it to the back on screen. */
  P.stepBack = function (run) {
    function take(o) {
      if (!o || o.side !== "answer") return;
      var m = K.card();
      if (m && String(o.card_id) !== String(m.card_id)) return;
      if ((o.parts || []).filter(function (p) { return p && p.text; }).length < 2) return;
      run(o);
    }
    window.ivStepBack = {omnia: take};
    if (!window.ivStepBackListening) {
      window.ivStepBackListening = true;
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
  };
  /* Which of items this review shows, the same on every redraw of it: drawn from the card (else
     the note's ID), the review count and salt. -1 when there are none. */
  P.pick = function (items, salt) {
    if (!items.length) return -1;
    var m = K.card(), reps = m && typeof m.reps === "number" ? m.reps : 0;
    var seed = (m ? m.card_id : K.raw("id")) + "|" + salt + "|" + reps, h = 2166136261 >>> 0;
    for (var i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h % items.length;
  };
  /* An Exam's FollowUps as its questions, in order: {part, text, cue, points}. "P2: Describe a
     park · where it is · why you go" reads part 2, cue "Describe a park" and the points after
     it; a line with no label keeps the part of the line before it (Part 1 at first). */
  P.exam = function (text) {
    var part = 1;
    return K.parts(text).map(function (line) {
      var m = /^P([1-3])\s*:\s*([\s\S]*)$/i.exec(line);
      if (m) {
        part = parseInt(m[1], 10);
        line = m[2].trim();
      }
      var bits = part === 2 ? line.split(/\s*·\s*/).filter(Boolean) : [line];
      return {part: part, text: line, cue: bits[0] || line, points: bits.slice(1)};
    });
  };
  return P;
})();
/* ielts-speaking:end */
</script>
<script>
/* Shadow back: the model answer, part by part when it has Parts (▶ for each part with a clip),
   its key phrases marked, and ▶ for the whole. With Omnia's Step-through, each part gets its
   mark (✓ ◐ ✗), the card's score shows on top, and What you said lists each part. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, P = window.IELTSSpeaking;
  var root = document.getElementById("ie-card"), model = document.getElementById("ie-model");
  var play = document.getElementById("ie-play"), verdict = document.getElementById("ie-verdict");
  if (!K || !A || !P || !root || !model || !play || !verdict) return;
  var texts = K.parts(K.raw("parts")), whole = A.clips("answer"), parts = A.clips("parts");
  A.aiVoice(document.getElementById("ie-ai"), whole.concat(parts));
  var rows = P.model(model, texts.length > 1 ? texts : [K.raw("answer")],
    K.parts(K.raw("keyphrases")), parts, function (k) { A.play([parts[k]], {}); });
  function run() {
    if (whole.length) A.play(whole, {});
  }
  A.replayWith(run);
  play.addEventListener("click", run);
  if (!whole.length) play.classList.add("ie-hide");
  P.stepBack(function (o) {
    if (!root.isConnected) return;
    P.scored(rows, o.parts);
    if (o.final && o.final.words) {
      verdict.textContent = o.final.words;
      verdict.classList.remove("ie-hide");
    }
    if (o.graded) P.said(document.getElementById("ie-said"), o.parts, o.labels);
  });
})();
</script>
```

### Talk

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    START_DELAY_MS: 300,      // the examiner reads the card this long after it shows
    PREP_SECONDS: 60,         // the minute to prepare, as in the test
    TALK_SECONDS: 120,        // the examiner stops you after this long
    KEEP_GOING_SECONDS: 90,   // the bar is amber until then: keep talking
    LONG_ENOUGH_SECONDS: 105, // and green from then: a full answer
    CUES_FOR_REVIEWS: 3,      // the run cues show open on this many first reviews
    AV_LEAD_IN_MS: 300,       // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,         // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300     // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#Bullets}}
<div class="ie ie-speaking ie-talk" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Speaking</span><span class="ie-chip ie-kind">Part 2 · Talk</span>{{#Topic}}<span class="ie-chip" id="ie-topic">{{Topic}}</span>{{/Topic}}
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}<span class="omnia-slot" data-omnia="thread_view"></span>
  </div>
  <div class="ie-cuecard"><div class="ie-cue-title">{{Prompt}}</div><div class="ie-label">You should say</div><ul class="ie-bullets" id="ie-bullets"></ul></div>
  <div class="ie-row"><button type="button" class="ie-play" id="ie-play" data-aud="prompt">▶ Examiner</button><span class="ie-phase" id="ie-phase">Prepare</span><span class="ie-status" id="ie-status">One minute: notes for each point</span></div>
  <textarea class="ie-notes" id="ie-notes" rows="3" placeholder="Notes: a word or two for each point"></textarea>
  <details class="ie-fold" id="ie-cues-fold"><summary>Run cues</summary><div class="ie-fold-body"><ol class="ie-cues" id="ie-cues"></ol></div></details>
  <div class="ie-track"><div class="ie-fill" id="ie-fill"></div></div>
  <div class="ie-row"><span class="ie-spacer"></span><button type="button" class="ie-btn ie-primary" id="ie-go">Start talking ▸</button></div>
  <div class="ie-foot"><span id="ie-how">One minute to prepare, then talk until the examiner stops you at two minutes. Flip when you stop.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-bullets">{{Bullets}}</div><div id="ie-d-runcues">{{RunCues}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="prompt">{{Prompt audio}}</span></div>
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
</script>
<script>
/* ielts-speaking:begin */
/* IELTS Speaking: what the Speaking cards share. Copy this block byte for byte into every side
   of every IELTS Speaking card template, right after the kit (ielts-kit), the audio player
   (ielts-audio) and, on the Exam, the shell (ielts-shell). Fields are read through the kit,
   from the side's hidden data block. A || field (Bullets, KeyPhrases, Parts, RunCues,
   FollowUps) is a list; an Exam's FollowUps labels each question with its part: P1: lines, one
   P2: <the card> · <a point> · <a point>, then P3: lines. */
window.IELTSSpeaking = (function () {
  var K = window.IELTSKit, P = {};
  var MARKS = {ok: "ie-s-ok", half: "ie-s-half", miss: "ie-s-miss"};

  /* The Topic chip in words: "morning-routine" reads "morning routine". */
  P.topic = function (chip) {
    if (chip) chip.textContent = String(chip.textContent).replace(/[-_]+/g, " ").trim();
  };
  /* items as the rows of the list el (each with the class cls); the rows. */
  P.list = function (el, items, cls) {
    if (!el) return [];
    el.textContent = "";
    return items.map(function (item) { return K.el(el, "li", cls || "", item); });
  };
  /* The phrases as chips in el. */
  P.chips = function (el, phrases) {
    if (!el) return;
    el.textContent = "";
    phrases.forEach(function (phrase) { K.el(el, "span", "ie-phrase", phrase); });
  };
  /* Part k's badge: 1 to 20 circled, then (21). */
  P.badge = function (k) {
    return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")";
  };
  /* A model answer in el: texts are its parts (its Parts, or the whole Answer as one), each with
     its badge when there are two or more, the phrases marked (ie-keyphrase), and a play button
     for part k when play is given and clips[k] exists. One {row, mark, text} per part. */
  P.model = function (el, texts, phrases, clips, play) {
    el.textContent = "";
    var many = texts.length > 1;
    return texts.map(function (text, k) {
      var row = K.el(el, "div", many ? "ie-part ie-parted" : "ie-part");
      if (many) K.el(row, "span", "ie-num", P.badge(k));
      var mark = K.el(row, "span", "ie-mark");
      var body = K.el(row, "span", "ie-part-text", text);
      phrases.forEach(function (phrase) { K.mark(body, phrase, "ie-keyphrase"); });
      if (play && clips && clips[k]) {
        var b = K.button(row, "ie-play ie-play-part", "▶", function () { play(k); });
        b.setAttribute("aria-label", "Play part " + (k + 1));
      }
      return {row: row, mark: mark, text: body};
    });
  };
  /* Omnia's scores on the rows model() drew (parts: Step-through's answer side): each part's
     mark, its key phrases said or missed, its share. */
  P.scored = function (rows, parts) {
    parts.forEach(function (p, k) {
      var r = rows[k];
      if (!r || !p) return;
      r.mark.textContent = p.symbol || "";
      r.mark.className = "ie-mark " + (MARKS[p.mark] || "");
      if (p.phrases && p.phrases.length) {
        K.unmark(r.text, "ie-keyphrase");
        p.phrases.forEach(function (x) {
          K.mark(r.text, x.phrase, x.said ? "ie-said" : "ie-missed");
        });
      }
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(r.row, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
  };
  /* What was said for each part, in box (a <details> with an <ol>), in words (Omnia's labels:
     you_said, skipped, not_scored). */
  P.said = function (box, parts, words) {
    if (!box) return;
    var w = words || {}, list = box.querySelector("ol"), head = box.querySelector("summary");
    if (head && w.you_said) head.textContent = w.you_said;
    list.textContent = "";
    parts.forEach(function (p, k) {
      var li = K.el(list, "li", "ie-said-item");
      K.el(li, "span", "ie-num", P.badge(k));
      var none = p.score === null ? w.not_scored || "(not scored)" : w.skipped || "(skipped)";
      K.el(li, p.heard ? "span" : "em", "ie-said-text", p.heard ? "“" + p.heard + "”" : none);
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(li, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
    box.classList.remove("ie-hide");
  };
  /* A back's part scores: run(payload) with Step-through's answer side for the card on screen
     (window.omniaStep, or its omnia-step event). The listener is Interview Speaking's
     (window.ivStepBack, one per page), so a page that showed either note type's backs hands
     it to the back on screen. */
  P.stepBack = function (run) {
    function take(o) {
      if (!o || o.side !== "answer") return;
      var m = K.card();
      if (m && String(o.card_id) !== String(m.card_id)) return;
      if ((o.parts || []).filter(function (p) { return p && p.text; }).length < 2) return;
      run(o);
    }
    window.ivStepBack = {omnia: take};
    if (!window.ivStepBackListening) {
      window.ivStepBackListening = true;
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
  };
  /* Which of items this review shows, the same on every redraw of it: drawn from the card (else
     the note's ID), the review count and salt. -1 when there are none. */
  P.pick = function (items, salt) {
    if (!items.length) return -1;
    var m = K.card(), reps = m && typeof m.reps === "number" ? m.reps : 0;
    var seed = (m ? m.card_id : K.raw("id")) + "|" + salt + "|" + reps, h = 2166136261 >>> 0;
    for (var i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h % items.length;
  };
  /* An Exam's FollowUps as its questions, in order: {part, text, cue, points}. "P2: Describe a
     park · where it is · why you go" reads part 2, cue "Describe a park" and the points after
     it; a line with no label keeps the part of the line before it (Part 1 at first). */
  P.exam = function (text) {
    var part = 1;
    return K.parts(text).map(function (line) {
      var m = /^P([1-3])\s*:\s*([\s\S]*)$/i.exec(line);
      if (m) {
        part = parseInt(m[1], 10);
        line = m[2].trim();
      }
      var bits = part === 2 ? line.split(/\s*·\s*/).filter(Boolean) : [line];
      return {part: part, text: line, cue: bits[0] || line, points: bits.slice(1)};
    });
  };
  return P;
})();
/* ielts-speaking:end */
</script>
<script>
/* Talk front: Part 2 on the test's clock. The cue card, read by the examiner (▶ or R reads it
   again); a minute to prepare, notes in the box, the run cues open on the first reviews; then
   talk until the examiner stops you at two minutes: the bar is amber while you should keep
   going and green once the answer is long enough. Start talking ▸ (or Enter) ends the minute
   early. With Omnia, record the talk with Voice Answer (its 🎤); flip when you stop. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, P = window.IELTSSpeaking;
  var root = document.getElementById("ie-card"), play = document.getElementById("ie-play");
  var phase = document.getElementById("ie-phase"), status = document.getElementById("ie-status");
  var clock = document.getElementById("ie-clock"), fill = document.getElementById("ie-fill");
  var go = document.getElementById("ie-go"), fold = document.getElementById("ie-cues-fold");
  if (!K || !A || !P || !root || !play || !phase || !status || !clock || !fill || !go ||
      !fold) return;
  P.topic(document.getElementById("ie-topic"));
  P.list(document.getElementById("ie-bullets"), K.parts(K.raw("bullets")));
  var cues = K.parts(K.raw("runcues")), m = K.card();
  P.list(document.getElementById("ie-cues"), cues);
  if (!cues.length) fold.classList.add("ie-hide");
  else if (m && typeof m.reps === "number" && m.reps < CFG.CUES_FOR_REVIEWS) fold.open = true;
  var asked = A.clips("prompt");
  A.aiVoice(document.getElementById("ie-ai"), asked);
  function run() {
    if (asked.length) A.play(asked, {});
  }
  A.replayWith(run);
  play.addEventListener("click", run);
  if (!asked.length) play.classList.add("ie-hide");
  var state = {key: K.key(), talk: 0};
  K.save(state);
  var prep = K.clock(clock, CFG.PREP_SECONDS, {prefix: "Prepare ", amberMs: 10000, up: talk});
  function talk() {
    if (state.talk || !root.isConnected) return;
    prep.stop();
    state.talk = Date.now();
    K.save(state);
    root.classList.add("ie-talking");
    phase.textContent = "Talk";
    go.classList.add("ie-hide");
    status.textContent = K.live() ? "Record it with Voice Answer's 🎤; press it again when you stop" :
      "Talk aloud; flip the card when you stop";
    K.clock(clock, CFG.TALK_SECONDS, {prefix: "Talk ", up: function () {
      status.textContent = "Two minutes: the examiner stops you here. Flip the card.";
    }});
    bar();
  }
  function bar() {
    if (!root.isConnected) return;
    var s = (Date.now() - state.talk) / 1000, share = Math.min(1, s / CFG.TALK_SECONDS);
    fill.style.width = (share * 100).toFixed(1) + "%";
    fill.className = "ie-fill" + (s < CFG.KEEP_GOING_SECONDS ? " ie-keep" :
      s >= CFG.LONG_ENOUGH_SECONDS ? " ie-enough" : "");
    if (share < 1) setTimeout(bar, 1000);
  }
  go.addEventListener("click", talk);
  K.keys(root, function (key) {
    if (key !== "Enter" || state.talk) return false;
    talk();
    return true;
  });
  setTimeout(function () {
    if (root.isConnected) run();
  }, CFG.START_DELAY_MS);
})();
</script>
{{/Bullets}}
```

```html back
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    SHORT_SECONDS: 60,        // a talk under this is too short (Again, by hand)
    LONG_ENOUGH_SECONDS: 105, // from this long it is a full answer (Good, with every point)
    AV_LEAD_IN_MS: 300,       // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,         // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300     // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
<div class="ie ie-speaking ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Speaking</span><span class="ie-chip ie-kind">Part 2 · Talk</span>{{#Topic}}<span class="ie-chip" id="ie-topic">{{Topic}}</span>{{/Topic}}
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}<span class="omnia-slot" data-omnia="thread_view"></span>
  </div>
  <div class="ie-question ie-small">{{Prompt}}</div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-label">A model talk, part by part</div>
  <div class="ie-model" id="ie-model">{{Answer}}</div>
  <div class="ie-row"><button type="button" class="ie-play" id="ie-play" data-aud="parts">▶ Model</button><span class="ie-status">R plays it again</span></div>
  {{#KeyPhrases}}<div class="ie-label">Key phrases to use</div><div class="ie-phrases" id="ie-phrases"></div>{{/KeyPhrases}}
  {{#FollowUps}}<div class="ie-label">Rounding off: answer it aloud</div><div class="ie-question" id="ie-round"></div>{{/FollowUps}}
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Again: under a minute · Hard: to 1:45 · Good: to 2:00 with every point · Easy: fluent to the stop.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-answer">{{Answer}}</div><div id="ie-d-parts">{{Parts}}</div><div id="ie-d-keyphrases">{{KeyPhrases}}</div><div id="ie-d-followups">{{FollowUps}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="answer">{{Answer audio}}</span><span data-aud="parts">{{Parts audio}}</span></div>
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
</script>
<script>
/* ielts-speaking:begin */
/* IELTS Speaking: what the Speaking cards share. Copy this block byte for byte into every side
   of every IELTS Speaking card template, right after the kit (ielts-kit), the audio player
   (ielts-audio) and, on the Exam, the shell (ielts-shell). Fields are read through the kit,
   from the side's hidden data block. A || field (Bullets, KeyPhrases, Parts, RunCues,
   FollowUps) is a list; an Exam's FollowUps labels each question with its part: P1: lines, one
   P2: <the card> · <a point> · <a point>, then P3: lines. */
window.IELTSSpeaking = (function () {
  var K = window.IELTSKit, P = {};
  var MARKS = {ok: "ie-s-ok", half: "ie-s-half", miss: "ie-s-miss"};

  /* The Topic chip in words: "morning-routine" reads "morning routine". */
  P.topic = function (chip) {
    if (chip) chip.textContent = String(chip.textContent).replace(/[-_]+/g, " ").trim();
  };
  /* items as the rows of the list el (each with the class cls); the rows. */
  P.list = function (el, items, cls) {
    if (!el) return [];
    el.textContent = "";
    return items.map(function (item) { return K.el(el, "li", cls || "", item); });
  };
  /* The phrases as chips in el. */
  P.chips = function (el, phrases) {
    if (!el) return;
    el.textContent = "";
    phrases.forEach(function (phrase) { K.el(el, "span", "ie-phrase", phrase); });
  };
  /* Part k's badge: 1 to 20 circled, then (21). */
  P.badge = function (k) {
    return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")";
  };
  /* A model answer in el: texts are its parts (its Parts, or the whole Answer as one), each with
     its badge when there are two or more, the phrases marked (ie-keyphrase), and a play button
     for part k when play is given and clips[k] exists. One {row, mark, text} per part. */
  P.model = function (el, texts, phrases, clips, play) {
    el.textContent = "";
    var many = texts.length > 1;
    return texts.map(function (text, k) {
      var row = K.el(el, "div", many ? "ie-part ie-parted" : "ie-part");
      if (many) K.el(row, "span", "ie-num", P.badge(k));
      var mark = K.el(row, "span", "ie-mark");
      var body = K.el(row, "span", "ie-part-text", text);
      phrases.forEach(function (phrase) { K.mark(body, phrase, "ie-keyphrase"); });
      if (play && clips && clips[k]) {
        var b = K.button(row, "ie-play ie-play-part", "▶", function () { play(k); });
        b.setAttribute("aria-label", "Play part " + (k + 1));
      }
      return {row: row, mark: mark, text: body};
    });
  };
  /* Omnia's scores on the rows model() drew (parts: Step-through's answer side): each part's
     mark, its key phrases said or missed, its share. */
  P.scored = function (rows, parts) {
    parts.forEach(function (p, k) {
      var r = rows[k];
      if (!r || !p) return;
      r.mark.textContent = p.symbol || "";
      r.mark.className = "ie-mark " + (MARKS[p.mark] || "");
      if (p.phrases && p.phrases.length) {
        K.unmark(r.text, "ie-keyphrase");
        p.phrases.forEach(function (x) {
          K.mark(r.text, x.phrase, x.said ? "ie-said" : "ie-missed");
        });
      }
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(r.row, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
  };
  /* What was said for each part, in box (a <details> with an <ol>), in words (Omnia's labels:
     you_said, skipped, not_scored). */
  P.said = function (box, parts, words) {
    if (!box) return;
    var w = words || {}, list = box.querySelector("ol"), head = box.querySelector("summary");
    if (head && w.you_said) head.textContent = w.you_said;
    list.textContent = "";
    parts.forEach(function (p, k) {
      var li = K.el(list, "li", "ie-said-item");
      K.el(li, "span", "ie-num", P.badge(k));
      var none = p.score === null ? w.not_scored || "(not scored)" : w.skipped || "(skipped)";
      K.el(li, p.heard ? "span" : "em", "ie-said-text", p.heard ? "“" + p.heard + "”" : none);
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(li, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
    box.classList.remove("ie-hide");
  };
  /* A back's part scores: run(payload) with Step-through's answer side for the card on screen
     (window.omniaStep, or its omnia-step event). The listener is Interview Speaking's
     (window.ivStepBack, one per page), so a page that showed either note type's backs hands
     it to the back on screen. */
  P.stepBack = function (run) {
    function take(o) {
      if (!o || o.side !== "answer") return;
      var m = K.card();
      if (m && String(o.card_id) !== String(m.card_id)) return;
      if ((o.parts || []).filter(function (p) { return p && p.text; }).length < 2) return;
      run(o);
    }
    window.ivStepBack = {omnia: take};
    if (!window.ivStepBackListening) {
      window.ivStepBackListening = true;
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
  };
  /* Which of items this review shows, the same on every redraw of it: drawn from the card (else
     the note's ID), the review count and salt. -1 when there are none. */
  P.pick = function (items, salt) {
    if (!items.length) return -1;
    var m = K.card(), reps = m && typeof m.reps === "number" ? m.reps : 0;
    var seed = (m ? m.card_id : K.raw("id")) + "|" + salt + "|" + reps, h = 2166136261 >>> 0;
    for (var i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h % items.length;
  };
  /* An Exam's FollowUps as its questions, in order: {part, text, cue, points}. "P2: Describe a
     park · where it is · why you go" reads part 2, cue "Describe a park" and the points after
     it; a line with no label keeps the part of the line before it (Part 1 at first). */
  P.exam = function (text) {
    var part = 1;
    return K.parts(text).map(function (line) {
      var m = /^P([1-3])\s*:\s*([\s\S]*)$/i.exec(line);
      if (m) {
        part = parseInt(m[1], 10);
        line = m[2].trim();
      }
      var bits = part === 2 ? line.split(/\s*·\s*/).filter(Boolean) : [line];
      return {part: part, text: line, cue: bits[0] || line, points: bits.slice(1)};
    });
  };
  return P;
})();
/* ielts-speaking:end */
</script>
<script>
/* Talk back: how long you talked (from Start talking to the flip), the model talk part by part
   with its key phrases marked (▶ for each part, ▶ Model for all of it), and one rounding-off
   question to answer aloud, as the examiner asks it after the talk; it stays the same on a
   redraw of this review. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, P = window.IELTSSpeaking;
  var root = document.getElementById("ie-card"), model = document.getElementById("ie-model");
  var play = document.getElementById("ie-play"), verdict = document.getElementById("ie-verdict");
  if (!K || !A || !P || !root || !model || !play || !verdict) return;
  P.topic(document.getElementById("ie-topic"));
  var texts = K.parts(K.raw("parts")), parts = A.clips("parts"), whole = A.clips("answer");
  var all = parts.length ? parts : whole;
  A.aiVoice(document.getElementById("ie-ai"), all);
  P.model(model, texts.length > 1 ? texts : [K.raw("answer")], K.parts(K.raw("keyphrases")),
    parts, function (k) { A.play([parts[k]], {}); });
  P.chips(document.getElementById("ie-phrases"), K.parts(K.raw("keyphrases")));
  function run() {
    if (all.length) A.play(all, {});
  }
  A.replayWith(run);
  play.addEventListener("click", run);
  if (!all.length) play.classList.add("ie-hide");
  var asks = K.parts(K.raw("followups")), at = P.pick(asks, "round");
  var round = document.getElementById("ie-round");
  if (round && at >= 0) round.textContent = asks[at];
  var state = K.load();
  if (state && state.talk) {
    var s = Math.round((Date.now() - state.talk) / 1000);
    verdict.textContent = "Talked " + K.fmt(s * 1000) + (s < CFG.SHORT_SECONDS ?
      ": under a minute" : s < CFG.LONG_ENOUGH_SECONDS ? ": keep going longer" : "");
    verdict.className = "ie-verdict " + (s < CFG.SHORT_SECONDS ? "ie-wrong" :
      s < CFG.LONG_ENOUGH_SECONDS ? "ie-none" : "ie-good");
  } else {
    verdict.textContent = state ? "Flipped before you started talking" :
      "Grade it by the clock: how long you talked, and whether you covered every point";
    verdict.className = "ie-verdict ie-none";
  }
})();
</script>
```

### Exam

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    MINUTES: 14,              // the test's length when ExamCard holds no number of minutes
    AMBER_MINUTES: 2,         // the clock turns amber with this much time left,
    AMBER_SHARE: 0.15,        // or this share of the time, whichever is less
    START_DELAY_MS: 600,      // the first question comes this long after the card shows
    PART_ONE_SECONDS: 30,     // a guide for a Part 1 answer (the turn clock then counts on in amber)
    PART_THREE_SECONDS: 60,   // and for a Part 3 answer
    PREP_SECONDS: 60,         // Part 2: the minute to prepare,
    TALK_SECONDS: 120,        // then the talk, which the examiner stops at this
    FLIP_AFTER_MS: 800,       // after the last question or I'm done, the card turns over this long after
    AV_LEAD_IN_MS: 300,       // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,         // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300     // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#ExamCard}}
<div class="ie ie-speaking ie-exam" id="ie-exam">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Speaking</span><span class="ie-chip ie-kind">Full test</span>{{#Test}}<span class="ie-chip">{{Test}}</span>{{/Test}}
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}<span class="omnia-slot" data-omnia="band_estimate"></span><span class="omnia-slot" data-omnia="thread_view"></span>
  </div>
  <div class="ie-progress" id="ie-progress"></div>
  <div class="ie-problem ie-hide" id="ie-problem"></div>
  <div class="ie-label" id="ie-phase">The examiner</div>
  <div class="ie-question" id="ie-question"></div>
  <div class="ie-cuecard ie-hide" id="ie-cuecard"><div class="ie-cue-title" id="ie-cue"></div><div class="ie-label">You should say</div><ul class="ie-bullets" id="ie-points"></ul><textarea class="ie-notes" id="ie-notes" rows="3" placeholder="Notes: a word or two for each point"></textarea></div>
  <div class="ie-row"><span class="ie-chip ie-clock" id="ie-turn"></span><span class="ie-spacer"></span><button type="button" class="ie-btn" id="ie-repeat" data-aud="exam">Ask again ↺</button><button type="button" class="ie-btn ie-primary" id="ie-next">Next ▸</button></div>
  <div class="ie-bar"><span class="ie-status" id="ie-status">Answer each question aloud, as to the examiner</span><span class="ie-spacer"></span><button type="button" class="ie-btn" id="ie-finish">I'm done</button></div>
  <div class="ie-result" id="ie-result"></div>
  <div class="ie-foot"><span id="ie-how">Next ▸ (or → or Enter) asks the next question; the bands come after the test. With Omnia, 💬 runs the test as a spoken practice run too.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-examcard">{{ExamCard}}</div><div id="ie-d-followups">{{FollowUps}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="exam">{{Prompt audio}}</span></div>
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
</script>
<script>
/* ielts-speaking:begin */
/* IELTS Speaking: what the Speaking cards share. Copy this block byte for byte into every side
   of every IELTS Speaking card template, right after the kit (ielts-kit), the audio player
   (ielts-audio) and, on the Exam, the shell (ielts-shell). Fields are read through the kit,
   from the side's hidden data block. A || field (Bullets, KeyPhrases, Parts, RunCues,
   FollowUps) is a list; an Exam's FollowUps labels each question with its part: P1: lines, one
   P2: <the card> · <a point> · <a point>, then P3: lines. */
window.IELTSSpeaking = (function () {
  var K = window.IELTSKit, P = {};
  var MARKS = {ok: "ie-s-ok", half: "ie-s-half", miss: "ie-s-miss"};

  /* The Topic chip in words: "morning-routine" reads "morning routine". */
  P.topic = function (chip) {
    if (chip) chip.textContent = String(chip.textContent).replace(/[-_]+/g, " ").trim();
  };
  /* items as the rows of the list el (each with the class cls); the rows. */
  P.list = function (el, items, cls) {
    if (!el) return [];
    el.textContent = "";
    return items.map(function (item) { return K.el(el, "li", cls || "", item); });
  };
  /* The phrases as chips in el. */
  P.chips = function (el, phrases) {
    if (!el) return;
    el.textContent = "";
    phrases.forEach(function (phrase) { K.el(el, "span", "ie-phrase", phrase); });
  };
  /* Part k's badge: 1 to 20 circled, then (21). */
  P.badge = function (k) {
    return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")";
  };
  /* A model answer in el: texts are its parts (its Parts, or the whole Answer as one), each with
     its badge when there are two or more, the phrases marked (ie-keyphrase), and a play button
     for part k when play is given and clips[k] exists. One {row, mark, text} per part. */
  P.model = function (el, texts, phrases, clips, play) {
    el.textContent = "";
    var many = texts.length > 1;
    return texts.map(function (text, k) {
      var row = K.el(el, "div", many ? "ie-part ie-parted" : "ie-part");
      if (many) K.el(row, "span", "ie-num", P.badge(k));
      var mark = K.el(row, "span", "ie-mark");
      var body = K.el(row, "span", "ie-part-text", text);
      phrases.forEach(function (phrase) { K.mark(body, phrase, "ie-keyphrase"); });
      if (play && clips && clips[k]) {
        var b = K.button(row, "ie-play ie-play-part", "▶", function () { play(k); });
        b.setAttribute("aria-label", "Play part " + (k + 1));
      }
      return {row: row, mark: mark, text: body};
    });
  };
  /* Omnia's scores on the rows model() drew (parts: Step-through's answer side): each part's
     mark, its key phrases said or missed, its share. */
  P.scored = function (rows, parts) {
    parts.forEach(function (p, k) {
      var r = rows[k];
      if (!r || !p) return;
      r.mark.textContent = p.symbol || "";
      r.mark.className = "ie-mark " + (MARKS[p.mark] || "");
      if (p.phrases && p.phrases.length) {
        K.unmark(r.text, "ie-keyphrase");
        p.phrases.forEach(function (x) {
          K.mark(r.text, x.phrase, x.said ? "ie-said" : "ie-missed");
        });
      }
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(r.row, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
  };
  /* What was said for each part, in box (a <details> with an <ol>), in words (Omnia's labels:
     you_said, skipped, not_scored). */
  P.said = function (box, parts, words) {
    if (!box) return;
    var w = words || {}, list = box.querySelector("ol"), head = box.querySelector("summary");
    if (head && w.you_said) head.textContent = w.you_said;
    list.textContent = "";
    parts.forEach(function (p, k) {
      var li = K.el(list, "li", "ie-said-item");
      K.el(li, "span", "ie-num", P.badge(k));
      var none = p.score === null ? w.not_scored || "(not scored)" : w.skipped || "(skipped)";
      K.el(li, p.heard ? "span" : "em", "ie-said-text", p.heard ? "“" + p.heard + "”" : none);
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(li, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
    box.classList.remove("ie-hide");
  };
  /* A back's part scores: run(payload) with Step-through's answer side for the card on screen
     (window.omniaStep, or its omnia-step event). The listener is Interview Speaking's
     (window.ivStepBack, one per page), so a page that showed either note type's backs hands
     it to the back on screen. */
  P.stepBack = function (run) {
    function take(o) {
      if (!o || o.side !== "answer") return;
      var m = K.card();
      if (m && String(o.card_id) !== String(m.card_id)) return;
      if ((o.parts || []).filter(function (p) { return p && p.text; }).length < 2) return;
      run(o);
    }
    window.ivStepBack = {omnia: take};
    if (!window.ivStepBackListening) {
      window.ivStepBackListening = true;
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
  };
  /* Which of items this review shows, the same on every redraw of it: drawn from the card (else
     the note's ID), the review count and salt. -1 when there are none. */
  P.pick = function (items, salt) {
    if (!items.length) return -1;
    var m = K.card(), reps = m && typeof m.reps === "number" ? m.reps : 0;
    var seed = (m ? m.card_id : K.raw("id")) + "|" + salt + "|" + reps, h = 2166136261 >>> 0;
    for (var i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h % items.length;
  };
  /* An Exam's FollowUps as its questions, in order: {part, text, cue, points}. "P2: Describe a
     park · where it is · why you go" reads part 2, cue "Describe a park" and the points after
     it; a line with no label keeps the part of the line before it (Part 1 at first). */
  P.exam = function (text) {
    var part = 1;
    return K.parts(text).map(function (line) {
      var m = /^P([1-3])\s*:\s*([\s\S]*)$/i.exec(line);
      if (m) {
        part = parseInt(m[1], 10);
        line = m[2].trim();
      }
      var bits = part === 2 ? line.split(/\s*·\s*/).filter(Boolean) : [line];
      return {part: part, text: line, cue: bits[0] || line, points: bits.slice(1)};
    });
  };
  return P;
})();
/* ielts-speaking:end */
</script>
<script>
/* Speaking Exam front: one whole test from one note, as the examiner runs it: Part 1's
   questions, the Part 2 card (a minute to prepare, notes in the box, then the talk, which the
   examiner stops at two minutes), then Part 3's questions. The examiner's voice asks each one
   (Prompt audio, one clip per question; Ask again ↺ or R asks it again). Answer each aloud; Next
   ▸ (→ or Enter) asks the next question. After the last one, or I'm done, the card turns over
   to rate yourself on the four criteria; nothing is scored here. As each answer starts and ends
   the page says so ("ielts:answer" on document), for Omnia to hear it; without Omnia nothing
   listens. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, S = window.IELTSShell;
  var P = window.IELTSSpeaking, root = document.getElementById("ie-exam");
  var progress = document.getElementById("ie-progress"), problem = document.getElementById("ie-problem");
  var phase = document.getElementById("ie-phase"), question = document.getElementById("ie-question");
  var card = document.getElementById("ie-cuecard"), turn = document.getElementById("ie-turn");
  var repeat = document.getElementById("ie-repeat"), next = document.getElementById("ie-next");
  var result = document.getElementById("ie-result"), how = document.getElementById("ie-how");
  if (!K || !A || !S || !P || !root || !progress || !problem || !phase || !question || !card ||
      !turn || !repeat || !next || !result || !how) return;
  var lines = P.exam(K.raw("followups")), clips = A.clips("exam");
  var voiced = clips.length > 0 && clips.length === lines.length;
  A.aiVoice(document.getElementById("ie-ai"), clips);
  function say(words) {
    problem.textContent = words;
    problem.classList.remove("ie-hide");
  }
  if (!lines.length) say("This exam note lists no questions in FollowUps: rate yourself on the back.");
  else if (clips.length && !voiced) say("Prompt audio does not match the questions: make it again with Smart Notes. Until then, read each question.");
  else if (!clips.length) say("No examiner audio yet: make it with Smart Notes. Until then, read each question.");
  if (!voiced) repeat.classList.add("ie-hide");
  var dots = [], at = -1, stage = "", timer = null, player = null, answering = false;
  lines.forEach(function (line, i) {
    if (!i || line.part !== lines[i - 1].part) {
      K.el(progress, "span", "ie-prog-part", "Part " + line.part);
    }
    dots.push(K.el(progress, "span", "ie-pdot"));
  });
  var sitting = S.sitting({
    root: root, minutes: parseFloat(K.raw("examcard")) || CFG.MINUTES,
    clock: document.getElementById("ie-clock"), amberMinutes: CFG.AMBER_MINUTES,
    amberShare: CFG.AMBER_SHARE, finishAtTimeUp: false,
    button: document.getElementById("ie-finish"), finishLabel: "I'm done ▸",
    checkLabel: "I'm done", flipAfterMs: CFG.FLIP_AFTER_MS,
    collect: function () { return {asked: Math.min(at + 1, lines.length), of: lines.length}; },
    finished: function (state, live) {
      halt();
      root.classList.add("ie-done");
      result.textContent = "Asked " + state.given.asked + " of " + state.given.of + " · " +
        K.fmt(state.elapsed);
      result.className = "ie-result ie-good";
      if (!live) how.textContent = "Flip the card to rate yourself on the four criteria";
    }
  });
  function speaking(on) {
    if (on === answering || typeof CustomEvent !== "function") return;
    answering = on;
    document.dispatchEvent(new CustomEvent("ielts:answer", {detail: {
      on: on, index: at, part: lines[at].part, question: lines[at].text
    }}));
  }
  function halt() {
    speaking(false);
    if (timer) timer.stop();
    if (player) player.stop();
    timer = player = null;
  }
  function paint() {
    dots.forEach(function (dot, i) {
      dot.className = "ie-pdot" + (i < at ? " ie-did" : i === at ? " ie-now" : "");
    });
  }
  /* Question i: the examiner asks it, then it is your turn. */
  function ask(i) {
    halt();
    at = i;
    sitting.changed();
    paint();
    if (i >= lines.length) {
      sitting.finish("button");
      return;
    }
    var line = lines[i], two = line.part === 2;
    phase.textContent = "Part " + line.part + (two ? ": your talk" : ": the examiner asks");
    question.classList.toggle("ie-hide", two);
    card.classList.toggle("ie-hide", !two);
    if (two) {
      document.getElementById("ie-cue").textContent = line.cue;
      P.list(document.getElementById("ie-points"), line.points);
    } else {
      question.textContent = line.text;
    }
    turn.textContent = "";
    next.textContent = two ? "Start talking ▸" : i + 1 < lines.length ? "Next ▸" : "Finish ▸";
    stage = two ? "card" : "asked";
    if (!voiced) {
      answer(line);
      return;
    }
    examiner(i);
  }
  /* The examiner's voice asks question i; your turn begins once it has. */
  function examiner(i) {
    player = A.play([clips[i]], {done: function () {
      player = null;
      if (root.isConnected && at === i && !sitting.state.done) answer(lines[i]);
    }});
  }
  function answer(line) {
    if (line.part === 2) {
      stage = "prepare";
      timer = K.clock(turn, CFG.PREP_SECONDS, {prefix: "Prepare ", amberMs: 10000, up: talk});
      return;
    }
    stage = "answer";
    speaking(true);
    timer = K.clock(turn, line.part === 1 ? CFG.PART_ONE_SECONDS : CFG.PART_THREE_SECONDS,
      {prefix: "⏱ ", soft: true});
  }
  function talk() {
    halt();
    stage = "talk";
    speaking(true);
    next.textContent = at + 1 < lines.length ? "Next ▸" : "Finish ▸";
    timer = K.clock(turn, CFG.TALK_SECONDS, {prefix: "Talk ", up: function () { ask(at + 1); }});
  }
  function forward() {
    if (sitting.state.done || !lines.length || at < 0) return;
    if (lines[at].part === 2 && stage !== "talk") talk();
    else ask(at + 1);
  }
  next.addEventListener("click", forward);
  function again() {
    if (!voiced || at < 0 || at >= lines.length || sitting.state.done) return;
    if (player) player.stop();
    if (stage === "asked" || stage === "card") examiner(at);   /* still being asked */
    else player = A.play([clips[at]], {});
  }
  repeat.addEventListener("click", again);
  A.replayWith(again);
  K.keys(root, function (key) {
    if (key !== "ArrowRight" && key !== "Enter" && key !== "n" && key !== "N") return false;
    if (sitting.state.done || at < 0) return false;   /* handed in: Enter turns it over */
    forward();
    return true;
  });
  if (!lines.length) next.classList.add("ie-hide");
  else setTimeout(function () {
    if (root.isConnected && at < 0) ask(0);
  }, CFG.START_DELAY_MS);
})();
</script>
{{/ExamCard}}
```

```html back
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    TARGET_BAND: 7.5,       // the band you aim for: your mean band against it grades the card
    AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
<div class="ie ie-speaking ie-exam ie-back" id="ie-exam">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Speaking</span><span class="ie-chip ie-kind">Full test</span>{{#Test}}<span class="ie-chip">{{Test}}</span>{{/Test}}
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}<span class="omnia-slot" data-omnia="thread_view"></span>
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-label">Your band, criterion by criterion: tap the one you reached</div>
  <div class="ie-rubric" id="ie-rubric"></div>
  <div class="ie-mean" id="ie-mean"></div>
  <div class="ie-grade" id="ie-grade"></div>
  <div class="omnia-slot" data-omnia="band_estimate"></div>
  {{#Parts}}<details class="ie-fold"><summary>Model answers</summary><div class="ie-fold-body" id="ie-models"></div></details>{{/Parts}}
  <details class="ie-fold"><summary>The questions</summary><div class="ie-fold-body"><ol class="ie-asked" id="ie-asked"></ol></div></details>
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Rate how you spoke; the mean against your target grades the card.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-followups">{{FollowUps}}</div><div id="ie-d-rubric">{{Rubric}}</div><div id="ie-d-parts">{{Parts}}</div><div id="ie-d-keyphrases">{{KeyPhrases}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="exam">{{Prompt audio}}</span><span data-aud="parts">{{Parts audio}}</span></div>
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
</script>
<script>
/* ielts-speaking:begin */
/* IELTS Speaking: what the Speaking cards share. Copy this block byte for byte into every side
   of every IELTS Speaking card template, right after the kit (ielts-kit), the audio player
   (ielts-audio) and, on the Exam, the shell (ielts-shell). Fields are read through the kit,
   from the side's hidden data block. A || field (Bullets, KeyPhrases, Parts, RunCues,
   FollowUps) is a list; an Exam's FollowUps labels each question with its part: P1: lines, one
   P2: <the card> · <a point> · <a point>, then P3: lines. */
window.IELTSSpeaking = (function () {
  var K = window.IELTSKit, P = {};
  var MARKS = {ok: "ie-s-ok", half: "ie-s-half", miss: "ie-s-miss"};

  /* The Topic chip in words: "morning-routine" reads "morning routine". */
  P.topic = function (chip) {
    if (chip) chip.textContent = String(chip.textContent).replace(/[-_]+/g, " ").trim();
  };
  /* items as the rows of the list el (each with the class cls); the rows. */
  P.list = function (el, items, cls) {
    if (!el) return [];
    el.textContent = "";
    return items.map(function (item) { return K.el(el, "li", cls || "", item); });
  };
  /* The phrases as chips in el. */
  P.chips = function (el, phrases) {
    if (!el) return;
    el.textContent = "";
    phrases.forEach(function (phrase) { K.el(el, "span", "ie-phrase", phrase); });
  };
  /* Part k's badge: 1 to 20 circled, then (21). */
  P.badge = function (k) {
    return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")";
  };
  /* A model answer in el: texts are its parts (its Parts, or the whole Answer as one), each with
     its badge when there are two or more, the phrases marked (ie-keyphrase), and a play button
     for part k when play is given and clips[k] exists. One {row, mark, text} per part. */
  P.model = function (el, texts, phrases, clips, play) {
    el.textContent = "";
    var many = texts.length > 1;
    return texts.map(function (text, k) {
      var row = K.el(el, "div", many ? "ie-part ie-parted" : "ie-part");
      if (many) K.el(row, "span", "ie-num", P.badge(k));
      var mark = K.el(row, "span", "ie-mark");
      var body = K.el(row, "span", "ie-part-text", text);
      phrases.forEach(function (phrase) { K.mark(body, phrase, "ie-keyphrase"); });
      if (play && clips && clips[k]) {
        var b = K.button(row, "ie-play ie-play-part", "▶", function () { play(k); });
        b.setAttribute("aria-label", "Play part " + (k + 1));
      }
      return {row: row, mark: mark, text: body};
    });
  };
  /* Omnia's scores on the rows model() drew (parts: Step-through's answer side): each part's
     mark, its key phrases said or missed, its share. */
  P.scored = function (rows, parts) {
    parts.forEach(function (p, k) {
      var r = rows[k];
      if (!r || !p) return;
      r.mark.textContent = p.symbol || "";
      r.mark.className = "ie-mark " + (MARKS[p.mark] || "");
      if (p.phrases && p.phrases.length) {
        K.unmark(r.text, "ie-keyphrase");
        p.phrases.forEach(function (x) {
          K.mark(r.text, x.phrase, x.said ? "ie-said" : "ie-missed");
        });
      }
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(r.row, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
  };
  /* What was said for each part, in box (a <details> with an <ol>), in words (Omnia's labels:
     you_said, skipped, not_scored). */
  P.said = function (box, parts, words) {
    if (!box) return;
    var w = words || {}, list = box.querySelector("ol"), head = box.querySelector("summary");
    if (head && w.you_said) head.textContent = w.you_said;
    list.textContent = "";
    parts.forEach(function (p, k) {
      var li = K.el(list, "li", "ie-said-item");
      K.el(li, "span", "ie-num", P.badge(k));
      var none = p.score === null ? w.not_scored || "(not scored)" : w.skipped || "(skipped)";
      K.el(li, p.heard ? "span" : "em", "ie-said-text", p.heard ? "“" + p.heard + "”" : none);
      if (p.percent && p.score !== null && p.score !== undefined) {
        K.el(li, "span", "ie-score " + (MARKS[p.mark] || ""), p.percent);
      }
    });
    box.classList.remove("ie-hide");
  };
  /* A back's part scores: run(payload) with Step-through's answer side for the card on screen
     (window.omniaStep, or its omnia-step event). The listener is Interview Speaking's
     (window.ivStepBack, one per page), so a page that showed either note type's backs hands
     it to the back on screen. */
  P.stepBack = function (run) {
    function take(o) {
      if (!o || o.side !== "answer") return;
      var m = K.card();
      if (m && String(o.card_id) !== String(m.card_id)) return;
      if ((o.parts || []).filter(function (p) { return p && p.text; }).length < 2) return;
      run(o);
    }
    window.ivStepBack = {omnia: take};
    if (!window.ivStepBackListening) {
      window.ivStepBackListening = true;
      document.addEventListener("omnia-step", function (ev) {
        if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {});
      });
    }
    if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
  };
  /* Which of items this review shows, the same on every redraw of it: drawn from the card (else
     the note's ID), the review count and salt. -1 when there are none. */
  P.pick = function (items, salt) {
    if (!items.length) return -1;
    var m = K.card(), reps = m && typeof m.reps === "number" ? m.reps : 0;
    var seed = (m ? m.card_id : K.raw("id")) + "|" + salt + "|" + reps, h = 2166136261 >>> 0;
    for (var i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h % items.length;
  };
  /* An Exam's FollowUps as its questions, in order: {part, text, cue, points}. "P2: Describe a
     park · where it is · why you go" reads part 2, cue "Describe a park" and the points after
     it; a line with no label keeps the part of the line before it (Part 1 at first). */
  P.exam = function (text) {
    var part = 1;
    return K.parts(text).map(function (line) {
      var m = /^P([1-3])\s*:\s*([\s\S]*)$/i.exec(line);
      if (m) {
        part = parseInt(m[1], 10);
        line = m[2].trim();
      }
      var bits = part === 2 ? line.split(/\s*·\s*/).filter(Boolean) : [line];
      return {part: part, text: line, cue: bits[0] || line, points: bits.slice(1)};
    });
  };
  return P;
})();
/* ielts-speaking:end */
</script>
<script>
/* Speaking Exam back: how far the test got and how long it took (and the last time, on this
   device), the four criteria to rate yourself by (one row each, "Criterion :: band 6 :: band 7
   :: band 8"; tap the band you reached), the model answers (each examiner line, then its part
   of Parts with the key phrases marked and ▶ for its clip in Parts audio; Parts that do not
   pair one to one with the questions are shown as they are), and the questions, each with ▶
   for the examiner's clip. Once every row has a band, the mean against CFG.TARGET_BAND is the
   share reported as the card's quiz, in hundredths: (mean - 5) / (target - 5), at most all of
   it. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, S = window.IELTSShell;
  var P = window.IELTSSpeaking, verdict = document.getElementById("ie-verdict");
  var rubric = document.getElementById("ie-rubric"), mean = document.getElementById("ie-mean");
  var grade = document.getElementById("ie-grade"), asked = document.getElementById("ie-asked");
  if (!K || !A || !S || !P || !verdict || !rubric || !mean || !grade || !asked) return;
  var BANDS = [6, 7, 8];
  var CRITERIA = ["Fluency and coherence", "Lexical resource",
    "Grammatical range and accuracy", "Pronunciation"];
  var state = S.review({}), elapsed = 0;
  if (state) {
    var given = state.given || {}, times = S.times(state);
    elapsed = state.elapsed;
    verdict.textContent = "Asked " + (given.asked || 0) + " of " + (given.of || 0) + " · " +
      K.fmt(times.now) + (times.last !== null ? " (last time " + K.fmt(times.last) + ")" : "");
    verdict.className = "ie-verdict ie-good";
  } else {
    verdict.textContent = "Not sat here: rate how you spoke against the criteria";
    verdict.className = "ie-verdict ie-none";
  }
  var lines = P.exam(K.raw("followups")), clips = A.clips("exam");
  var texts = K.parts(K.raw("parts")), spoken = A.clips("parts");
  if (spoken.length !== texts.length) spoken = [];
  A.aiVoice(document.getElementById("ie-ai"), clips.concat(spoken));
  function asks(line) {
    return line.part === 2 ? [line.cue].concat(line.points).join(" · ") : line.text;
  }
  lines.forEach(function (line, i) {
    var li = K.el(asked, "li", "ie-asked-line");
    K.el(li, "span", "ie-num", "P" + line.part);
    K.el(li, "span", "", asks(line));
    if (clips.length === lines.length) {
      var b = K.button(li, "ie-play ie-play-part", "▶", function () { A.play([clips[i]], {}); });
      b.setAttribute("aria-label", "Play question " + (i + 1));
    }
  });
  var models = document.getElementById("ie-models"), phrases = K.parts(K.raw("keyphrases"));
  function hear(k) {
    A.play([spoken[k]], {});
  }
  if (models && texts.length && texts.length === lines.length) {
    var answers = K.el(models, "ol", "ie-asked");
    lines.forEach(function (line, i) {
      var li = K.el(answers, "li", "ie-model-item"), q = K.el(li, "div", "ie-model-q");
      K.el(q, "span", "ie-num", "P" + line.part);
      K.el(q, "span", "", asks(line));
      P.model(K.el(li, "div", "ie-model"), [texts[i]], phrases, spoken.slice(i, i + 1),
        function () { hear(i); });
    });
  } else if (models) {
    P.model(K.el(models, "div", "ie-model"), texts, phrases, spoken, hear);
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

/* IELTS Speaking's own: its colour, the examiner's question and the cue card, a model answer
   part by part, the part-by-part walk, Talk's bar, the Exam's progress and rubric. */
.card { --ie-skill: #d4612a; --ie-skill-bg: #fdeee6; }
.card.nightMode, .card.night_mode, .nightMode .card, .night_mode .card { --ie-skill: #ff9c6b; --ie-skill-bg: #3a2418; }
.ie-question { font-size: 24px; font-weight: 600; line-height: 1.35; margin: 4px 0 12px; }
.ie-question.ie-small { font-size: 16px; font-weight: 500; color: var(--ie-ink-2); margin-bottom: 8px; }
.ie-context { font-size: 15px; color: var(--ie-ink-2); margin: 0 0 10px; }
.ie-cuecard { background: var(--ie-soft); border: 1.5px solid var(--ie-line); border-radius: 14px; padding: 10px 14px; margin: 6px 0 12px; }
.ie-cue-title { font-size: 21px; font-weight: 600; line-height: 1.35; }
.ie-bullets { margin: 2px 0 4px; padding-left: 1.3em; font-size: 17px; }
.ie-blur { filter: blur(7px); user-select: none; -webkit-user-select: none; cursor: pointer; }
.ie-shadow { font-size: 18px; line-height: 1.55; margin: 6px 0 10px; }
.ie-idea { font-size: 19px; font-weight: 600; margin: 2px 0 8px; }
.ie-model { font-size: 17px; line-height: 1.6; margin: 4px 0 8px; }
.ie-part { margin: 0 0 6px; }
.ie-num { font-weight: 800; color: var(--ie-skill); margin-right: 6px; }
.ie-mark { font-weight: 800; margin-right: 4px; }
.ie-mark:empty { display: none; }
.ie-s-ok { color: var(--ie-ok); }
.ie-s-half { color: var(--ie-warn); }
.ie-s-miss { color: var(--ie-bad); }
.ie-score { font-size: 13px; font-weight: 700; margin-left: 6px; font-variant-numeric: tabular-nums; }
.ie-score.ie-pending { color: var(--ie-ink-3); }
.ie-play-part { font-size: 12px; padding: 1px 8px; margin-left: 6px; }
mark.ie-keyphrase { background: var(--ie-skill-bg); color: inherit; border-radius: 3px; box-shadow: 0 0 0 2px var(--ie-skill-bg); }
mark.ie-said { background: var(--ie-ok-bg); color: inherit; border-radius: 3px; box-shadow: 0 0 0 2px var(--ie-ok-bg); }
mark.ie-missed { background: var(--ie-bad-bg); color: inherit; border-radius: 3px; text-decoration: underline wavy var(--ie-bad); }
.ie-phrases { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 8px; }
.ie-phrase { font-size: 14px; color: var(--ie-ink-2); background: var(--ie-chip); border-radius: 999px; padding: 3px 10px; }
.ie-followups, .ie-cues, .ie-said-list, .ie-asked { margin: 4px 0 8px; padding-left: 1.3em; font-size: 16px; }
.ie-said-item, .ie-asked-line { margin: 3px 0; }
.ie-said-text { color: var(--ie-ink-2); }

/* the part-by-part walk */
.ie-steps { margin: 8px 0; padding: 10px 12px; border: 1px solid var(--ie-line); border-radius: 12px; background: var(--ie-soft); }
.ie-step-head { display: flex; gap: 10px; align-items: center; margin-bottom: 6px; }
.ie-dots { display: flex; gap: 4px; }
.ie-dot, .ie-pdot { width: 9px; height: 9px; border-radius: 50%; background: var(--ie-line); display: inline-block; }
.ie-dot.ie-now, .ie-pdot.ie-now { background: var(--ie-skill); }
.ie-dot.ie-did, .ie-pdot.ie-did { background: var(--ie-ok); }
.ie-step-count { font-size: 13px; font-weight: 700; color: var(--ie-ink-2); flex: 1; }
.ie-step-list { list-style: none; margin: 0; padding: 0; }
.ie-step { display: flex; gap: 6px; align-items: baseline; padding: 4px 0; }
.ie-step.ie-todo { display: none; }
.ie-step-body { flex: 1; min-width: 0; }
.ie-step-hint { font-size: 15px; color: var(--ie-ink-2); margin: 2px 0; }
.ie-step-text { font-size: 17px; line-height: 1.5; margin: 2px 0 4px; }
.ie-step-cue { font-size: 16px; margin: 2px 0; }
.ie-step-cue .ie-label { display: inline; margin-right: 6px; }
.ie-step-input { display: block; width: 100%; box-sizing: border-box; font: inherit; font-size: 16px; color: var(--ie-ink); background: var(--ie-card); border: 1.5px solid var(--ie-line); border-radius: 10px; padding: 6px 8px; margin: 4px 0; }
.ie-step-heard, .ie-step-said { font-size: 14px; color: var(--ie-ink-2); font-style: italic; }
.ie-step-line { font-size: 16px; line-height: 1.5; }
.ie-step-final { font-size: 15px; font-weight: 700; color: var(--ie-ink-2); margin-top: 6px; }
.ie-step-final.ie-scored { color: var(--ie-ink); }

/* Talk: the clock's phase, the notes, the bar */
.ie-phase { font-size: 13px; font-weight: 800; text-transform: uppercase; letter-spacing: .06em; color: var(--ie-skill); }
.ie-notes { display: block; width: 100%; box-sizing: border-box; font: inherit; font-size: 16px; color: var(--ie-ink); background: var(--ie-card); border: 1.5px dashed var(--ie-line); border-radius: 10px; padding: 6px 8px; margin: 6px 0; resize: vertical; }
.ie-track { height: 10px; border-radius: 5px; background: var(--ie-chip); overflow: hidden; margin: 8px 0 4px; }
.ie-fill { height: 100%; width: 0; background: var(--ie-ink-3); transition: width .9s linear; }
.ie-fill.ie-keep { background: var(--ie-warn); }
.ie-fill.ie-enough { background: var(--ie-ok); }
.ie-talking .ie-notes { opacity: .7; }

/* the Exam: the parts' progress, the rubric and the model answers */
.ie.ie-speaking.ie-exam { max-width: 760px; }
.ie-progress { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; margin: 0 0 10px; }
.ie-prog-part { font-size: 12px; font-weight: 700; color: var(--ie-ink-3); margin: 0 2px 0 8px; }
.ie-prog-part:first-child { margin-left: 0; }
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
.ie-model-q { font-weight: 600; }
.ie-model-item .ie-model { font-size: 16px; margin: 2px 0 10px; }
```

## Tools

### dialogue-audio

```python
# omnia-user-tool: {"prompt": "Voice an IELTS Listening note with Edge voices: the Script, or a lesson's Ideas from the narrator's introduction to the last line, one clip per line, the narrator in a voice of their own and each speaker in the voice of the note's Accent (Audio 2 and Audio 3: the next accents) and of their sex; the Echo sentence, or each say: sentence of the Ideas, in the voice of the line that holds it; or a Speaking Exam's labelled parts in the examiner's voice. Never speak a [Qn] marker."}
"""IELTS dialogue audio: a note's lines in the voices of their speakers, as HTML5 audio.

Modes (``mode``):

* ``lines``: every line of the Script (``A(f): ... || B(m): ...``), one clip each, in order.
  A speaker's voice is of their sex, in the accent of ``accent_slot``: 1 is the note's Accent,
  2 and 3 the next ones of UK, AU, US, CA, NZ (Audio 2, Audio 3). A second speaker of the same
  sex takes the next accent's voice, so two people never sound alike. ``[Qn]`` markers are
  never spoken. A Script may open with the narrator, ``N(f): You will hear ...``: those lines
  are in the narrator's voice.
* ``line``: the source field (the Echo sentence), one clip, in the voice of the Script line
  that holds it (else the first speaker's).
* ``lesson``: the whole of the source field (the Ideas field), one clip each, in order: the
  ``narrator:`` lines above the first idea (else the note's Context and Task), then every line
  from the first to the last, the ``~`` lines that lead from one idea to the next included. One
  cast for the whole lesson, so a speaker keeps a voice. The ``[[ ]]`` around an answer is never
  spoken, nor a ``~`` line with no speaker.
* ``sentences``: the narrator's task for them, then each idea's ``say:`` sentence, one clip each,
  in the voice of the line of its idea that holds it (else its line with the answer, else its
  first).
* ``labelled``: each ``||`` part of the source field (a Speaking Exam's ``P1: ...`` lines), its
  label dropped, in the examiner's voice.

Each clip is ``ielts-<12 hex of sha1(voice and text)>.<ext>`` in the media folder: made once,
then reused by every note that says the same words in the same voice. The field gets one
``<audio>`` element per clip, which the IELTS cards play in order (the Exam's back plays the
clip of the line a question is marked on). ``when_field`` names a field a note must fill for
the row to run: Ideas for a lesson note's rows, ExamCard for an exam note's.

The line rule is the IELTS exam markup's (its Script parser), and an idea's the cards' own
(docs/samples/shared/lesson), restated: a user tool imports only Smart Notes' tool surface.
"""

from __future__ import annotations

import hashlib
import os
import re
import uuid
from dataclasses import dataclass
from itertools import takewhile
from typing import ClassVar

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.notes import AudioTag
from omnia.core.language.notes.text import strip_markup
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    Empty,
    NotApplicable,
    Produced,
    Tool,
    ToolContext,
    ToolError,
    ToolOutcome,
    ToolRequest,
    register_tool,
)

#: The test's accent families, in the order Audio, Audio 2 and Audio 3 rotate through them.
ACCENTS = ("UK", "AU", "US", "CA", "NZ")
#: One Edge voice per accent and sex.
VOICES = {
    "UK": {"f": "en-GB-HollieNeural", "m": "en-GB-OliverNeural"},
    "AU": {"f": "en-AU-NatashaNeural", "m": "en-AU-WilliamMultilingualNeural"},
    "US": {"f": "en-US-AvaNeural", "m": "en-US-AndrewNeural"},
    "CA": {"f": "en-CA-ClaraNeural", "m": "en-CA-LiamNeural"},
    "NZ": {"f": "en-NZ-MollyNeural", "m": "en-NZ-MitchellNeural"},
}
#: The Speaking examiner.
EXAMINER = "en-GB-OliverNeural"
#: Who reads the situation and the task, as the test's announcer does: nobody of the cast.
NARRATOR = "en-GB-SoniaNeural"
#: The letter the narrator's lines open with in a Script: N(f): You will hear ...
NARRATOR_LETTER = "N"
#: What Dictation asks, read out before its sentences (the card shows the same words).
SENTENCES_TASK = (
    "Listen to the recording. After each part you will hear one sentence again. "
    "Write it down, word for word."
)
#: The fields of the IELTS Listening note type the modes read besides the source.
ACCENT_FIELD = "Accent"
SCRIPT_FIELD = "Script"
SCENE_FIELDS = ("Context", "Task")
MODES = ("lines", "line", "labelled", "lesson", "sentences")
#: The words that open a line of an idea which nobody speaks.
IDEA_KEYS = ("narrator", "answer", "also", "wrong", "trap", "say", "vi")

_SPOKEN = re.compile(r"([A-Z])\(([fm])\):(.*)", re.DOTALL)
_MARK = re.compile(r"\[Q(\d+)\]")
_ANSWER = re.compile(r"\[\[(.*?)\]\]")
_KEY = re.compile(r"([a-z]+):\s*(.*)")
_LABEL = re.compile(r"^P[1-3]\s*:\s*")
_CAPITALS = re.compile(r"\b[A-Z]{2,}(?:[ /]+[A-Z]+)*\b")
_DOT = re.compile(r"\s*·\s*")


def _plain(value: str) -> str:
    """A field's words on one line: no tags, entities read, single spaces."""
    return " ".join(strip_markup(value or "", keep_line_breaks=False).split())


def _field(fields, name):
    """A field's value, its name matched whatever its case (blank when the note lacks it)."""
    wanted = str(name or "").strip().lower()
    for key, value in fields.items():
        if key.strip().lower() == wanted:
            return str(value)
    return ""


def _read_out(told: list[str]) -> list[tuple[str, str]]:
    """``[(voice, text)]`` of the narrator's lines. The task, the last of several, has its capitals
    read as words, ONE WORD AND/OR A NUMBER; elsewhere they are a name's (a US company)."""
    said = [text for text in told if text]
    if len(said) > 1:
        said[-1] = _CAPITALS.sub(lambda m: m[0].lower(), said[-1])
    return [(NARRATOR, text.replace("and/or", "and or")) for text in said]


@dataclass(frozen=True)
class SpokenLine:
    """One line of a Script: its speaker's letter and sex, and its words (markers dropped).
    ``between``: it leads from one idea of a lesson to the next, and is part of neither's
    question."""

    speaker: str
    sex: str
    text: str
    between: bool = False


class DialogueScript:
    """A Script's lines as the voices read them."""

    @staticmethod
    def lines(text: str) -> list[SpokenLine]:
        """Every line of ``text``, in order; a blank ``||`` part is no line.

        Raises:
            ToolError: a part does not open with its speaker and sex, or has no words.
        """
        found = []
        for place, part in enumerate(str(text or "").split("||"), start=1):
            plain = _plain(part)
            if not plain:
                continue
            spoken = _SPOKEN.fullmatch(plain)
            if spoken is None:
                raise ToolError(
                    f"Script line {place} should open with its speaker and sex, as A(f): or B(m):"
                )
            words = " ".join(_MARK.sub("", spoken[3]).split())
            if not words:
                raise ToolError(f"Script line {place} has no words")
            found.append(SpokenLine(spoken[1], spoken[2], words))
        return found


@dataclass(frozen=True)
class SpokenIdea:
    """One idea of a lesson: its lines, the one with the answer, and its say sentence."""

    lines: tuple[SpokenLine, ...]
    answer: int
    say: str

    def voiced(self) -> list[SpokenLine]:
        """The lines that are its own, not the ones that lead on from it."""
        return [line for line in self.lines if not line.between]


@dataclass(frozen=True)
class LessonScript:
    """An Ideas field as the voices read it: what the narrator says, the lines above the first
    idea, then the ideas."""

    narrator: tuple[str, ...]
    before: tuple[SpokenLine, ...]
    ideas: tuple[SpokenIdea, ...]

    @classmethod
    def read(cls, text: str) -> LessonScript:
        """The lesson in ``text``.

        Raises:
            ToolError: a line of an idea opens with neither a speaker nor a word of the field.
        """
        narrator, before, ideas = [], [], []
        lines, answer, say = None, -1, ""
        for raw in strip_markup(text or "", keep_line_breaks=True).splitlines():
            row = " ".join(raw.split())
            if row.startswith("##"):
                if lines is not None:
                    ideas.append(SpokenIdea(tuple(lines), max(answer, 0), say))
                lines, answer, say = [], -1, ""
                continue
            key = _KEY.fullmatch(row)
            if key is not None and key[1] in IDEA_KEYS:
                if key[1] == "narrator" and lines is None and key[2]:
                    narrator.append(key[2])
                say = say or (key[2] if key[1] == "say" else "")
                continue
            between = row.startswith("~") or lines is None
            spoken = _SPOKEN.fullmatch(row.lstrip("~* "))
            if spoken is None:
                if between or not row:
                    continue  # a remark, spoken by nobody
                raise ToolError(
                    f"Idea {len(ideas) + 1}: this line should open with its speaker and sex, "
                    f"as A(f): or B(m): {row[:60]!r}"
                )
            words = " ".join(_ANSWER.sub(r"\1", spoken[3]).split())
            line = SpokenLine(spoken[1], spoken[2], words, between)
            if lines is None:
                before.append(line)
                continue
            if _ANSWER.search(row) and answer < 0 and not between:
                answer = sum(not other.between for other in lines)
            lines.append(line)
        if lines is not None:
            ideas.append(SpokenIdea(tuple(lines), max(answer, 0), say))
        return cls(tuple(narrator), tuple(before), tuple(ideas))


class VoiceCast:
    """Who speaks in which voice, for one accent slot of one note."""

    def __init__(self, accent: str, slot: int) -> None:
        start = ACCENTS.index(accent) if accent in ACCENTS else 0
        self.accent = ACCENTS[(start + slot - 1) % len(ACCENTS)]
        self._first = ACCENTS.index(self.accent)
        self._cast = {}
        self._count = {"f": 0, "m": 0}

    def voice(self, line: SpokenLine) -> str:
        """``line``'s speaker's voice: their sex, and the slot's accent for the first speaker of
        that sex, the next accent for the second, and so on."""
        if line.speaker not in self._cast:
            shift = self._count[line.sex]
            self._count[line.sex] += 1
            accent = ACCENTS[(self._first + shift) % len(ACCENTS)]
            self._cast[line.speaker] = VOICES[accent][line.sex]
        return self._cast[line.speaker]

    def voice_of(self, lines: list[SpokenLine], text: str) -> str:
        """The voice of the line that holds ``text`` (or that it holds), else the first one's."""
        voices = [self.voice(line) for line in lines]
        if not voices:
            return VOICES[self.accent]["f"]
        wanted = text.lower()
        for line, voice in zip(lines, voices):
            said = line.text.lower()
            if wanted in said or said in wanted:
                return voice
        return voices[0]


class LessonVoices:
    """Who says what in a lesson, in one accent slot."""

    def __init__(self, script: LessonScript, cast: VoiceCast) -> None:
        self._script = script
        self._cast = cast
        # The ideas' own lines cast the voices, so a line that leads from one to the next never
        # changes who sounds like whom.
        for idea in script.ideas:
            for line in idea.voiced():
                cast.voice(line)

    def lines(self, scene: list[str]) -> list[tuple[str, str]]:
        """``[(voice, text)]`` of the whole recording: the narrator (``scene`` when the field
        has no line of theirs), then every line, first to last."""
        if not self._script.ideas:
            return []
        told = self._script.narrator or scene
        spoken = [*self._script.before, *(l for i in self._script.ideas for l in i.lines)]
        return [
            *_read_out(list(told)),
            *((self._cast.voice(line), line.text) for line in spoken),
        ]

    def sentences(self) -> list[tuple[str, str]]:
        """``[(voice, text)]``: the task, then every say sentence, in order."""
        said = [
            (self._cast.voice(self._speaker(idea)), idea.say)
            for idea in self._script.ideas
            if idea.say and idea.voiced()
        ]
        return [(NARRATOR, SENTENCES_TASK), *said] if said else []

    @staticmethod
    def _speaker(idea: SpokenIdea) -> SpokenLine:
        wanted, voiced = idea.say.lower(), idea.voiced()
        for line in voiced:
            if wanted in line.text.lower() or line.text.lower() in wanted:
                return line
        return voiced[idea.answer]


class DialogueAudioParams(PersistedModel):
    """Options for the IELTS dialogue audio."""

    source_field: str = Field(
        "Script",
        description="What to speak: the Script (lines), the Echo sentence (line), the Ideas (lesson, "
        "sentences), FollowUps (labelled).",
    )
    mode: str = Field("lines", description=", ".join(MODES) + ".")
    accent_slot: int = Field(
        1, ge=1, le=3, description="1: the note's Accent; 2 and 3: the next accents."
    )
    when_field: str = Field(
        "", description="Run only on notes that fill this field (blank: every note)."
    )
    provider: str = Field("edge_tts", description="TTS provider for the clips.")


@register_tool("user:dialogue-audio")
class DialogueAudioTool(Tool):
    """An IELTS note's lines spoken in their speakers' voices, one <audio> per clip."""

    name: ClassVar[str] = "user:dialogue-audio"
    label: ClassVar[str] = "IELTS Dialogue Audio"
    description: ClassVar[str] = (
        "One clip per line of a Script or a lesson, the narrator's first, in the speakers' accent "
        "and sex; one per sentence to write; or an exam's labelled parts."
    )
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = False
    # It speaks through its own `provider` param and voices, never the row's Provider/Voice.
    uses_provider: ClassVar[bool] = False
    params_model: ClassVar[type[PersistedModel]] = DialogueAudioParams

    @classmethod
    def reads_prompt(cls, params):
        # Every field it reads is named by its params, so a prompt on its row is never read.
        return False

    @classmethod
    def referenced_fields(cls, params):
        mode = str(params.get("mode", "lines") or "lines")
        names = [str(params.get("source_field", "Script") or "").strip()]
        if mode != "labelled":
            names.append(ACCENT_FIELD)
        if mode == "line":
            names.append(SCRIPT_FIELD)
        if mode == "lesson":
            names.extend(SCENE_FIELDS)
        names.append(str(params.get("when_field", "") or "").strip())
        return list(dict.fromkeys(name for name in names if name))

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        params = request.params
        when = str(params.get("when_field", "") or "").strip()
        if when and not _plain(_field(request.fields, when)):
            return NotApplicable(f"{when} is empty: the row is not for this note")
        media = ctx.media_dir()
        if not media:
            return NotApplicable("no media folder")
        speech = self.speech(params, request.fields)
        if not speech:
            return Empty("nothing to speak")
        tts = ctx.providers.tts(provider=str(params.get("provider") or "edge_tts"))
        names = [self._clip(tts, media, voice, text) for voice, text in speech]
        ctx.logger.info("dialogue-audio: note %s, %d clips", request.note_id, len(names))
        return Produced(GenerationResult("text", text="".join(map(AudioTag.html5, names))))

    @staticmethod
    def speech(params, fields) -> list[tuple[str, str]]:
        """``[(voice, text)]``: what the note's clips say, in order, and in which voice.

        Raises:
            ToolError: the mode is unknown, or the Script has a line that does not read.
        """
        mode = str(params.get("mode", "lines") or "lines")
        source = _field(fields, params.get("source_field", "Script"))
        if mode == "labelled":
            parts = (_DOT.sub(". ", _LABEL.sub("", _plain(p))) for p in source.split("||"))
            return [(EXAMINER, part) for part in parts if part]
        if mode not in MODES:
            raise ToolError(f"unknown mode {mode!r}: {', '.join(MODES)}")
        accent = _plain(_field(fields, ACCENT_FIELD)).upper()
        cast = VoiceCast(accent, int(params.get("accent_slot", 1) or 1))
        if mode in ("lesson", "sentences"):
            voices = LessonVoices(LessonScript.read(source), cast)
            if mode == "sentences":
                return voices.sentences()
            return voices.lines([_plain(_field(fields, name)) for name in SCENE_FIELDS])
        if mode == "lines":
            lines = DialogueScript.lines(source)
            told = list(takewhile(lambda line: line.speaker == NARRATOR_LETTER, lines))
            return [
                *((NARRATOR, line.text.replace("and/or", "and or")) for line in told),
                *((cast.voice(line), line.text) for line in lines[len(told) :]),
            ]
        text = _plain(source)
        if not text:
            return []
        lines = DialogueScript.lines(_field(fields, SCRIPT_FIELD))
        return [(cast.voice_of(lines, text), text)]

    @staticmethod
    def _clip(tts, media: str, voice: str, text: str) -> str:
        """The clip's file name, made (once) in ``media``."""
        ext = getattr(tts, "audio_ext", "") or "mp3"
        digest = hashlib.sha1(f"{voice}\n{text}".encode("utf-8")).hexdigest()[:12]
        name = f"ielts-{digest}.{ext}"
        path = os.path.join(media, name)
        if not os.path.exists(path):
            data = tts.synthesize(text, lang="en", voice=voice)
            # Two notes saying the same words write the same file: each through its own part.
            part = f"{path}.{uuid.uuid4().hex}.part"
            with open(part, "wb") as fh:
                fh.write(data)
            os.replace(part, path)
        return name

```
