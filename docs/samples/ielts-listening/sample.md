# IELTS Listening

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "ielts-listening",
  "title": "IELTS Listening",
  "summary": "IELTS Academic Listening in one note type. A clip note makes two cards that open one after another: Catch (hear a short exchange and write the missing words, spelt as the test wants, past the traps it sets) and Echo (hear one sentence and say it back, word for word). An exam note makes one Exam card: a whole part of the test, its questions laid out like the computer-delivered test, the recording played once, marked for you. Smart Notes makes the audio, in several accents. No notes are included: add your own. Not affiliated with or endorsed by the IELTS partners.",
  "summaries": {
    "vi": "IELTS Academic Listening trong một note type. Một note đoạn nghe tạo hai thẻ lần lượt mở ra: Catch (nghe một đoạn hội thoại ngắn và viết những từ còn thiếu, đúng chính tả như bài thi yêu cầu, vượt qua các bẫy của bài thi) và Echo (nghe một câu và nói lại, đúng từng từ). Một note bài thi tạo một thẻ Exam: cả một phần của bài thi, các câu hỏi trình bày như bài thi trên máy tính, bản ghi âm chỉ phát một lần, và được chấm sẵn cho bạn. Smart Notes tạo audio, bằng nhiều giọng (accent) khác nhau. Mẫu không kèm note nào: hãy thêm note của bạn. Không liên kết với, cũng không được các đối tác IELTS chứng thực."
  },
  "version": "1.1.0",
  "quick_asks": [
    {
      "id": "explain_trap",
      "name": {
        "en": "Where the trap is",
        "vi": "Bẫy nằm ở đâu"
      },
      "text": "This is an IELTS Listening gap: “{{Gap}}”. The answer is “{{Answer}}”. The recording says: {{Script}}. The note on the trap: {{Trap}}. In short bullets, tell me: which words in the recording give the answer, and how a native speaker says them; which words lead a listener to a wrong one, and what that wrong answer would be; and what to listen for in other recordings. If there is no real trap, say so and tell me which sounds are easy to miss instead. Keep it short: a list, not an essay.",
      "cards": [
        "Catch"
      ]
    },
    {
      "id": "fast_speech",
      "name": {
        "en": "How it sounds at speed",
        "vi": "Nói nhanh nghe thế nào"
      },
      "text": "How does a native speaker really say this sentence at normal speed: “{{Echo}}”? In short bullets: which words carry the stress; which small words become weak, with how they sound; where two words join or a sound disappears; and the one part a learner is most likely to mishear, with what they would hear instead. End with the sentence written once with the stressed words in bold.",
      "cards": [
        "Echo"
      ]
    },
    {
      "id": "useful_phrases",
      "name": {
        "en": "Phrases to keep",
        "vi": "Cụm từ nên giữ"
      },
      "text": "From this recording, pick the three or four everyday phrases most worth learning: {{Script}}. For each, give a bullet with what it means here, how formal it is, and one new, natural example sentence. Leave out names, numbers and words any beginner knows. Keep it short.",
      "cards": [
        "Catch",
        "Echo"
      ]
    },
    {
      "id": "quiz_me",
      "name": {
        "en": "Quiz me on a trap",
        "vi": "Đố tôi một bẫy tương tự"
      },
      "text": "Quiz me on traps like the one in this IELTS Listening recording: {{Script}} (the trap: {{Trap}}). Write one new exchange of two or three lines, on another topic, with the same kind of trap, then one gap for me to fill with at most two words or a number. Ask only that one question and do not give its solution. When I reply, tell me whether I am right and why, in 2 sentences, then give the next one, a little harder.",
      "cards": [
        "Catch"
      ],
      "remember": false
    }
  ],
  "changes": [
    {
      "version": "1.1.0",
      "en": [
        "Four quick asks for the Assistant's panel: press 💬 while reviewing to see where the trap is, how a sentence sounds at speed, which phrases to keep, or to be quizzed on a similar trap.",
        "They are yours to edit or delete in the Assistant, under Quick asks; an update never brings one back."
      ],
      "vi": [
        "Bốn câu hỏi nhanh cho bảng của Trợ lý: nhấn 💬 khi đang ôn để xem bẫy nằm ở đâu, một câu nói nhanh nghe thế nào, cụm từ nào nên giữ, hoặc để Trợ lý đố bạn một bẫy tương tự.",
        "Bạn sửa hay xóa chúng tùy ý trong Trợ lý, mục Câu hỏi nhanh; bản cập nhật không thêm lại câu đã xóa."
      ]
    },
    {
      "version": "1.0.2",
      "en": [
        "Internal rename; nothing to do."
      ],
      "vi": [
        "Đổi tên nội bộ; bạn không cần làm gì."
      ]
    },
    {
      "version": "1.0.1",
      "en": [
        "Smart Notes makes each audio only on the notes it is for: Audio, Audio 2, Audio 3 and Echo audio on clip notes, Exam audio on exam notes. The other notes are no longer tagged omnia::gen::blocked.",
        "A note tagged before this update loses the tag the next time you generate its audio."
      ],
      "vi": [
        "Smart Notes chỉ tạo mỗi audio trên những note dành cho nó: Audio, Audio 2, Audio 3 và Echo audio trên note đoạn nghe, Exam audio trên note bài thi. Các note khác không còn bị gắn tag omnia::gen::blocked.",
        "Note đã bị gắn tag trước bản cập nhật này sẽ được gỡ tag ở lần tới bạn tạo audio cho nó."
      ]
    },
    {
      "version": "1.0.0",
      "en": [
        "First version: Catch and Echo cards train one clip at a time, in several accents, and an Exam card sits a whole part of the test with its recording played once, as on the computer test."
      ],
      "vi": [
        "Phiên bản đầu tiên: các thẻ Catch và Echo luyện từng đoạn nghe một, bằng nhiều giọng, và thẻ Exam cho bạn làm cả một phần của bài thi với bản ghi âm chỉ phát một lần, như khi thi trên máy tính."
      ]
    }
  ],
  "smart_notes": "smart_notes.json",
  "memory_stage": {
    "unlock_stability_days": 10,
    "unlock_retrievability": 0.85,
    "daily_unlock_cap": 10,
    "templates": {
      "Catch": {
        "answer_field": "Answer",
        "choices_field": "Options",
        "cue_style": "first_last",
        "front_swaps": [
          {
            "from": "Audio",
            "to": "Audio 2",
            "with": []
          },
          {
            "from": "Audio",
            "to": "Audio 3",
            "with": []
          }
        ],
        "swap_share": 0.7
      },
      "Echo": {
        "unlocks_after": "Catch"
      }
    }
  },
  "settings": {
    "answer_grading": {
      "cards": {
        "Catch": {
          "threshold": 1.0,
          "again_threshold": 0.97,
          "case_sensitive": false
        },
        "Exam": {
          "choice_good_from": 0.8,
          "choice_hard_from": 0.65,
          "choice_slow_seconds": 0
        }
      }
    },
    "voice_answer": {
      "cards": {
        "Echo": {
          "answer_fields": "Echo",
          "key_phrases_field": "",
          "say_verdict": true,
          "say_again_when_wrong": true,
          "say_again_tries": 3,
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
      "card": "Catch, Echo",
      "feature": "Memory Stages",
      "setting": "On (set up by Install): Catch asks a pick among the traps, then the first and last letters, then the whole answer typed; once you type it, the clip sometimes comes in Audio 2's or Audio 3's accent. Echo opens after Catch. For this note type: secure at 10 days and 85%, 10 notes unlocked a day",
      "why": "It asks Catch from the easiest form up and opens each clip's Echo once its Catch is secure."
    },
    {
      "card": "Catch",
      "feature": "Answer Grading",
      "setting": "On; for the Catch card: Pass mark 1.0, Again below 0.97, Case counts off",
      "why": "As in the test, one wrong letter makes the answer wrong (Again) and a capital letter does not count; typed right with the first and last letters shown, it is Hard."
    },
    {
      "card": "Exam",
      "feature": "Answer Grading",
      "setting": "For the Exam card: Good from 80%, Hard from 65%, Slower than 0 (off)",
      "why": "A part is graded by the share it got right; its time is the recording's."
    },
    {
      "card": "Echo",
      "feature": "Voice Answer",
      "setting": "On for the Echo card only (set up by Install): Model answer fields Echo, no key phrases; Say the verdict, Say it again when it was wrong (3 tries), Move on when it was right. Turn on Grade spoken answers to let it grade the card",
      "why": "It hears the sentence you say back and checks it word by word."
    },
    {
      "card": "Catch, Echo",
      "feature": "Auto Flip",
      "setting": "Semi-auto: move on only (set up by Install); off for the Exam card",
      "why": "You turn the card over yourself and it moves on from the answer; an Exam's results need their reading time."
    },
    {
      "card": "Catch, Echo",
      "feature": "Audio Speed",
      "setting": "On; off for the Exam card (set up by Install)",
      "why": "It slows a clip while you learn it; the Exam plays at the test's own speed."
    },
    {
      "card": "All cards",
      "feature": "Smart Notes",
      "setting": "Generate for this note type: Audio, Audio 2 and Audio 3 (each line in its speaker's voice, in three accents), Echo audio and Exam audio",
      "why": "The cards play their own audio; Smart Notes makes it with free Edge voices."
    },
    {
      "card": "All cards",
      "feature": "Overdue Guard",
      "setting": "On",
      "why": "After a long break it lowers a grade, unless it came from a trusted answer (typed, spoken or a quiz)."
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
      "setting": "FSRS on, desired retention 0.85; Catch and Echo in IELTS::1 Listening::1 Learning, the Exam in IELTS::1 Listening::2 Exam",
      "why": "The IELTS bundle's Study Path opens an Exam once most of its section's Catch cards are secure."
    }
  ]
}
```

## Note type

```json note-type
{
  "name": "IELTS Listening",
  "fields": [
    "ID",
    "Kind",
    "Part",
    "Context",
    "Accent",
    "Script",
    "Gap",
    "Answer",
    "Accept",
    "Options",
    "Trap",
    "Instruction",
    "Echo",
    "ExamCard",
    "Test",
    "Sheet",
    "Figure",
    "Answers",
    "Cues",
    "Audio",
    "Audio 2",
    "Audio 3",
    "Echo audio",
    "Exam audio",
    "VI",
    "Source",
    "Verified"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Catch

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    GAP_AFTER_MS: 2000,     // the gap line shows this long after the context
    PLAY_AFTER_MS: 2000,    // the clip starts this long after the gap line: time to guess what kind of answer comes
    AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#Gap}}
<div class="ie ie-listening" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Listening</span>{{#Part}}<span class="ie-chip ie-kind">Part {{Part}}</span>{{/Part}}<span class="ie-chip ie-hide" id="ie-accent"></span>
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  {{#Context}}<div class="ie-context">{{Context}}</div>{{/Context}}
  <div class="ie-row"><button type="button" class="ie-play" id="ie-play" data-aud="clip">▶ Play</button><span class="ie-status">R plays it again</span></div>
  <div class="ie-gapline ie-later" id="ie-gap">{{Gap}}</div>
  {{#Instruction}}<div class="ie-instruction">{{Instruction}}</div>{{/Instruction}}
  <div class="ie-typebox">{{type:Answer}}</div>
  <div class="ie-problem ie-hide" id="ie-problem"></div>
  <div class="ie-foot"><span>Write the missing words as you hear them, spelt as the test wants.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-accent">{{Accent}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="clip">{{Audio}}</span><span data-aud="slot2">{{Audio 2}}</span><span data-aud="slot3">{{Audio 3}}</span></div>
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
/* ielts-listening:begin */
/* IELTS Listening: what the Listening cards read the same way on every side. Copy this block
   byte for byte into every side of the IELTS Listening templates, after the kit (ielts-kit).
   A Script holds its lines split by ||, each opening with its speaker and sex, A(f): or B(m):,
   and an Exam's [Qn] right before the words that carry answer n; a line that does not open so
   is shown as it is. Audio, Audio 2 and Audio 3 hold the same lines in three accents: the
   note's Accent, then the next ones of UK, AU, US, CA, NZ, as Smart Notes' dialogue-audio tool
   voices them. */
window.IELTSListening = (function () {
  var K = window.IELTSKit, L = {};
  var ACCENTS = ["UK", "AU", "US", "CA", "NZ"];
  var SPOKEN = /^\s*([A-Z])\(([fm])\):\s*([\s\S]*)$/;
  var MARK = /\[Q(\d+)\]/g;
  var ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"",
    "&#39;": "'"};
  function plain(html) {
    return String(html).replace(/<[^>]*>/g, "")
      .replace(/&nbsp;|&amp;|&lt;|&gt;|&quot;|&#39;/g, function (e) { return ENTITIES[e]; })
      .replace(/\s+/g, " ").trim();
  }
  /* The accents of Audio, Audio 2 and Audio 3 from the note's Accent; [] for any other. */
  L.accents = function (accent) {
    var at = ACCENTS.indexOf(String(accent || "").trim().toUpperCase());
    if (at < 0) return [];
    return [0, 1, 2].map(function (n) { return ACCENTS[(at + n) % ACCENTS.length]; });
  };
  /* Which of Audio, Audio 2, Audio 3 (1, 2 or 3) the clips heard are: Memory Stages may put
     Audio 2 or Audio 3 in Audio's place on a front, which holds the other two to tell. */
  L.slot = function (heard, second, third) {
    function same(a, b) {
      return a.length > 0 && a.length === b.length && a.every(function (clip, i) {
        return clip.url === b[i].url;
      });
    }
    return same(heard, second) ? 2 : same(heard, third) ? 3 : 1;
  };
  /* A Script's lines, in order: {who, html, text, questions}. html shows each [Qn] as a small
     number, text is the words alone, questions the answers the line carries. */
  L.lines = function (script) {
    return K.parts(script).map(function (part) {
      var spoken = SPOKEN.exec(part), words = spoken ? spoken[3] : part, questions = [], m;
      MARK.lastIndex = 0;
      while ((m = MARK.exec(words))) questions.push(parseInt(m[1], 10));
      return {
        who: spoken ? spoken[1] : "",
        html: words.replace(MARK, function (mark, n) {
          return '<span class="ie-qtag">' + n + "</span>";
        }).trim(),
        text: plain(words.replace(MARK, "")),
        questions: questions
      };
    });
  };
  /* The lines drawn in box, one row each: the speaker, then the words. The rows, in order. */
  L.script = function (box, lines) {
    return lines.map(function (line) {
      var row = K.el(box, "div", "ie-sline");
      K.el(row, "span", "ie-who", line.who);
      K.el(row, "span", "ie-said ie-text").innerHTML = line.html;
      return row;
    });
  };
  /* Mark (cls) the first of needles any row's words hold; the mark, or null when none does. */
  L.mark = function (rows, needles, cls) {
    for (var i = 0; i < needles.length; i++) {
      for (var j = 0; j < rows.length; j++) {
        var hit = K.mark(rows[j].querySelector(".ie-said"), needles[i], cls);
        if (hit) return hit;
      }
    }
    return null;
  };
  return L;
})();
/* ielts-listening:end */
</script>
<script>
/* Catch front: the context, then the gap line (after CFG.GAP_AFTER_MS), then the clip (after
   CFG.PLAY_AFTER_MS more); write the missing words in the box. R or ▶ plays it again. With
   Omnia, Memory Stages asks it as a pick among the traps, then with the first and last letters,
   then typed, and may put Audio 2 or Audio 3 (the same lines in other accents) in Audio's
   place; Answer Grading grades the answer. The accent heard is kept for the back. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, L = window.IELTSListening;
  var root = document.getElementById("ie-card"), gap = document.getElementById("ie-gap");
  var play = document.getElementById("ie-play"), problem = document.getElementById("ie-problem");
  var accent = document.getElementById("ie-accent");
  if (!K || !A || !L || !root || !gap || !play || !problem || !accent) return;
  var clips = A.clips("clip"), slot = L.slot(clips, A.clips("slot2"), A.clips("slot3"));
  var heard = L.accents(K.raw("accent"))[slot - 1];
  if (heard) {
    accent.textContent = heard;
    accent.classList.remove("ie-hide");
  }
  A.aiVoice(document.getElementById("ie-ai"), clips);
  K.save({key: K.key(), slot: slot});
  function run() {
    if (clips.length) A.play(clips, {});
  }
  A.replayWith(run);
  play.addEventListener("click", run);
  if (!clips.length) {
    play.classList.add("ie-hide");
    problem.textContent = "No audio yet: make Audio with Smart Notes, or read the script on the back.";
    problem.classList.remove("ie-hide");
  }
  setTimeout(function () {
    if (!root.isConnected) return;
    gap.classList.remove("ie-later");
    setTimeout(function () {
      if (root.isConnected) run();
    }, CFG.PLAY_AFTER_MS);
  }, CFG.GAP_AFTER_MS);
})();
</script>
{{/Gap}}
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
<div class="ie ie-listening ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Listening</span>{{#Part}}<span class="ie-chip ie-kind">Part {{Part}}</span>{{/Part}}
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-compare ie-hide" id="ie-compare">{{type:Answer}}</div>
  <div class="ie-gapline ie-small" id="ie-gap">{{Gap}}</div>
  <div class="ie-script" id="ie-script"></div>
  {{#Trap}}<div class="ie-why ie-trapline">⚠ Trap: {{Trap}}</div>{{/Trap}}
  <div class="ie-row" id="ie-accents"></div>
  {{#Accept}}<div class="ie-accept">Also accepted in the test: <span id="ie-accept"></span></div>{{/Accept}}
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>The answer is marked green where it is said, the traps amber.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-accent">{{Accent}}</div><div id="ie-d-answer">{{Answer}}</div><div id="ie-d-accept">{{Accept}}</div><div id="ie-d-options">{{Options}}</div><div id="ie-d-script">{{Script}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="a1">{{Audio}}</span><span data-aud="a2">{{Audio 2}}</span><span data-aud="a3">{{Audio 3}}</span></div>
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
/* ielts-listening:begin */
/* IELTS Listening: what the Listening cards read the same way on every side. Copy this block
   byte for byte into every side of the IELTS Listening templates, after the kit (ielts-kit).
   A Script holds its lines split by ||, each opening with its speaker and sex, A(f): or B(m):,
   and an Exam's [Qn] right before the words that carry answer n; a line that does not open so
   is shown as it is. Audio, Audio 2 and Audio 3 hold the same lines in three accents: the
   note's Accent, then the next ones of UK, AU, US, CA, NZ, as Smart Notes' dialogue-audio tool
   voices them. */
window.IELTSListening = (function () {
  var K = window.IELTSKit, L = {};
  var ACCENTS = ["UK", "AU", "US", "CA", "NZ"];
  var SPOKEN = /^\s*([A-Z])\(([fm])\):\s*([\s\S]*)$/;
  var MARK = /\[Q(\d+)\]/g;
  var ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"",
    "&#39;": "'"};
  function plain(html) {
    return String(html).replace(/<[^>]*>/g, "")
      .replace(/&nbsp;|&amp;|&lt;|&gt;|&quot;|&#39;/g, function (e) { return ENTITIES[e]; })
      .replace(/\s+/g, " ").trim();
  }
  /* The accents of Audio, Audio 2 and Audio 3 from the note's Accent; [] for any other. */
  L.accents = function (accent) {
    var at = ACCENTS.indexOf(String(accent || "").trim().toUpperCase());
    if (at < 0) return [];
    return [0, 1, 2].map(function (n) { return ACCENTS[(at + n) % ACCENTS.length]; });
  };
  /* Which of Audio, Audio 2, Audio 3 (1, 2 or 3) the clips heard are: Memory Stages may put
     Audio 2 or Audio 3 in Audio's place on a front, which holds the other two to tell. */
  L.slot = function (heard, second, third) {
    function same(a, b) {
      return a.length > 0 && a.length === b.length && a.every(function (clip, i) {
        return clip.url === b[i].url;
      });
    }
    return same(heard, second) ? 2 : same(heard, third) ? 3 : 1;
  };
  /* A Script's lines, in order: {who, html, text, questions}. html shows each [Qn] as a small
     number, text is the words alone, questions the answers the line carries. */
  L.lines = function (script) {
    return K.parts(script).map(function (part) {
      var spoken = SPOKEN.exec(part), words = spoken ? spoken[3] : part, questions = [], m;
      MARK.lastIndex = 0;
      while ((m = MARK.exec(words))) questions.push(parseInt(m[1], 10));
      return {
        who: spoken ? spoken[1] : "",
        html: words.replace(MARK, function (mark, n) {
          return '<span class="ie-qtag">' + n + "</span>";
        }).trim(),
        text: plain(words.replace(MARK, "")),
        questions: questions
      };
    });
  };
  /* The lines drawn in box, one row each: the speaker, then the words. The rows, in order. */
  L.script = function (box, lines) {
    return lines.map(function (line) {
      var row = K.el(box, "div", "ie-sline");
      K.el(row, "span", "ie-who", line.who);
      K.el(row, "span", "ie-said ie-text").innerHTML = line.html;
      return row;
    });
  };
  /* Mark (cls) the first of needles any row's words hold; the mark, or null when none does. */
  L.mark = function (rows, needles, cls) {
    for (var i = 0; i < needles.length; i++) {
      for (var j = 0; j < rows.length; j++) {
        var hit = K.mark(rows[j].querySelector(".ie-said"), needles[i], cls);
        if (hit) return hit;
      }
    }
    return null;
  };
  return L;
})();
/* ielts-listening:end */
</script>
<script>
/* Catch back: what you wrote against the key (Anki's letter-by-letter comparison shown when it
   is wrong), the gap filled in, the script with the answer marked green and the traps amber, a
   ▶ for each accent (the one heard on the front outlined; R plays it), and what else the test
   accepts. Case and spacing never count; spelling does. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, L = window.IELTSListening;
  var verdict = document.getElementById("ie-verdict"), compare = document.getElementById("ie-compare");
  var gap = document.getElementById("ie-gap"), box = document.getElementById("ie-script");
  var buttons = document.getElementById("ie-accents");
  if (!K || !A || !L || !verdict || !compare || !gap || !box || !buttons) return;
  var answer = K.raw("answer"), accepted = K.parts(K.raw("accept"));
  function fold(text) {
    return String(text || "").replace(/[’‘ʼ]/g, "'").replace(/\s+/g, " ")
      .trim().toLowerCase();
  }
  /* What was typed, from Anki's comparison: the part before its arrow when it was wrong; ""
     when nothing was typed (the key alone); null when the side has no comparison. */
  function typed() {
    var code = compare.querySelector("#typeans");
    if (!code) return null;
    var text = String(code.textContent).replace(/ /g, " ");
    if (code.querySelector("#typearrow")) return text.split("↓")[0].trim();
    return code.querySelector(".typeGood, .typeBad, .typeMissed") ? text.trim() : "";
  }
  var said = typed(), right = said !== null && fold(said) === fold(answer);
  var other = said && !right && accepted.some(function (a) { return fold(a) === fold(said); });
  if (said === null) {
    verdict.textContent = "The answer: " + answer + " · grade yourself";
  } else if (right) {
    verdict.textContent = "✓ " + answer;
  } else if (other) {
    verdict.textContent = "≈ " + said + " is accepted in the test too · the key reads " + answer;
  } else {
    verdict.textContent = (said ? "✗ you wrote " + said : "✗ nothing written") +
      " · the answer is " + answer;
    compare.classList.toggle("ie-hide", !said);
  }
  verdict.className = "ie-verdict " + (said === null || other ? "ie-none" :
    right ? "ie-good" : "ie-wrong");
  /* The gap line with the answer in its blank. */
  var fill = document.createElement("b");
  fill.className = "ie-fill";
  fill.textContent = answer;
  var at = gap.innerHTML.search(/_{3,}/);
  if (answer && at >= 0) {
    var tail = gap.innerHTML.slice(at).replace(/^_+/, "");
    gap.innerHTML = gap.innerHTML.slice(0, at);
    gap.appendChild(fill);
    K.el(gap, "span").innerHTML = tail;
  }
  /* The script: the answer (or the form the speaker says) green, each trap said amber. */
  var rows = L.script(box, L.lines(K.html("script")));
  L.mark(rows, [answer].concat(accepted), "ie-ans");
  K.parts(K.raw("options")).forEach(function (trap) {
    var near = [answer].concat(accepted).some(function (a) {
      return fold(a).indexOf(fold(trap)) >= 0 || fold(trap).indexOf(fold(a)) >= 0;
    });
    if (!near) L.mark(rows, [trap], "ie-trap");
  });
  var list = document.getElementById("ie-accept");
  if (list) list.textContent = accepted.join(" · ");
  /* A ▶ for each accent the note holds; R plays the one heard on the front. */
  var accents = L.accents(K.raw("accent")), state = K.load(), heard = state && state.slot || 1;
  var all = [];
  ["a1", "a2", "a3"].forEach(function (role, i) {
    var clips = A.clips(role);
    if (!clips.length) return;
    all = all.concat(clips);
    var b = K.button(buttons, "ie-play" + (i + 1 === heard ? " ie-heard" : ""),
      "▶ " + (accents[i] || "voice " + (i + 1)), function () { A.play(clips, {}); });
    b.setAttribute("data-aud", role);
    if (i + 1 === heard) b.title = "The accent you heard";
  });
  A.aiVoice(document.getElementById("ie-ai"), all);
  A.replayWith(function () {
    var clips = A.clips("a" + heard);
    A.play(clips.length ? clips : A.clips("a1"), {});
  });
})();
</script>
```

### Echo

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    START_DELAY_MS: 300,    // the sentence plays this long after the card shows
    AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#Echo}}
<div class="ie ie-listening" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Listening</span><span class="ie-chip ie-kind">Echo</span><span class="ie-chip ie-hide" id="ie-accent"></span>
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  {{#Context}}<div class="ie-context">{{Context}}</div>{{/Context}}
  <div class="ie-row"><button type="button" class="ie-play" id="ie-play" data-aud="echo">▶ Play</button><span class="ie-status">R plays it again</span></div>
  <div class="ie-focus ie-blur" id="ie-echo">{{Echo}}</div>
  <div class="ie-ask">Say it back, word for word.</div>
  <div class="ie-problem ie-hide" id="ie-problem"></div>
  <div class="ie-foot"><span>Say it aloud as you heard it, then flip.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-accent">{{Accent}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="echo">{{Echo audio}}</span></div>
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
/* ielts-listening:begin */
/* IELTS Listening: what the Listening cards read the same way on every side. Copy this block
   byte for byte into every side of the IELTS Listening templates, after the kit (ielts-kit).
   A Script holds its lines split by ||, each opening with its speaker and sex, A(f): or B(m):,
   and an Exam's [Qn] right before the words that carry answer n; a line that does not open so
   is shown as it is. Audio, Audio 2 and Audio 3 hold the same lines in three accents: the
   note's Accent, then the next ones of UK, AU, US, CA, NZ, as Smart Notes' dialogue-audio tool
   voices them. */
window.IELTSListening = (function () {
  var K = window.IELTSKit, L = {};
  var ACCENTS = ["UK", "AU", "US", "CA", "NZ"];
  var SPOKEN = /^\s*([A-Z])\(([fm])\):\s*([\s\S]*)$/;
  var MARK = /\[Q(\d+)\]/g;
  var ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"",
    "&#39;": "'"};
  function plain(html) {
    return String(html).replace(/<[^>]*>/g, "")
      .replace(/&nbsp;|&amp;|&lt;|&gt;|&quot;|&#39;/g, function (e) { return ENTITIES[e]; })
      .replace(/\s+/g, " ").trim();
  }
  /* The accents of Audio, Audio 2 and Audio 3 from the note's Accent; [] for any other. */
  L.accents = function (accent) {
    var at = ACCENTS.indexOf(String(accent || "").trim().toUpperCase());
    if (at < 0) return [];
    return [0, 1, 2].map(function (n) { return ACCENTS[(at + n) % ACCENTS.length]; });
  };
  /* Which of Audio, Audio 2, Audio 3 (1, 2 or 3) the clips heard are: Memory Stages may put
     Audio 2 or Audio 3 in Audio's place on a front, which holds the other two to tell. */
  L.slot = function (heard, second, third) {
    function same(a, b) {
      return a.length > 0 && a.length === b.length && a.every(function (clip, i) {
        return clip.url === b[i].url;
      });
    }
    return same(heard, second) ? 2 : same(heard, third) ? 3 : 1;
  };
  /* A Script's lines, in order: {who, html, text, questions}. html shows each [Qn] as a small
     number, text is the words alone, questions the answers the line carries. */
  L.lines = function (script) {
    return K.parts(script).map(function (part) {
      var spoken = SPOKEN.exec(part), words = spoken ? spoken[3] : part, questions = [], m;
      MARK.lastIndex = 0;
      while ((m = MARK.exec(words))) questions.push(parseInt(m[1], 10));
      return {
        who: spoken ? spoken[1] : "",
        html: words.replace(MARK, function (mark, n) {
          return '<span class="ie-qtag">' + n + "</span>";
        }).trim(),
        text: plain(words.replace(MARK, "")),
        questions: questions
      };
    });
  };
  /* The lines drawn in box, one row each: the speaker, then the words. The rows, in order. */
  L.script = function (box, lines) {
    return lines.map(function (line) {
      var row = K.el(box, "div", "ie-sline");
      K.el(row, "span", "ie-who", line.who);
      K.el(row, "span", "ie-said ie-text").innerHTML = line.html;
      return row;
    });
  };
  /* Mark (cls) the first of needles any row's words hold; the mark, or null when none does. */
  L.mark = function (rows, needles, cls) {
    for (var i = 0; i < needles.length; i++) {
      for (var j = 0; j < rows.length; j++) {
        var hit = K.mark(rows[j].querySelector(".ie-said"), needles[i], cls);
        if (hit) return hit;
      }
    }
    return null;
  };
  return L;
})();
/* ielts-listening:end */
</script>
<script>
/* Echo front: the sentence plays with its text blurred; say it back, word for word. R or ▶
   plays it again. With Omnia, Voice Answer listens once it ends and checks what you said word
   by word. A note with no Echo audio yet shows the sentence, to read aloud. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, L = window.IELTSListening;
  var root = document.getElementById("ie-card"), echo = document.getElementById("ie-echo");
  var play = document.getElementById("ie-play"), problem = document.getElementById("ie-problem");
  var accent = document.getElementById("ie-accent");
  if (!K || !A || !L || !root || !echo || !play || !problem || !accent) return;
  var clips = A.clips("echo"), heard = L.accents(K.raw("accent"))[0];
  if (heard) {
    accent.textContent = heard;
    accent.classList.remove("ie-hide");
  }
  A.aiVoice(document.getElementById("ie-ai"), clips);
  function run() {
    if (clips.length) A.play(clips, {});
  }
  A.replayWith(run);
  play.addEventListener("click", run);
  if (!clips.length) {
    play.classList.add("ie-hide");
    echo.classList.remove("ie-blur");
    problem.textContent = "No Echo audio yet: make it with Smart Notes. Until then, read the sentence aloud.";
    problem.classList.remove("ie-hide");
    return;
  }
  setTimeout(function () {
    if (root.isConnected) run();
  }, CFG.START_DELAY_MS);
})();
</script>
{{/Echo}}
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
<div class="ie ie-listening ie-back" id="ie-card">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Listening</span><span class="ie-chip ie-kind">Echo</span>
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-label">What was said</div>
  <div class="ie-answer">{{Echo}}</div>
  <div class="ie-row"><button type="button" class="ie-play" id="ie-play" data-aud="echo">▶ Again</button><span class="ie-status">With Omnia, Voice Answer shows what you said, word by word</span></div>
  <div class="ie-label">In the conversation</div>
  <div class="ie-script" id="ie-script"></div>
  {{#VI}}<details class="ie-fold"><summary>VI</summary><div class="ie-fold-body">{{VI}}</div></details>{{/VI}}
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>Again: you could not say it · Good: word for word · Easy: at its speed, too.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-echo">{{Echo}}</div><div id="ie-d-script">{{Script}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="echo">{{Echo audio}}</span></div>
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
/* ielts-listening:begin */
/* IELTS Listening: what the Listening cards read the same way on every side. Copy this block
   byte for byte into every side of the IELTS Listening templates, after the kit (ielts-kit).
   A Script holds its lines split by ||, each opening with its speaker and sex, A(f): or B(m):,
   and an Exam's [Qn] right before the words that carry answer n; a line that does not open so
   is shown as it is. Audio, Audio 2 and Audio 3 hold the same lines in three accents: the
   note's Accent, then the next ones of UK, AU, US, CA, NZ, as Smart Notes' dialogue-audio tool
   voices them. */
window.IELTSListening = (function () {
  var K = window.IELTSKit, L = {};
  var ACCENTS = ["UK", "AU", "US", "CA", "NZ"];
  var SPOKEN = /^\s*([A-Z])\(([fm])\):\s*([\s\S]*)$/;
  var MARK = /\[Q(\d+)\]/g;
  var ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"",
    "&#39;": "'"};
  function plain(html) {
    return String(html).replace(/<[^>]*>/g, "")
      .replace(/&nbsp;|&amp;|&lt;|&gt;|&quot;|&#39;/g, function (e) { return ENTITIES[e]; })
      .replace(/\s+/g, " ").trim();
  }
  /* The accents of Audio, Audio 2 and Audio 3 from the note's Accent; [] for any other. */
  L.accents = function (accent) {
    var at = ACCENTS.indexOf(String(accent || "").trim().toUpperCase());
    if (at < 0) return [];
    return [0, 1, 2].map(function (n) { return ACCENTS[(at + n) % ACCENTS.length]; });
  };
  /* Which of Audio, Audio 2, Audio 3 (1, 2 or 3) the clips heard are: Memory Stages may put
     Audio 2 or Audio 3 in Audio's place on a front, which holds the other two to tell. */
  L.slot = function (heard, second, third) {
    function same(a, b) {
      return a.length > 0 && a.length === b.length && a.every(function (clip, i) {
        return clip.url === b[i].url;
      });
    }
    return same(heard, second) ? 2 : same(heard, third) ? 3 : 1;
  };
  /* A Script's lines, in order: {who, html, text, questions}. html shows each [Qn] as a small
     number, text is the words alone, questions the answers the line carries. */
  L.lines = function (script) {
    return K.parts(script).map(function (part) {
      var spoken = SPOKEN.exec(part), words = spoken ? spoken[3] : part, questions = [], m;
      MARK.lastIndex = 0;
      while ((m = MARK.exec(words))) questions.push(parseInt(m[1], 10));
      return {
        who: spoken ? spoken[1] : "",
        html: words.replace(MARK, function (mark, n) {
          return '<span class="ie-qtag">' + n + "</span>";
        }).trim(),
        text: plain(words.replace(MARK, "")),
        questions: questions
      };
    });
  };
  /* The lines drawn in box, one row each: the speaker, then the words. The rows, in order. */
  L.script = function (box, lines) {
    return lines.map(function (line) {
      var row = K.el(box, "div", "ie-sline");
      K.el(row, "span", "ie-who", line.who);
      K.el(row, "span", "ie-said ie-text").innerHTML = line.html;
      return row;
    });
  };
  /* Mark (cls) the first of needles any row's words hold; the mark, or null when none does. */
  L.mark = function (rows, needles, cls) {
    for (var i = 0; i < needles.length; i++) {
      for (var j = 0; j < rows.length; j++) {
        var hit = K.mark(rows[j].querySelector(".ie-said"), needles[i], cls);
        if (hit) return hit;
      }
    }
    return null;
  };
  return L;
})();
/* ielts-listening:end */
</script>
<script>
/* Echo back: the sentence, ▶ (and R) to hear it again, and the conversation it comes from with
   the sentence marked. */
(function () {
  var K = window.IELTSKit, A = window.IELTSAudio, L = window.IELTSListening;
  var play = document.getElementById("ie-play"), box = document.getElementById("ie-script");
  if (!K || !A || !L || !play || !box) return;
  L.mark(L.script(box, L.lines(K.html("script"))), [K.raw("echo")], "ie-ans");
  var clips = A.clips("echo");
  A.aiVoice(document.getElementById("ie-ai"), clips);
  function run() {
    if (clips.length) A.play(clips, {});
  }
  A.replayWith(run);
  play.addEventListener("click", run);
  if (!clips.length) play.classList.add("ie-hide");
})();
</script>
```

### Exam

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    MINUTES: 10,               // the time when ExamCard holds no number of minutes
    READ_SECONDS: 30,          // time to read the questions before the recording starts
    CHECK_SECONDS: 30,         // time to check your answers after it ends; then it is handed in
    AMBER_MINUTES: 5,          // the clock turns amber with this much time left,
    AMBER_SHARE: 0.25,         // or this share of the time, whichever is less
    FINISH_AT_TIME_UP: true,   // at 0:00 the paper is handed in, as in the test
    FLIP_AFTER_MS: 800,        // after I'm done, the card turns over this long after
    AV_LEAD_IN_MS: 300,        // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000           // after this much quiet, that silence plays before the next clip
  };
  /* ===== end of settings ===== */
</script>
{{#ExamCard}}
<div class="ie ie-listening ie-exam ie-on-right" id="ie-exam">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Listening</span><span class="ie-chip ie-kind">{{#Part}}Part {{Part}}{{/Part}}{{^Part}}Part{{/Part}}</span><span class="ie-chip ie-hide" id="ie-range"></span>
    <span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-stage"><button type="button" class="ie-play" id="ie-play" data-aud="exam">▶ Play now</button><span class="ie-phase" id="ie-phase"></span></div>
  <div class="ie-problem ie-hide" id="ie-noaudio"></div>
  <div class="ie-tabs"><button type="button" class="ie-tab" data-pane="left">Figure</button><button type="button" class="ie-tab" data-pane="right">Questions</button></div>
  <div class="ie-split">
    <div class="ie-pane ie-pane-left" id="ie-left">{{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}</div>
    <div class="ie-pane ie-pane-right" id="ie-right">
      <div class="ie-problem ie-hide" id="ie-problem"></div>
      <div class="ie-paper" id="ie-paper"></div>
    </div>
  </div>
  <div class="ie-bar"><div class="ie-nav" id="ie-nav"></div><button type="button" class="ie-btn ie-primary" id="ie-finish">I'm done</button></div>
  <div class="ie-result" id="ie-result"></div>
  <div class="ie-foot"><span id="ie-how">The recording plays once · select text to highlight it · tap a question's number to flag it · keys 1–4 pick, ← → move</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-examcard">{{ExamCard}}</div><div id="ie-d-sheet">{{Sheet}}</div><div id="ie-d-answers">{{Answers}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="exam">{{Exam audio}}</span></div>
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
/* ielts-listening:begin */
/* IELTS Listening: what the Listening cards read the same way on every side. Copy this block
   byte for byte into every side of the IELTS Listening templates, after the kit (ielts-kit).
   A Script holds its lines split by ||, each opening with its speaker and sex, A(f): or B(m):,
   and an Exam's [Qn] right before the words that carry answer n; a line that does not open so
   is shown as it is. Audio, Audio 2 and Audio 3 hold the same lines in three accents: the
   note's Accent, then the next ones of UK, AU, US, CA, NZ, as Smart Notes' dialogue-audio tool
   voices them. */
window.IELTSListening = (function () {
  var K = window.IELTSKit, L = {};
  var ACCENTS = ["UK", "AU", "US", "CA", "NZ"];
  var SPOKEN = /^\s*([A-Z])\(([fm])\):\s*([\s\S]*)$/;
  var MARK = /\[Q(\d+)\]/g;
  var ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"",
    "&#39;": "'"};
  function plain(html) {
    return String(html).replace(/<[^>]*>/g, "")
      .replace(/&nbsp;|&amp;|&lt;|&gt;|&quot;|&#39;/g, function (e) { return ENTITIES[e]; })
      .replace(/\s+/g, " ").trim();
  }
  /* The accents of Audio, Audio 2 and Audio 3 from the note's Accent; [] for any other. */
  L.accents = function (accent) {
    var at = ACCENTS.indexOf(String(accent || "").trim().toUpperCase());
    if (at < 0) return [];
    return [0, 1, 2].map(function (n) { return ACCENTS[(at + n) % ACCENTS.length]; });
  };
  /* Which of Audio, Audio 2, Audio 3 (1, 2 or 3) the clips heard are: Memory Stages may put
     Audio 2 or Audio 3 in Audio's place on a front, which holds the other two to tell. */
  L.slot = function (heard, second, third) {
    function same(a, b) {
      return a.length > 0 && a.length === b.length && a.every(function (clip, i) {
        return clip.url === b[i].url;
      });
    }
    return same(heard, second) ? 2 : same(heard, third) ? 3 : 1;
  };
  /* A Script's lines, in order: {who, html, text, questions}. html shows each [Qn] as a small
     number, text is the words alone, questions the answers the line carries. */
  L.lines = function (script) {
    return K.parts(script).map(function (part) {
      var spoken = SPOKEN.exec(part), words = spoken ? spoken[3] : part, questions = [], m;
      MARK.lastIndex = 0;
      while ((m = MARK.exec(words))) questions.push(parseInt(m[1], 10));
      return {
        who: spoken ? spoken[1] : "",
        html: words.replace(MARK, function (mark, n) {
          return '<span class="ie-qtag">' + n + "</span>";
        }).trim(),
        text: plain(words.replace(MARK, "")),
        questions: questions
      };
    });
  };
  /* The lines drawn in box, one row each: the speaker, then the words. The rows, in order. */
  L.script = function (box, lines) {
    return lines.map(function (line) {
      var row = K.el(box, "div", "ie-sline");
      K.el(row, "span", "ie-who", line.who);
      K.el(row, "span", "ie-said ie-text").innerHTML = line.html;
      return row;
    });
  };
  /* Mark (cls) the first of needles any row's words hold; the mark, or null when none does. */
  L.mark = function (rows, needles, cls) {
    for (var i = 0; i < needles.length; i++) {
      for (var j = 0; j < rows.length; j++) {
        var hit = K.mark(rows[j].querySelector(".ie-said"), needles[i], cls);
        if (hit) return hit;
      }
    }
    return null;
  };
  return L;
})();
/* ielts-listening:end */
</script>
<script>
/* ielts-listening-exam:begin */
/* IELTS Listening Exam: the question paper, its key and its cues, read the same way on both
   sides of the Exam card. Copy this block byte for byte into both, after the shared blocks. */
window.IELTSListeningExam = (function () {
  var K = window.IELTSKit, M = window.IELTSMarkup, X = {};
  /* {sheet, key} from the Sheet and Answers fields, or {sheet, error} naming the field and the
     line (a part, in Answers) that breaks the exam markup. */
  X.read = function () {
    var sheet = null;
    try {
      sheet = M.sheet.parse(K.html("sheet"));
      return {sheet: sheet, key: M.answers.parse(K.html("answers"), M.sheet.numbers(sheet))};
    } catch (e) {
      if (!(e instanceof M.MarkupError)) throw e;
      return {sheet: sheet, error: (sheet ? "Answers, part " : "Sheet, line ") + e.line +
        ": " + e.message};
    }
  };
  /* Where each answer is heard in a real recording, {question: seconds}: none when Cues is
     blank or does not read. */
  X.cues = function () {
    try {
      return M.cues.parse(K.raw("cues")).times;
    } catch (e) {
      if (!(e instanceof M.MarkupError)) throw e;
      return {};
    }
  };
  /* A markup error, shown where the questions would be. */
  X.problem = function (el, message) {
    el.textContent = "This card's " + message + ". Answer on paper, then flip and grade yourself.";
    el.classList.remove("ie-hide");
  };
  /* "Questions 1–10" for a sheet. */
  X.range = function (sheet) {
    var numbers = M.sheet.numbers(sheet), first = numbers[0], last = numbers[numbers.length - 1];
    return first === last ? "Question " + first : "Questions " + first + "–" + last;
  };
  return X;
})();
/* ielts-listening-exam:end */
</script>
<script>
/* Listening Exam front: one part of the computer-delivered test. CFG.READ_SECONDS to read the
   questions, then the Exam audio plays once, in order (▶ starts it early; R does nothing),
   then CFG.CHECK_SECONDS to check, and the paper is handed in; I'm done hands it in at any
   time. The clock counts down ExamCard's minutes. Handing in marks the paper, reports the
   score to Omnia's Answer Grading and turns the card over; without Omnia, Check marks it here
   and you grade yourself. A map or plan (Figure) sits beside the questions (tabs on a phone). */
(function () {
  var K = window.IELTSKit, S = window.IELTSShell, M = window.IELTSMarkup, P = window.IELTSPaper;
  var A = window.IELTSAudio, X = window.IELTSListeningExam, root = document.getElementById("ie-exam");
  if (!K || !S || !M || !P || !A || !X || !root) return;
  var paperBox = document.getElementById("ie-paper"), result = document.getElementById("ie-result");
  var how = document.getElementById("ie-how"), nav = document.getElementById("ie-nav");
  var range = document.getElementById("ie-range"), phase = document.getElementById("ie-phase");
  var play = document.getElementById("ie-play"), noAudio = document.getElementById("ie-noaudio");
  var read = X.read(), clips = A.clips("exam"), tab = S.tabs(root);
  var paper = null, navigator = null, sitting = null, stage = "read", timer = null, player = null;
  if (!document.getElementById("ie-left").querySelector(".ie-figure")) root.classList.add("ie-single");
  tab("right");
  S.highlight([document.getElementById("ie-left"), document.getElementById("ie-right")]);
  A.aiVoice(document.getElementById("ie-ai"), clips);
  A.once();
  if (read.error) {
    X.problem(document.getElementById("ie-problem"), read.error);
    paperBox.innerHTML = K.html("sheet");
    nav.classList.add("ie-hide");
  } else {
    range.textContent = X.range(read.sheet);
    range.classList.remove("ie-hide");
    paper = P.draw(paperBox, read.sheet, {changed: paint, focused: paint, flagged: paint});
    navigator = S.navigator(nav, paper.numbers, function (n) {
      tab("right");
      paper.focus(n);
    });
  }
  if (!clips.length) {
    play.classList.add("ie-hide");
    noAudio.textContent = "No Exam audio yet: make it with Smart Notes. Until then, hand in and read the script on the back.";
    noAudio.classList.remove("ie-hide");
  }
  sitting = S.sitting({
    root: root, minutes: parseFloat(K.raw("examcard")) || CFG.MINUTES,
    clock: document.getElementById("ie-clock"), amberMinutes: CFG.AMBER_MINUTES,
    amberShare: CFG.AMBER_SHARE, finishAtTimeUp: CFG.FINISH_AT_TIME_UP,
    button: document.getElementById("ie-finish"), finishLabel: "I'm done ▸", checkLabel: "Check",
    flipAfterMs: CFG.FLIP_AFTER_MS,
    collect: paper ? paper.given : null,
    score: paper ? function (given) {
      var marks = M.answers.mark(read.key, given), correct = 0;
      paper.numbers.forEach(function (n) { if (marks[n]) correct += 1; });
      return {correct: correct, total: paper.numbers.length, marks: marks};
    } : null,
    finished: function (state, live) {
      stage = "done";
      if (timer) timer.stop();
      if (player) player.stop();
      phase.textContent = "";
      play.classList.add("ie-hide");
      K.keys(root, null);
      root.classList.add("ie-done");
      if (!paper) return;
      paper.lock();
      result.textContent = state.correct + " / " + state.total + " right";
      result.className = "ie-result " + (state.correct === state.total ? "ie-good" : "ie-wrong");
      if (!live) {
        paper.show(state.marks, read.key);
        how.textContent = "Flip for the key and the script, then grade yourself";
      }
    }
  });
  /* The three stages: read, listen (the recording, once), check (then hand in). */
  function phaseClock(seconds, prefix, up) {
    phase.classList.remove("ie-amber", "ie-time-up");
    timer = K.clock(phase, seconds, {prefix: prefix, up: up});
  }
  function listen() {
    if (stage !== "read") return;
    stage = "listen";
    timer.stop();
    play.classList.add("ie-on");
    if (!clips.length) {
      check();
      return;
    }
    phase.classList.remove("ie-amber", "ie-time-up");
    phase.textContent = "Listening: the recording plays once";
    player = A.play(clips, {done: check});
  }
  function check() {
    if (stage !== "listen") return;
    stage = "check";
    play.classList.add("ie-hide");
    phaseClock(CFG.CHECK_SECONDS, "Check your answers · ", function () {
      sitting.finish("check");
    });
  }
  play.addEventListener("click", listen);
  phaseClock(CFG.READ_SECONDS, "Read the questions · ", listen);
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
    TARGET_BAND: 7.5,   // the band you aim for: the back says what it needs on this part
    CUE_BEFORE_S: 4,    // with Cues (a real recording), ▶ starts this long before the answer
    CUE_AFTER_S: 10,    // and stops this long after it
    // Listening: a raw score out of 40 and the band it is about (it varies a little from
    // test to test)
    BANDS: [[39, 9], [37, 8.5], [35, 8], [32, 7.5], [30, 7], [26, 6.5], [23, 6], [18, 5.5],
      [16, 5], [13, 4.5], [10, 4]],
    AV_LEAD_IN_MS: 300, // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000    // after this much quiet, that silence plays before the next clip
  };
  /* ===== end of settings ===== */
</script>
<div class="ie ie-listening ie-exam ie-back" id="ie-exam">
  <div class="ie-top">
    <span class="ie-chip ie-skill">Listening</span><span class="ie-chip ie-kind">{{#Part}}Part {{Part}}{{/Part}}{{^Part}}Part{{/Part}}</span><span class="ie-chip ie-hide" id="ie-range"></span>
    <span class="ie-spacer"></span><span class="ie-chip ie-ai ie-hide" id="ie-ai">AI voice</span><span class="ie-chip ie-band ie-hide" id="ie-band"></span>{{^Verified}}<span class="ie-chip ie-verify">verify</span>{{/Verified}}
  </div>
  <div class="ie-verdict" id="ie-verdict"></div>
  <div class="ie-grade" id="ie-grade"></div>
  <div class="ie-bandline" id="ie-bandline"></div>
  <div class="ie-problem ie-hide" id="ie-problem"></div>
  <div class="ie-results" id="ie-results"></div>
  {{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}
  <details class="ie-fold"><summary>Script</summary><div class="ie-fold-body"><div class="ie-script" id="ie-script"></div></div></details>
  {{#Source}}<details class="ie-fold"><summary>Source</summary><div class="ie-fold-body">{{Source}}{{#Verified}}<div class="ie-checked">checked: {{Verified}}</div>{{/Verified}}</div></details>{{/Source}}
  <div class="ie-foot"><span>▶ plays the words that give the answer; in the script the answers are green.</span><span class="ie-id">{{ID}}</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-sheet">{{Sheet}}</div><div id="ie-d-answers">{{Answers}}</div><div id="ie-d-script">{{Script}}</div><div id="ie-d-cues">{{Cues}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="exam">{{Exam audio}}</span></div>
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
/* ielts-listening:begin */
/* IELTS Listening: what the Listening cards read the same way on every side. Copy this block
   byte for byte into every side of the IELTS Listening templates, after the kit (ielts-kit).
   A Script holds its lines split by ||, each opening with its speaker and sex, A(f): or B(m):,
   and an Exam's [Qn] right before the words that carry answer n; a line that does not open so
   is shown as it is. Audio, Audio 2 and Audio 3 hold the same lines in three accents: the
   note's Accent, then the next ones of UK, AU, US, CA, NZ, as Smart Notes' dialogue-audio tool
   voices them. */
window.IELTSListening = (function () {
  var K = window.IELTSKit, L = {};
  var ACCENTS = ["UK", "AU", "US", "CA", "NZ"];
  var SPOKEN = /^\s*([A-Z])\(([fm])\):\s*([\s\S]*)$/;
  var MARK = /\[Q(\d+)\]/g;
  var ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"",
    "&#39;": "'"};
  function plain(html) {
    return String(html).replace(/<[^>]*>/g, "")
      .replace(/&nbsp;|&amp;|&lt;|&gt;|&quot;|&#39;/g, function (e) { return ENTITIES[e]; })
      .replace(/\s+/g, " ").trim();
  }
  /* The accents of Audio, Audio 2 and Audio 3 from the note's Accent; [] for any other. */
  L.accents = function (accent) {
    var at = ACCENTS.indexOf(String(accent || "").trim().toUpperCase());
    if (at < 0) return [];
    return [0, 1, 2].map(function (n) { return ACCENTS[(at + n) % ACCENTS.length]; });
  };
  /* Which of Audio, Audio 2, Audio 3 (1, 2 or 3) the clips heard are: Memory Stages may put
     Audio 2 or Audio 3 in Audio's place on a front, which holds the other two to tell. */
  L.slot = function (heard, second, third) {
    function same(a, b) {
      return a.length > 0 && a.length === b.length && a.every(function (clip, i) {
        return clip.url === b[i].url;
      });
    }
    return same(heard, second) ? 2 : same(heard, third) ? 3 : 1;
  };
  /* A Script's lines, in order: {who, html, text, questions}. html shows each [Qn] as a small
     number, text is the words alone, questions the answers the line carries. */
  L.lines = function (script) {
    return K.parts(script).map(function (part) {
      var spoken = SPOKEN.exec(part), words = spoken ? spoken[3] : part, questions = [], m;
      MARK.lastIndex = 0;
      while ((m = MARK.exec(words))) questions.push(parseInt(m[1], 10));
      return {
        who: spoken ? spoken[1] : "",
        html: words.replace(MARK, function (mark, n) {
          return '<span class="ie-qtag">' + n + "</span>";
        }).trim(),
        text: plain(words.replace(MARK, "")),
        questions: questions
      };
    });
  };
  /* The lines drawn in box, one row each: the speaker, then the words. The rows, in order. */
  L.script = function (box, lines) {
    return lines.map(function (line) {
      var row = K.el(box, "div", "ie-sline");
      K.el(row, "span", "ie-who", line.who);
      K.el(row, "span", "ie-said ie-text").innerHTML = line.html;
      return row;
    });
  };
  /* Mark (cls) the first of needles any row's words hold; the mark, or null when none does. */
  L.mark = function (rows, needles, cls) {
    for (var i = 0; i < needles.length; i++) {
      for (var j = 0; j < rows.length; j++) {
        var hit = K.mark(rows[j].querySelector(".ie-said"), needles[i], cls);
        if (hit) return hit;
      }
    }
    return null;
  };
  return L;
})();
/* ielts-listening:end */
</script>
<script>
/* ielts-listening-exam:begin */
/* IELTS Listening Exam: the question paper, its key and its cues, read the same way on both
   sides of the Exam card. Copy this block byte for byte into both, after the shared blocks. */
window.IELTSListeningExam = (function () {
  var K = window.IELTSKit, M = window.IELTSMarkup, X = {};
  /* {sheet, key} from the Sheet and Answers fields, or {sheet, error} naming the field and the
     line (a part, in Answers) that breaks the exam markup. */
  X.read = function () {
    var sheet = null;
    try {
      sheet = M.sheet.parse(K.html("sheet"));
      return {sheet: sheet, key: M.answers.parse(K.html("answers"), M.sheet.numbers(sheet))};
    } catch (e) {
      if (!(e instanceof M.MarkupError)) throw e;
      return {sheet: sheet, error: (sheet ? "Answers, part " : "Sheet, line ") + e.line +
        ": " + e.message};
    }
  };
  /* Where each answer is heard in a real recording, {question: seconds}: none when Cues is
     blank or does not read. */
  X.cues = function () {
    try {
      return M.cues.parse(K.raw("cues")).times;
    } catch (e) {
      if (!(e instanceof M.MarkupError)) throw e;
      return {};
    }
  };
  /* A markup error, shown where the questions would be. */
  X.problem = function (el, message) {
    el.textContent = "This card's " + message + ". Answer on paper, then flip and grade yourself.";
    el.classList.remove("ie-hide");
  };
  /* "Questions 1–10" for a sheet. */
  X.range = function (sheet) {
    var numbers = M.sheet.numbers(sheet), first = numbers[0], last = numbers[numbers.length - 1];
    return first === last ? "Question " + first : "Questions " + first + "–" + last;
  };
  return X;
})();
/* ielts-listening-exam:end */
</script>
<script>
/* Listening Exam back: the score, about what band it is, and each question right or wrong
   with the key, a ▶ for the words that give it (its [Qn] line of the Exam audio, or with Cues
   a stretch of the recording) and that line of the script; the whole script folded, with the
   answers green. A card turned over before I'm done is scored and reported here. */
(function () {
  var K = window.IELTSKit, S = window.IELTSShell, M = window.IELTSMarkup, P = window.IELTSPaper;
  var A = window.IELTSAudio, L = window.IELTSListening, X = window.IELTSListeningExam;
  var verdict = document.getElementById("ie-verdict"), grade = document.getElementById("ie-grade");
  var bandline = document.getElementById("ie-bandline"), results = document.getElementById("ie-results");
  var box = document.getElementById("ie-script"), range = document.getElementById("ie-range");
  if (!K || !S || !M || !P || !A || !L || !X || !verdict || !grade || !bandline || !results ||
    !box || !range) return;
  var read = X.read(), clips = A.clips("exam"), lines = L.lines(K.html("script"));
  var rows = L.script(box, lines);
  A.aiVoice(document.getElementById("ie-ai"), clips);
  A.once();
  if (read.error) {
    X.problem(document.getElementById("ie-problem"), read.error);
    verdict.textContent = "Check your answers against the key, then grade yourself";
    K.el(results, "div", "ie-raw", K.raw("answers"));
    return;
  }
  range.textContent = X.range(read.sheet);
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
    verdict.textContent = state.correct + " / " + state.total + " right";
    verdict.className = "ie-verdict " + (state.correct === state.total ? "ie-good" : "ie-wrong");
    bandline.textContent = band(state.correct, state.total);
    graded(state.graded);
  } else {
    verdict.textContent = "Not answered here: check your answers against the key, then grade yourself";
    verdict.className = "ie-verdict ie-none";
  }
  /* The line of the script each question is marked on, and its key green there when it is
     written words (a letter answer is not said as one). */
  function lineOf(n) {
    for (var i = 0; i < lines.length; i++) {
      if (lines[i].questions.indexOf(n) >= 0) return i;
    }
    return -1;
  }
  read.sheet.groups.forEach(function (g) {
    if (M.sheet.GAP_KINDS.indexOf(g.kind) < 0) return;
    for (var n = g.first; n <= g.last; n++) {
      var at = lineOf(n), key = M.answers.answer(read.key, n);
      if (at < 0 || !key) continue;
      L.mark([rows[at]], key.forms.slice().sort(function (a, b) { return b.length - a.length; }),
        "ie-ans");
    }
  });
  var cues = X.cues();
  /* What ▶ plays for question n: a stretch of the recording around its cue, or the Exam audio
     clip of its line when the audio holds one clip per script line; null when neither. */
  function stretch(n) {
    if (cues[n] !== undefined && clips.length) {
      var start = Math.max(0, cues[n] - CFG.CUE_BEFORE_S), end = cues[n] + CFG.CUE_AFTER_S;
      return [{file: clips[0].file, start: start, end: end,
        url: clips[0].file + "#t=" + start + "," + end}];
    }
    var at = lineOf(n);
    return at >= 0 && clips.length === lines.length ? [clips[at]] : null;
  }
  P.results(results, read.sheet, read.key, state ? state.given : null, state ? state.marks : null,
    function (row, n) {
      var heard = stretch(n), at = lineOf(n);
      if (heard) K.button(row, "ie-play ie-play-small", "▶", function () { A.play(heard, {}); });
      if (at >= 0) K.el(row, "div", "ie-res-why", "“" + lines[at].text + "”");
    });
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

/* IELTS Listening's own: its colour, the gap line, the script, the blurred Echo, the Exam's
   stages. */
.card { --ie-skill: #2f6fed; --ie-skill-bg: #e6eefe; }
.card.nightMode, .card.night_mode, .nightMode .card, .night_mode .card { --ie-skill: #8fb3ff; --ie-skill-bg: #1d2a47; }
.ie-context { font-size: 15px; color: var(--ie-ink-2); margin: 0 0 10px; }
.ie-gapline { font-size: 24px; font-weight: 600; line-height: 1.35; margin: 12px 0 4px; }
.ie-gapline.ie-small { font-size: 17px; font-weight: 500; color: var(--ie-ink-2); margin: 6px 0 10px; }
.ie-later { visibility: hidden; }
.ie-fill { color: var(--ie-ok); background: var(--ie-ok-bg); border-radius: 6px; padding: 0 6px; }
.ie-instruction { font-size: 13px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--ie-ink-3); margin: 0 0 10px; }
.ie-typebox { margin: 4px 0 8px; }
.ie-typebox input { width: 100%; max-width: 440px; box-sizing: border-box; font-size: 20px !important; color: var(--ie-ink); background: var(--ie-soft); border: 1.5px solid var(--ie-line); border-radius: 8px; padding: 6px 10px; }
.ie-typebox input:focus { outline: none; border-color: var(--ie-accent); }
.ie-compare { font-size: 18px; margin: 4px 0 10px; }
.ie-blur { filter: blur(7px); user-select: none; -webkit-user-select: none; }
.ie-script { display: flex; flex-direction: column; gap: 4px; margin: 8px 0; }
.ie-sline { display: flex; gap: 8px; align-items: baseline; font-size: 16px; line-height: 1.5; }
.ie-who { flex: none; min-width: 1.2em; font-weight: 800; color: var(--ie-skill); }
.ie-who:empty { display: none; }
.ie-qtag { font-size: 11px; font-weight: 800; color: var(--ie-ink-2); background: var(--ie-chip); border-radius: 4px; padding: 0 4px; margin-right: 2px; vertical-align: 1px; }
mark.ie-ans { background: var(--ie-ok-bg); color: var(--ie-ok); font-weight: 700; border-radius: 3px; }
mark.ie-trap { background: var(--ie-warn-bg); color: var(--ie-warn); border-radius: 3px; }
.ie-trapline { border-left-color: var(--ie-warn); }
.ie-accept { font-size: 15px; color: var(--ie-ink-2); margin: 6px 0; }
.ie-play.ie-heard { box-shadow: inset 0 0 0 2px var(--ie-skill); }
.ie-play.ie-on { opacity: .55; cursor: default; }
.ie-play-small { padding: 0 9px; font-size: 12px; }
.ie-stage { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 0 0 10px; }
.ie-phase { font-size: 15px; font-weight: 700; color: var(--ie-ink-2); font-variant-numeric: tabular-nums; }
.ie-phase.ie-amber, .ie-phase.ie-time-up { color: var(--ie-warn); }
.ie-bandline { font-size: 15px; color: var(--ie-ink-2); margin: 0 0 8px; }
.ie-bandline:empty { display: none; }
.ie-single .ie-tabs, .ie-single .ie-pane-left { display: none !important; }
.ie-single .ie-pane-right { display: block !important; }
```

## Tools

### dialogue-audio

```python
# omnia-user-tool: {"prompt": "Voice an IELTS Listening note with Edge voices: the Script one clip per line, each speaker in the voice of the note's Accent (Audio 2 and Audio 3: the next accents) and of their sex; the Echo sentence in the voice of the line that holds it; or a Speaking Exam's labelled parts in the examiner's voice. Never speak a [Qn] marker."}
"""IELTS dialogue audio: a note's lines in the voices of their speakers, as HTML5 audio.

Modes (``mode``):

* ``lines``: every line of the Script (``A(f): ... || B(m): ...``), one clip each, in order.
  A speaker's voice is of their sex, in the accent of ``accent_slot``: 1 is the note's Accent,
  2 and 3 the next ones of UK, AU, US, CA, NZ (Audio 2, Audio 3). A second speaker of the same
  sex takes the next accent's voice, so two people never sound alike. ``[Qn]`` markers are
  never spoken.
* ``line``: the source field (the Echo sentence), one clip, in the voice of the Script line
  that holds it (else the first speaker's).
* ``labelled``: each ``||`` part of the source field (a Speaking Exam's ``P1: ...`` lines), its
  label dropped, in the examiner's voice.

Each clip is ``ielts-<12 hex of sha1(voice and text)>.<ext>`` in the media folder: made once,
then reused by every note that says the same words in the same voice. The field gets one
``<audio>`` element per clip, which the IELTS cards play in order (the Exam's back plays the
clip of the line a question is marked on). ``when_field`` names a field a note must fill for
the row to run: Gap for a clip note's rows, ExamCard for an exam note's.

The line rule is the IELTS exam markup's (its Script parser), restated: a user tool imports
only Smart Notes' tool surface.
"""

from __future__ import annotations

import hashlib
import os
import re
import uuid
from dataclasses import dataclass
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
#: The fields of the IELTS Listening note type the modes read besides the source.
ACCENT_FIELD = "Accent"
SCRIPT_FIELD = "Script"
MODES = ("lines", "line", "labelled")

_SPOKEN = re.compile(r"([A-Z])\(([fm])\):(.*)", re.DOTALL)
_MARK = re.compile(r"\[Q(\d+)\]")
_LABEL = re.compile(r"^P[1-3]\s*:\s*")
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


@dataclass(frozen=True)
class SpokenLine:
    """One line of a Script: its speaker's letter and sex, and its words (markers dropped)."""

    speaker: str
    sex: str
    text: str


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


class DialogueAudioParams(PersistedModel):
    """Options for the IELTS dialogue audio."""

    source_field: str = Field(
        "Script",
        description="What to speak: the Script (lines), the Echo sentence (line), FollowUps (labelled).",
    )
    mode: str = Field("lines", description="lines, line or labelled.")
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
        "One clip per Script line in the speakers' accent and sex, the Echo line, or an "
        "exam's labelled parts."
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
            raise ToolError(f"unknown mode {mode!r}: lines, line or labelled")
        accent = _plain(_field(fields, ACCENT_FIELD)).upper()
        cast = VoiceCast(accent, int(params.get("accent_slot", 1) or 1))
        if mode == "lines":
            return [(cast.voice(line), line.text) for line in DialogueScript.lines(source)]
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
