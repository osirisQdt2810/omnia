# IELTS Listening

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "ielts-listening",
  "title": "IELTS Listening",
  "intro": {
    "en": "Conversations as in the Listening test. Write the missing words, then whole sentences as you hear them.",
    "vi": "Các đoạn hội thoại như trong bài thi Listening. Viết những từ còn thiếu, rồi chép lại trọn câu."
  },
  "summary": "IELTS Academic Listening in one note type. A lesson note holds a whole conversation, idea by idea, and makes two cards that open one after another: Fill in (hear each part and write the missing words, spelt as the test wants, past the traps it sets) and Dictation (hear one sentence of each part and write it word for word). An exam note makes one Exam card: a whole part of the test, laid out like the computer-delivered test, the recording played once, marked for you. Smart Notes makes the audio, in several accents. No notes are included: add your own. Not affiliated with or endorsed by the IELTS partners.",
  "summaries": {
    "vi": "IELTS Academic Listening trong một note type. Một note bài học chứa trọn một đoạn hội thoại, chia theo từng ý, và tạo hai thẻ lần lượt mở ra: Fill in (nghe từng đoạn và viết những từ còn thiếu, đúng chính tả như bài thi yêu cầu, vượt qua các bẫy của bài thi) và Dictation (nghe một câu của mỗi đoạn và chép lại đúng từng từ). Một note bài thi tạo một thẻ Exam: cả một phần của bài thi, trình bày như bài thi trên máy tính, bản ghi âm chỉ phát một lần, và được chấm sẵn cho bạn. Smart Notes tạo audio, bằng nhiều giọng (accent) khác nhau. Mẫu không kèm note nào: hãy thêm note của bạn. Không liên kết với, cũng không được các đối tác IELTS chứng thực."
  },
  "version": "2.2.1",
  "quick_asks": [
    {
      "id": "explain_trap",
      "name": {
        "en": "Where the traps are",
        "vi": "Bẫy nằm ở đâu"
      },
      "text": "This is an IELTS Listening lesson, “{{Title}}”, part by part: {{Ideas}}. In each part, answer: is the answer, a [[ ]] is around the words that say it, and trap: is a note on the trap. For each part, give one short bullet: which words lead a listener to a wrong answer, and how a native speaker says the words that give the right one. Then one last bullet: the kind of trap to listen for in other recordings. Keep it short: a list, not an essay.",
      "cards": [
        "Fill in"
      ]
    },
    {
      "id": "fast_speech",
      "name": {
        "en": "How it sounds at speed",
        "vi": "Nói nhanh nghe thế nào"
      },
      "text": "These are the parts of an IELTS Listening lesson: {{Ideas}}. The sentence after each say: is the one I write down from hearing it. For the two hardest of those sentences to hear, tell me how a native speaker really says them at normal speed: which words carry the stress; which small words become weak, with how they sound; where two words join or a sound disappears; and what a learner is most likely to hear instead. End with each sentence written once with the stressed words in bold.",
      "cards": [
        "Dictation"
      ]
    },
    {
      "id": "useful_phrases",
      "name": {
        "en": "Phrases to keep",
        "vi": "Cụm từ nên giữ"
      },
      "text": "From this recording, pick the three or four everyday phrases most worth learning: {{Ideas}}. For each, give a bullet with what it means here, how formal it is, and one new, natural example sentence. Leave out names, numbers and words any beginner knows. Keep it short.",
      "cards": [
        "Fill in",
        "Dictation"
      ]
    },
    {
      "id": "quiz_me",
      "name": {
        "en": "Quiz me on a trap",
        "vi": "Đố tôi một bẫy tương tự"
      },
      "text": "Quiz me on traps like the ones in this IELTS Listening recording: {{Ideas}}. Write one new exchange of two or three lines, on another topic, with the same kind of trap, then one gap for me to fill with at most two words or a number. Ask only that one question and do not give its solution. When I reply, tell me whether I am right and why, in 2 sentences, then give the next one, a little harder.",
      "cards": [
        "Fill in"
      ],
      "remember": false
    }
  ],
  "changes": [
    {
      "version": "2.2.1",
      "en": [
        "IELTS Dialogue Audio: an exam's examiner may speak with a voice you choose, as in the Speaking lessons. Nothing changes until you choose one."
      ],
      "vi": [
        "IELTS Dialogue Audio: giám khảo của đề thi có thể nói bằng giọng bạn chọn, như trong bài học Speaking. Chưa chọn thì mọi thứ vẫn như cũ."
      ]
    },
    {
      "version": "2.2.0",
      "en": [
        "Idea by Idea's settings: choose what grades the card (the lowest idea, the average, the share right) and whether what is said first plays every time, the first time only, or when you press play. Nothing changes until you change it.",
        "Target Band: set the band you aim for once, or one for each skill. The Exam card uses it instead of 7.5. Nothing changes until you change it."
      ],
      "vi": [
        "Cài đặt của Idea by Idea: chọn thẻ được chấm theo gì (ý thấp nhất, trung bình, tỉ lệ đúng) và lời mở đầu phát mọi lần, chỉ lần đầu, hay khi bạn nhấn phát. Chưa đổi thì mọi thứ vẫn như cũ.",
        "Target Band: đặt một lần band bạn nhắm tới, hoặc mỗi kỹ năng một band. Thẻ Exam dùng nó thay cho 7.5. Chưa đổi thì mọi thứ vẫn như cũ."
      ]
    },
    {
      "version": "2.1.4",
      "en": [
        "Internal change shared with the interview cards; nothing to do."
      ],
      "vi": [
        "Thay đổi bên trong, dùng chung với thẻ phỏng vấn; bạn không cần làm gì."
      ]
    },
    {
      "version": "2.1.3",
      "en": [
        "The keyboard works from anywhere on the card. What you type goes into the box even after a click beside it. A wrong word is always Again. Anki's own one-letter keys, such as E, rest until the question is answered."
      ],
      "vi": [
        "Bàn phím dùng được từ bất cứ chỗ nào trên thẻ. Bạn gõ gì cũng vào ô trả lời, kể cả sau khi nhấn chuột ra ngoài ô. Từ sai luôn là Again. Các phím một chữ của Anki, như E, tạm nghỉ cho đến khi câu hỏi được trả lời."
      ]
    },
    {
      "version": "2.1.2",
      "en": [
        "Your answers are kept while you work: when Anki draws the card again, or you leave for the deck list and come back, you go on at the same gap with your words still in the box, and the narrator does not start over."
      ],
      "vi": [
        "Câu trả lời được giữ khi bạn đang làm: khi Anki vẽ lại thẻ, hoặc bạn ra danh sách bộ thẻ rồi quay lại, bạn làm tiếp ở đúng chỗ trống đó, chữ vẫn còn trong ô, và người dẫn không đọc lại từ đầu."
      ]
    },
    {
      "version": "2.1.1",
      "en": [
        "The script its cards share with IELTS Speaking's new lessons is a newer one; the cards look and work the same.",
        "The narrator has a voice of their own again: Edge now speaks the former one as the British woman of the recordings. To hear it in a lesson you have, clear its audio fields and generate them again."
      ],
      "vi": [
        "Phần script dùng chung với các bài học mới của IELTS Speaking được cập nhật; thẻ vẫn trông và chạy như cũ.",
        "Người dẫn lại có giọng riêng: Edge nay đọc giọng cũ bằng chính giọng người phụ nữ Anh trong các bài nghe. Muốn nghe giọng mới ở bài đã có, hãy xóa các field audio của bài đó rồi tạo lại."
      ]
    },
    {
      "version": "2.1.0",
      "en": [
        "A lesson now opens as the test does: a narrator says who is speaking and what to do, a short silence follows, then the conversation plays from its first line to its last. Press the play button or Enter to skip the narrator.",
        "It sounds like what it is: a phone call rings and has the sound of the line, a lecture its hall. A tag such as scene::phone or scene::room on the note changes it.",
        "Dictation plays each part of the conversation, then the sentence to write; the play button repeats the sentence. Full conversation plays the whole recording and marks the line being said.",
        "Lessons you have still play. To hear the narrator and every line, clear their audio fields and generate them again."
      ],
      "vi": [
        "Bài học giờ mở ra như bài thi thật: người dẫn nói ai đang nói chuyện và bạn cần làm gì, im lặng một chút, rồi hội thoại phát từ câu đầu đến câu cuối. Nhấn nút phát hoặc Enter để bỏ qua người dẫn.",
        "Âm thanh đúng với tình huống: cuộc gọi có tiếng chuông và tiếng đường dây, bài giảng có tiếng hội trường. Tag như scene::phone hoặc scene::room trên note sẽ đổi điều này.",
        "Dictation phát từng đoạn hội thoại, rồi phát lại câu cần viết; nút phát lặp lại câu đó. Full conversation phát trọn bản ghi và đánh dấu câu đang nói.",
        "Các bài bạn đang có vẫn phát được. Để nghe người dẫn và mọi câu, hãy xóa các trường audio của chúng rồi tạo lại."
      ]
    },
    {
      "version": "2.0.0",
      "en": [
        "A note is now a whole lesson. Its new cards, Fill in and Dictation, open on the title, the situation and the task, then ask one part after another; hover a tab to see its lines.",
        "Voice and Auto on the card switch Voice Answer and Auto Flip on for it: they work on each part as they do on a card. The card gets its lowest part's grade.",
        "The Exam card has the new look, and its results show each question's words beside the script.",
        "Your old cards (Catch, Echo) stay as they are; new notes do not make them, and their audio is no longer generated. Anki may announce new cards for your old notes: there are none. The next sync is a full one."
      ],
      "vi": [
        "Một note giờ là trọn một bài. Các thẻ mới, Fill in và Dictation, mở ra với tên bài, tình huống và yêu cầu, rồi hỏi lần lượt từng ý; rê chuột vào một tab để xem lời thoại của ý đó.",
        "Voice và Auto trên thẻ bật Voice Answer và Auto Flip cho thẻ đó: chúng chạy cho từng ý như với một thẻ. Thẻ nhận điểm của ý thấp nhất.",
        "Thẻ Exam có giao diện mới, và phần kết quả hiện lời của từng câu hỏi bên cạnh lời thoại.",
        "Các thẻ cũ của bạn (Catch, Echo) giữ nguyên; note mới không tạo chúng nữa và audio của chúng không còn được tạo. Anki có thể báo sẽ có thẻ mới cho note cũ: thực ra không có. Lần đồng bộ tới là đồng bộ toàn phần."
      ]
    },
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
      "Dictation": {
        "unlocks_after": "Fill in"
      }
    }
  },
  "settings": {
    "answer_grading": {
      "cards": {
        "Fill in": {
          "threshold": 1.0,
          "again_threshold": 0.97,
          "case_sensitive": false
        },
        "Dictation": {
          "threshold": 0.96,
          "again_threshold": 0.86,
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
        "Fill in": {
          "mode": "auto",
          "say_verdict": true,
          "say_again_when_wrong": true,
          "say_again_tries": 3,
          "move_on_when_right": true,
          "grade_from_coverage": true
        },
        "Dictation": {
          "mode": "auto",
          "say_verdict": true,
          "say_again_when_wrong": true,
          "say_again_tries": 3,
          "move_on_when_right": true,
          "grade_from_coverage": true,
          "good_from": 0.9,
          "hard_from": 0.7,
          "easy_from": 1.0
        }
      },
      "off": [
        ""
      ]
    },
    "auto_flip": {
      "cards": {
        "Fill in": {
          "mode": "auto",
          "delay_question_seconds": 15,
          "delay_answer_seconds": 5
        },
        "Dictation": {
          "mode": "auto",
          "delay_question_seconds": 30,
          "delay_answer_seconds": 8
        }
      },
      "off": [
        "Fill in",
        "Dictation",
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
      "card": "Fill in, Dictation",
      "feature": "Idea by Idea",
      "setting": "On (set up by Install)",
      "why": "Auto Flip, Voice Answer and Answer Grading then work on each part of the lesson, and the card gets its lowest part's grade."
    },
    {
      "card": "Fill in, Dictation",
      "feature": "Memory Stages",
      "setting": "On (set up by Install): Dictation opens after Fill in. For this note type: secure at 10 days and 85%, 10 notes unlocked a day",
      "why": "You write a conversation's sentences once you can catch its answers."
    },
    {
      "card": "Fill in",
      "feature": "Answer Grading",
      "setting": "On; for the Fill in card: Pass mark 1.0, Again below 0.97, Case counts off",
      "why": "As in the test, one wrong letter makes the answer wrong (Again) and a capital letter does not count."
    },
    {
      "card": "Dictation",
      "feature": "Answer Grading",
      "setting": "On; for the Dictation card: Pass mark 0.96, Again below 0.86, Case counts off",
      "why": "Typing is measured letter by letter: these are about nine words in ten right for Good, seven in ten for Hard."
    },
    {
      "card": "Fill in, Dictation",
      "feature": "Voice Answer",
      "setting": "On for these two cards (set up by Install): hands-free, Say the verdict, Say it again when it was wrong (3 tries), Move on when it was right, Grade spoken answers",
      "why": "It hears each answer where you would type it. The Voice switch on the card turns it off for that kind of card."
    },
    {
      "card": "Fill in, Dictation",
      "feature": "Auto Flip",
      "setting": "Set up but off until you press Auto on the card: 15 s and 5 s for Fill in, 30 s and 8 s for Dictation; off for the Exam card",
      "why": "It shows a part's answer when its time is up, then goes on to the next part."
    },
    {
      "card": "Exam",
      "feature": "Answer Grading",
      "setting": "For the Exam card: Good from 80%, Hard from 65%, Slower than 0 (off)",
      "why": "A part is graded by the share it got right; its time is the recording's."
    },
    {
      "card": "Fill in, Dictation",
      "feature": "Audio Speed",
      "setting": "On; off for the Exam card (set up by Install)",
      "why": "It slows a conversation while you learn it; the Exam plays at the test's own speed."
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
      "setting": "FSRS on, desired retention 0.85; Fill in and Dictation in IELTS::1 Listening::1 Learning (1 Fill in, 2 Dictation), the Exam in IELTS::1 Listening::2 Exam",
      "why": "The IELTS bundle's Study Path opens an Exam once most of its section's Fill in cards are secure."
    }
  ],
  "features": {
    "lesson_walk": {
      "default_on": true,
      "note_type": {
        "enabled": true
      }
    },
    "target_band": {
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
    "Verified",
    "Title",
    "Task",
    "Speakers",
    "Topic",
    "Ideas",
    "Cues 2",
    "Cues 3"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Fill in

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    LOOK: "dark",               // "auto": light when Anki is light
    NARRATOR_PAUSE_SECONDS: 2.5, // the silence between the narrator and the conversation
    READ_SECONDS: 3,            // with no narrator: time to read before the first audio
    AUTO_QUESTION_SECONDS: 15,  // Auto without Omnia: the answer shows after this long,
    AUTO_ANSWER_SECONDS: 5,     // and the next part comes this long after it
    AV_LEAD_IN_MS: 300,         // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,           // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300       // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#Ideas}}
<div class="lc lc-listening" id="lc" lang="en" data-omnia-walk="fill" data-topic="{{Topic}}">
  <header class="lc-hero">
    <div class="lc-scene"></div>
    <div class="lc-title"><span class="lc-kind" id="lc-kind">Listening{{#Part}} Part {{Part}}{{/Part}}</span><h1>{{Title}}</h1><p class="lc-situation">{{Context}}</p><p class="lc-task" id="lc-task">{{Task}}</p></div>
  </header>
  <div class="lc-problems"></div>
  <details class="lc-foot"><summary>About this lesson</summary><p>{{ID}}{{#Source}} · Source: {{Source}}{{/Source}}{{^Verified}} · Not checked yet{{/Verified}}<span class="ie-hide" id="ie-ai"> · AI voices</span><span class="ie-hide" id="ie-band"></span></p></details>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-part">{{Part}}</div><div id="ie-d-context">{{Context}}</div><div id="ie-d-task">{{Task}}</div><div id="ie-d-accent">{{Accent}}</div><div id="ie-d-ideas">{{Ideas}}</div><div id="ie-d-speakers">{{Speakers}}</div><div id="ie-d-cues">{{Cues}}</div><div id="ie-d-cues2">{{Cues 2}}</div><div id="ie-d-cues3">{{Cues 3}}</div></div>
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
</script>
<script>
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
</script>
<script>
/* lesson-sound:begin */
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
/* lesson-sound:end */
</script>
<script>
/* lesson-recording:begin */
/* A listening lesson's recording, first word to last: what the Ideas field says is heard, and the
   sound of it in an audio field. Written in docs/samples/shared/lesson/recording.js: edit it
   there. It uses the kit (IELTSKit), the player (IELTSAudio), LessonCard and LessonSound. Ideas:
     narrator: You will hear a woman phoning a sports centre.    above the first idea, read out
     narrator: Complete the form. Write one word for each answer.    before it; the last line is
                                        the task. With none, the Context and the Task are read.
     ~ B(m): Bankside Sports Centre, hello.     a linking line: heard, never asked about
     ## Day | Day: ___ morning          the tab and the line of the sheet
     answer: Saturday                   also: other forms the test accepts, split by ||
     B(m): I was hoping for Friday.     a voiced line: the speaker's letter and sex
     A(f): There's space on [[Saturday]].     [[ ]]: the words that say the answer
     ~ B(m): Saturday it is, then.      it leads into the next idea and is heard with it; after
                                        the last idea, the lines that close the conversation
     trap: ...   say: the sentence Dictation asks (an idea without one is left out there)   vi: ...
   The Speakers field names the letters: A = Staff || B = Visitor.
   Audio, Audio 2 and Audio 3 each hold one of:
     one clip per line, the narrator's first, then every line in order;
     one recording whose Cues (Cues 2, Cues 3) say when each line starts: n1@0 and n2@00:05 for the
       narrator, 0.1@00:12.4 for the first line above the first idea, 1.2@00:21 for the second
       line of idea 1 (an end may follow: 1.2@00:21-00:25), 1s@00:15-00:17.2 for its say sentence;
     what older notes hold: one clip per line but for the narrator and the ~ lines, one per idea,
       or a recording whose Cues time only the ideas, 1@00:12.4-00:21.
   Echo audio holds Dictation's own task read out (or not), then one clip per say sentence; the
   task alone where Cues times the sentences. */
window.LessonRecording = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, R = {};
  var KEYS = ["narrator", "answer", "also", "wrong", "trap", "say", "vi"];
  var SPOKEN = /^([A-Z])\(([fm])\):\s*(.+)$/;
  var CUE = /^(n?\d+(?:\.\d+)?s?)\s*@\s*([\d:.]+)(?:\s*-\s*([\d:.]+))?$/;

  function field(name) { return document.getElementById("ie-d-" + name); }
  function seconds(stamp) {
    return stamp.split(":").reduce(function (sum, part) { return sum * 60 + parseFloat(part); }, 0);
  }
  /* {narrator: [text], ideas, problems}: every line is {who, letter, text, between, key}, key its
     name in Cues; an idea's heard lines are its own and those that lead into it. */
  R.read = function () {
    var found = C.parse(field("ideas"), KEYS), names = {}, problems = [];
    C.parts(K.raw("speakers")).forEach(function (part) {
      var pair = /^([A-Z])\s*=\s*(.+)$/.exec(part);
      if (pair) names[pair[1]] = pair[2].trim();
    });
    function block(rows, at, where) {
      var said = 0;
      return rows.map(function (row) {
        var spoken = SPOKEN.exec(row.text), between = row.sign === "~" || !at;
        if (!spoken && !between) {
          problems.push(where + ": this line needs its speaker, as A(f): or B(m): \u201c" +
            row.text + "\u201d");
        }
        return {who: spoken ? names[spoken[1]] || spoken[1] : "", letter: spoken ? spoken[1] : "",
          between: between, text: spoken ? spoken[3] : row.text,
          key: spoken ? at + "." + (said += 1) : ""};
      });
    }
    function one(idea, key) { return (idea.values[key] || [""])[0]; }
    var before = block(found.before, 0, "");
    var ideas = found.ideas.map(function (idea, i) {
      var name = idea.label || "Idea " + (i + 1);
      if (!one(idea, "answer")) problems.push(name + ": it has no answer: line");
      return {at: i, label: name, gap: idea.rest || name, answer: one(idea, "answer"),
        also: C.parts(one(idea, "also")), trap: one(idea, "trap"), say: one(idea, "say"),
        vi: one(idea, "vi"), lines: block(idea.lines, i + 1, name)};
    });
    if (!ideas.length) problems.push("Ideas has no idea: each one opens with ## and its name");
    var leads = before;
    ideas.forEach(function (idea, i) {
      var last = idea.lines.length;
      while (i < ideas.length - 1 && last && idea.lines[last - 1].between) last -= 1;
      idea.heard = leads.concat(idea.lines.slice(0, last));
      leads = idea.lines.slice(last);
    });
    var narrator = (found.values.narrator || []).filter(Boolean);
    if (!narrator.length) narrator = [K.raw("context"), K.raw("task")].filter(Boolean);
    return {narrator: narrator, ideas: ideas, problems: problems};
  };
  /* The ideas a card asks, each heard from where the last one ended: what leads to an idea that
     is left out is heard with the next one, and what follows the last, with the last. */
  R.asked = function (ideas, wanted) {
    var out = [], left = [];
    ideas.forEach(function (idea) {
      var all = left.concat([idea.at]);
      if (wanted(idea)) {
        out.push(Object.assign({}, idea, {parts: all}));
        left = [];
      } else left = all;
    });
    if (out.length) out[out.length - 1].parts = out[out.length - 1].parts.concat(left);
    out.forEach(function (idea) {
      idea.heard = idea.parts.reduce(function (sum, at) { return sum.concat(ideas[at].heard); }, []);
    });
    return out;
  };

  /* The times of one recording: {"1.2": [start, end or null], "1s": [start, end]}. */
  R.cues = function (text) {
    var times = {};
    C.parts(text).forEach(function (part) {
      var cue = CUE.exec(part);
      if (cue) times[cue[1]] = [seconds(cue[2]), cue[3] ? seconds(cue[3]) : null];
    });
    return times;
  };
  function stretch(file, start, end, lines) {
    return {file: file, start: start, end: end, lines: lines || [],
      url: file + "#t=" + start + (end === null ? "" : "," + end)};
  }
  function told(text, n, all) {
    return {who: "Narrator", letter: "", text: text, key: "n" + (n + 1),
      narrator: all > 1 && n === all - 1 ? "task" : "scene"};
  }
  function spoken(line) { return line.key; }
  function voiced(line) { return line.key && !line.between; }
  function count(ideas, which) {
    return ideas.reduce(function (sum, idea) { return sum + idea.heard.filter(which).length; }, 0);
  }

  /* The sound of an audio field (role): {opening: [clip], parts: [[clip]] (one list per idea
     read), whole (its first line to its last is there), made ("clips" or "recording"), problem}.
     A clip is the player's, with lines: [{at (s, in its file), line}]. */
  R.sound = function (role, cues, read) {
    var clips = A.clips(role), times = R.cues(cues), ideas = read.ideas;
    var none = {opening: [], parts: [], whole: false, made: "", problem: ""};
    if (!clips.length || !ideas.length) return none;
    if (clips.length === 1 && Object.keys(times).length) return timed(clips[0].file, times, read);
    var said = count(ideas, voiced), all = count(ideas, spoken), n = read.narrator.length, at = 0;
    function each(which) {
      return ideas.map(function (idea) {
        return idea.heard.filter(which).map(function (line) {
          return Object.assign(clips[at++], {lines: [{at: 0, line: line}]});
        });
      });
    }
    if (clips.length === n + all) {
      var opening = clips.slice(0, n).map(function (clip, i) {
        return Object.assign(clip, {lines: [{at: 0, line: told(read.narrator[i], i, n)}]});
      });
      at = n;
      return {opening: opening, parts: each(spoken), whole: true, made: "clips", problem: ""};
    }
    if (clips.length === all) {
      return {opening: [], parts: each(spoken), whole: true, made: "clips", problem: ""};
    }
    if (clips.length === said) {
      return {opening: [], parts: each(voiced), whole: false, made: "clips", problem: ""};
    }
    if (clips.length === ideas.length) {
      return {opening: [], whole: false, made: "clips", problem: "",
        parts: clips.map(function (clip) { return [Object.assign(clip, {lines: []})]; })};
    }
    none.problem = "It holds " + clips.length + " clips for " + (n + all) + " lines: make it again";
    return none;
  };
  function timed(file, times, read) {
    var ideas = read.ideas;
    function starts(lines) {
      return lines.filter(function (line) { return times[line.key]; }).map(function (line) {
        return {at: times[line.key][0], line: line};
      });
    }
    var marks = ideas.map(function (idea) { return starts(idea.heard); });
    var parts = ideas.map(function (idea, i) {
      var own = times[i + 1], next = marks[i + 1], from = marks[i];
      if (!from.length) return own ? [stretch(file, own[0], own[1])] : [];
      return [stretch(file, from[0].at, next && next.length ? next[0].at :
        times[from[from.length - 1].line.key][1], from)];
    });
    var words = starts(read.narrator.map(function (text, i) {
      return told(text, i, read.narrator.length);
    }));
    var opens = words.length && marks[0] && marks[0].length;
    return {opening: opens ? [stretch(file, words[0].at, marks[0][0].at, words)] : [],
      parts: parts, made: "recording", whole: marks.every(function (m) { return m.length; }),
      problem: parts.some(function (p) { return !p.length; }) ? "Cues does not time every idea" : ""};
  }
  /* The say sentences of ideas: {task: clip or null, clips: [clip], problem}: stretches of the
     recording where Cues times them all, else Echo audio's clips. */
  R.sentences = function (role, cues, ideas) {
    var file = A.clips(role), times = R.cues(cues);
    var cut = ideas.map(function (idea) { return times[idea.at + 1 + "s"]; });
    var clips = A.clips("echo"), more = clips.length - ideas.length, task = more === 1 ? clips[0] : null;
    if (file.length === 1 && cut.every(Boolean)) {
      if (clips.length === 1) task = clips[0];
      return {task: task, problem: "", clips: cut.map(function (time) {
        return stretch(file[0].file, time[0], time[1]);
      })};
    }
    if (!clips.length || more === 0 || more === 1) {
      return {task: task, clips: clips.slice(task ? 1 : 0), problem: ""};
    }
    return {task: null, clips: [], problem: "It holds " + clips.length + " clips for " +
      ideas.length + " sentences: make it again"};
  };
  /* What a clip says of the situation, without the task it may go on to; null when it says none. */
  R.situation = function (clip) {
    var task = clip.lines.filter(function (mark) { return mark.line.narrator === "task"; })[0];
    if (!task) return clip;
    if (task === clip.lines[0]) return null;
    return stretch(clip.file, clip.start, task.at, clip.lines.filter(function (mark) { return mark !== task; }));
  };
  /* Stretches of one recording that follow each other, as one: heard with no gap. The narrator's
     stays apart, to be skipped. */
  R.joined = function (items) {
    return items.reduce(function (out, item) {
      var last = out[out.length - 1], a = last && last.clip, b = item.clip;
      if (a && a.end !== null && a.end === b.start && a.file === b.file && last.intro === item.intro) {
        out[out.length - 1] = Object.assign({}, last,
          {clip: stretch(a.file, a.start, b.end, a.lines.concat(b.lines))});
      } else out.push(item);
      return out;
    }, []);
  };
  /* Which of Audio, Audio 2 and Audio 3 this showing plays: Audio the first three times, then
     each in turn. */
  R.slot = function () {
    var facts = window.omniaCard, reps = facts && facts.reps || 0;
    return reps < 3 ? 0 : reps % 3;
  };
  return R;
})();
/* lesson-recording:end */
</script>
<script>
/* lesson-listening:begin */
/* A listening lesson drawn as Fill in or Dictation, and played as the test plays it: the narrator
   says who is speaking and what to do, a short silence, then the conversation from its first line
   to its last, an idea at a time, each from where the last one ended. Written in
   docs/samples/shared/lesson/listening.js: edit it there. It uses the kit (IELTSKit), the player
   (IELTSAudio), LessonCard, LessonPlaylist, LessonSound and LessonRecording (which says what the
   fields hold), which come before it.
   The narrator belongs to the first idea and is heard once a showing: the title, the situation
   and the task light up as they are read, and the play control or Enter skips to the
   conversation. Dictation plays an idea's part of the conversation, then its sentence once more;
   the play control repeats that sentence alone. */
window.ListeningLesson = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, S = window.LessonSound;
  var P = window.LessonPlaylist, R = window.LessonRecording, L = {};

  L.read = function () { return R.read(); };
  function setting(cfg, name, fallback) { return typeof cfg[name] === "number" ? cfg[name] : fallback; }

  /* o: exercise ("fill" or "dictation"), and the card's settings, cfg. */
  L.start = function (o) {
    var root = document.getElementById("lc"), cfg = o.cfg, dictation = o.exercise === "dictation";
    if (!root || !K || !A || !C || !P || !S || !R) return null;
    var read = R.read(), problems = read.problems;
    var ideas = R.asked(read.ideas, function (idea) { return !dictation || idea.say; });
    if (dictation && read.ideas.length && !ideas.length) {
      problems.push("No idea has a say: line, the sentence to write");
    }
    var sound = audio(), lesson = null;
    var parts = ideas.map(function (idea) {
      return idea.parts.reduce(function (all, at) { return all.concat(sound.parts[at] || []); }, []);
    });
    var sounds = parts.some(function (part) { return part.length; }) || sound.says.length > 0;

    /* This showing's audio: the first field, from its slot on, that can be played. */
    function audio() {
      var slot = R.slot(), first = null, says = null;
      for (var n = 0; n < 3; n++) {
        var at = (slot + n) % 3, role = ["a1", "a2", "a3"][at], cues = K.raw(["cues", "cues2", "cues3"][at]);
        var found = R.sound(role, cues, read);
        if (dictation) {
          says = R.sentences(role, cues, ideas);
          /* Echo audio speaks in the voices of Audio. */
          if (at && !(found.made === "recording" && says.clips[0] && says.clips[0].start !== null)) continue;
        }
        if (found.parts.length) return with_(found, says);
        first = first || found.problem && found;
      }
      says = dictation ? R.sentences("a1", K.raw("cues"), ideas) : null;
      return with_(first && !(says && says.clips.length) ? first : {opening: [], parts: [], problem: ""}, says);
    }
    function with_(found, says) {
      found.says = says ? says.clips : [];
      found.task = says && says.task;
      found.problem = found.problem || says && says.problem || "";
      return found;
    }
    if (sound.problem) problems.push("Audio: " + sound.problem);
    else if (ideas.length && !sounds) problems.push("No audio yet: make it with Smart Notes.");
    problems.forEach(function (text) {
      C.el(root.querySelector(".lc-problems"), "p", "", text);
    });
    A.aiVoice(document.getElementById("ie-ai"), [].concat.apply(sound.opening.concat(sound.says), parts));
    if (!ideas.length) return null;

    /* --- what is played, in order: [{clip, idea, intro}] ------------------------------------- */
    var scene = S.scene(K.raw("tags"), [K.raw("context"), K.raw("speakers"), K.raw("task")].join(" "),
      K.raw("part"));
    var far = ((ideas[0].heard.filter(function (line) { return line.key; })[0]) || {}).letter;
    var opening = opens(), written = {};
    function item(clip, idea, intro) { return {clip: clip, idea: idea, intro: !!intro}; }
    function say(clip, who, narrator) {
      return Object.assign({}, clip, {lines: [{at: 0, line: {who: who, narrator: narrator || ""}}]});
    }
    /* The narrator, the silence after them, and a phone's ring. Dictation has a task of its own. */
    function opens() {
      var words = sound.opening.slice(), pause = setting(cfg, "NARRATOR_PAUSE_SECONDS", 2.5);
      if (dictation) {
        words = words.map(R.situation).filter(Boolean);
        if (sound.task) words.push(say(sound.task, "Narrator", "task"));
      }
      if (!words.length) return [];
      var out = words.map(function (clip) { return item(clip, 0, true); });
      if (sound.made === "recording" && !dictation) return out;   /* it holds its own silence */
      out.push(item(say(S.silence(pause), "The recording starts now"), 0, true));
      if (sound.whole && scene.kind === "phone" && scene.rings) {
        out.push(item(say(S.ring(K.raw("accent")), "Phone"), 0));
      }
      return out;
    }
    if (sound.made === "clips") {
      S.dress([].concat.apply([], parts).map(function (clip) {
        var line = clip.lines[0];
        return {clip: clip, how: line ? S.of(scene, line.line.letter, far) : ""};
      }));
    }
    /* how: "" as the idea is reached, "again" replayed, "on" from there to the last line, "all"
       the whole recording. */
    function list(i, how) {
      var on = how === "on" || how === "all";
      var out = how === "all" || !i && !tape.told() ? opening.slice() : [];
      for (var j = i; j < (on ? ideas.length : i + 1); j++) {
        var only = dictation && how === "again" && written[j];
        if (!only) out = out.concat(parts[j].map(function (clip) { return item(clip, j); }));
        if (!on && sound.says[j]) {
          if (!only && parts[j].length) out.push(item(say(S.silence(1), "Now write this sentence"), j));
          out.push(Object.assign(item(say(sound.says[j], "The sentence to write"), j), {says: true}));
        }
      }
      return on ? R.joined(out) : out;
    }

    var rows = [], filled = {}, saying = null;
    var tape = P.of({
      root: root, lesson: function () { return lesson; },
      /* On the back the learner looks for a line again: the narrator is in the whole recording only. */
      told: !opening.length || !!document.getElementById("lc-back"),
      started: function (one) {
        saying = null;
        if (one.says) written[one.idea] = true;
      },
      said: function (one, line, how) {
        light(one.intro && line ? line.narrator : "");
        if (line && line !== saying) follows(line, how === "on" || how === "all");
      },
      stopped: function () {
        light("");
        rows.forEach(function (row) { row.node.classList.remove("lc-saying"); });
      }
    });
    function light(what) {
      ["scene", "task"].forEach(function (one) { root.classList.toggle("lc-told-" + one, what === one); });
    }
    /* The line being said, marked in the whole conversation; all: it plays on through the ideas. */
    function follows(line, all) {
      saying = line;
      if (all && line.key) {
        ideas.forEach(function (idea, i) {
          if (idea.heard.indexOf(line) < 0) return;
          lesson.reached(i);
          if (filled[i]) filled[i]();
        });
      }
      rows.forEach(function (row) {
        var on = row.line === line;
        row.node.classList.toggle("lc-saying", on);
        if (on && all && row.node.scrollIntoView) row.node.scrollIntoView({block: "nearest"});
      });
    }
    var player = sounds ? tape.player(list) : null;

    /* --- the lines, with what is not answered yet hidden ------------------------------------- */
    /* The words that answer the ideas still open. */
    function open() {
      return dictation ? [] : [].concat.apply([], ideas.map(function (idea, i) {
        return lesson.done(i) ? [] : forms(idea);
      }));
    }
    function forms(idea) { return [idea.answer].concat(idea.also); }
    /* Whether a line gives idea away: it says its answer, or the sentence to write. */
    function tells(idea, text) {
      if (dictation) {
        var a = C.fold(C.plain(text), true), b = C.fold(idea.say, true);
        return a.indexOf(b) >= 0 || b.indexOf(a) >= 0;
      }
      return C.pieces(text, forms(idea)).some(function (p) { return p.key; });
    }
    /* One line in parent, its row returned; hide: all of it blurred. Its [[ ]] are the answer of
       the idea it is written under, which it may lead on from: marked once that is answered. */
    function draw(parent, line, hide) {
      var row = C.el(parent, "p", "lc-spoken" + (line.between ? " lc-between" : ""));
      if (line.who) C.el(row, "b", "", line.who + " ");
      if (hide) C.blur(row, line.text);
      else if (dictation) C.words(row, [{text: C.plain(line.text)}], true);
      else {
        var under = ideas[parseInt(line.key, 10) - 1], seen = under && lesson.done(under.at);
        C.pieces(line.text, seen ? forms(under) : open()).forEach(function (p) {
          if (p.key) C.words(row, [p], seen);
          else C.words(row, C.pieces(p.text, open()), false);
        });
      }
      return row;
    }
    /* What is heard for idea i, what is not answered yet hidden: [{line, node}]. */
    function lines(parent, i) {
      var idea = ideas[i], done = lesson.done(i);
      var known = idea.heard.some(function (l) { return !l.between && tells(idea, l.text); });
      return idea.heard.map(function (line) {
        var hide = !done && (tells(idea, line.text) || !known && !line.between);
        return {line: line, node: draw(parent, line, hide)};
      });
    }
    function peek(box, i) {
      if (!lesson.heard(i)) {
        C.el(box, "p", "", "Listen once first.");
        return;
      }
      lines(box, i);
      if (lesson.done(i) && ideas[i].vi) translated(box, ideas[i].vi);
    }
    function translated(box, text) { C.el(box, "p", "lc-vi", text).setAttribute("lang", "vi"); }
    /* What was written, its words found in key green and the others red. */
    function compared(parent, m, key) {
      C.compare(key, m ? m.text : "").words.forEach(function (w) {
        C.el(parent, "span", w.got ? "lc-got" : "lc-lost", w.text);
        if (!/-$/.test(w.text)) parent.appendChild(document.createTextNode(" "));
      });
    }
    /* The whole conversation: it plays from the start, or from the part that is pressed. */
    function whole(box) {
      rows = [];
      filled = {};
      if (player) lesson.playRow(box);
      ideas.forEach(function (idea, i) {
        var row = C.button(box, "lc-part", "", function () { if (player) lesson.play(i); });
        var m = lesson.mark(i);
        C.el(row, "small", m ? (m.right ? "lc-ok" : "lc-no") : "",
          (m ? (m.right ? "\u2713 " : "\u2717 ") : "") + (dictation ? "Sentence " + (i + 1) : idea.label));
        var side = C.el(row, "span");
        function fill() {
          C.clear(side);
          delete filled[i];
          rows = rows.concat(lines(side, i));
          if (m && !m.right) {
            C.el(side, "p", "lc-yours", m.text ?
              (m.said ? "You said " : "You wrote ") + m.text : "No answer.");
          }
        }
        if (lesson.heard(i)) fill();
        else {
          C.el(side, "p", "lc-spoken lc-between", "Listen once first.");
          filled[i] = fill;
        }
      });
    }

    /* --- the two sides of the stage ----------------------------------------------------------- */
    /* A line of the sheet, its gap given to draw(parent). */
    function gapped(parent, text, gap) {
      var cut = /_{2,}/.exec(text);
      var before = cut ? text.slice(0, cut.index) : text + " ";
      parent.appendChild(document.createTextNode(before));
      gap(parent);
      if (cut) parent.appendChild(document.createTextNode(text.slice(cut.index + cut[0].length)));
    }
    function sheet(parent) {
      var list = C.el(parent, "ul", "lc-sheet");
      ideas.forEach(function (idea, i) {
        var row = C.el(list, "li", i === lesson.index() ? "lc-now" : ""), m = lesson.mark(i);
        var named = idea.gap.indexOf(idea.label + ":") === 0;
        if (named) C.el(row, "span", "lc-name", idea.label);
        gapped(C.el(row, "span"), named ? idea.gap.slice(idea.label.length + 1).trim() : idea.gap,
          function (at) {
            var done = lesson.done(i);
            C.el(at, "span", "lc-gap" + (m ? (m.right ? " lc-ok" : " lc-no") : ""),
              done ? idea.answer + (m ? (m.right ? " \u2713" : " \u2717") : "") : "\u00a0");
          });
      });
    }
    function sentences(parent) {
      var list = C.el(parent, "div", "lc-sentences");
      ideas.forEach(function (idea, i) {
        var row = C.button(list, "lc-sentence" + (i === lesson.index() ? " lc-now" : ""), "",
          function () { lesson.open(i); });
        C.el(row, "b", "", String(i + 1));
        var side = C.el(row, "span");
        if (lesson.done(i)) {
          compared(side, lesson.mark(i), idea.say);
          if (idea.vi) lesson.hint(row, function (box) { translated(box, idea.vi); });
        } else {
          side.className = "lc-dots";
          side.textContent = C.clean(idea.say).split(" ")
            .map(function () { return "\u2022\u2022\u2022"; }).join(" ");
          row.setAttribute("aria-label", "Sentence " + (i + 1) + ", not written yet");
        }
      });
    }
    function stage(box) {
      var i = lesson.index(), idea = ideas[i], done = lesson.done(i), m = lesson.mark(i);
      var left = C.el(box, "div", "lc-left-side"), side = C.el(box, "div", "lc-right-side");
      if (dictation) sentences(left);
      else sheet(left);
      if (done && dictation) {
        var c = C.compare(idea.say, m ? m.text : "");
        lesson.verdict(side, i, c.got + " of " + c.of + " words");
      } else if (done) lesson.verdict(side, i, idea.answer);
      else if (dictation) C.el(side, "p", "lc-question", "Write sentence " + (i + 1));
      else {
        gapped(C.el(side, "p", "lc-question"), idea.gap, function (at) {
          C.el(at, "em", "", "?");
        });
      }
      if (player) lesson.playRow(side);
      if (!done) {
        lesson.box(side, dictation ? "Write the sentence" : "Type your answer", dictation);
        return;
      }
      if (!dictation && idea.trap) C.el(side, "p", "lc-why", idea.trap);
      lesson.next(side);
    }

    lesson = C.start({
      root: root, id: K.key() + ":" + o.exercise, look: cfg.LOOK,
      /* The narrator says what there is to read. */
      readSeconds: opening.length ? 0 : cfg.READ_SECONDS,
      questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: ideas.map(function (idea, i) {
        return dictation ?
          {label: String(i + 1), answer: idea.say, loose: true} :
          {label: idea.label, answer: idea.answer, accepts: idea.also,
            context: idea.gap};
      }),
      tabs: dictation ? "" : "Full conversation", unit: dictation ? "sentence" : "",
      judge: dictation ? function (idea, text) {
        var c = C.compare(idea.answer, text);
        return c.got >= c.of * cfg.RIGHT_SHARE;
      } : null,
      draw: {
        stage: function (box, now) { lesson = now; stage(box); },
        whole: function (box, now) { lesson = now; whole(box); },
        peek: peek
      },
      player: player
    });
    A.replayWith(lesson.replay);
    return lesson;
  };
  return L;
})();
/* lesson-listening:end */
</script>
<script>
/* Fill in: each idea's part of the conversation plays, then its gap is typed or said. */
if (window.ListeningLesson) window.ListeningLesson.start({exercise: "fill", cfg: CFG});
</script>
{{/Ideas}}
```

```html back
<div id="lc-back" hidden></div>
{{FrontSide}}
```

### Dictation

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    LOOK: "dark",               // "auto": light when Anki is light
    NARRATOR_PAUSE_SECONDS: 2.5, // the silence between the narrator and the conversation
    READ_SECONDS: 3,            // with no narrator: time to read before the first audio
    RIGHT_SHARE: 0.9,           // a sentence is right from this share of its words
    AUTO_QUESTION_SECONDS: 30,  // Auto without Omnia: the answer shows after this long,
    AUTO_ANSWER_SECONDS: 8,     // and the next part comes this long after it
    AV_LEAD_IN_MS: 300,         // the short silence that wakes Bluetooth headphones
    AV_IDLE_MS: 5000,           // after this much quiet, that silence plays before the next clip
    AV_REPLAY_GAP_MS: 300       // two replays closer together than this play once
  };
  /* ===== end of settings ===== */
</script>
{{#Ideas}}
<div class="lc lc-listening" id="lc" lang="en" data-omnia-walk="dictation" data-topic="{{Topic}}">
  <header class="lc-hero">
    <div class="lc-scene"></div>
    <div class="lc-title"><span class="lc-kind" id="lc-kind">Listening{{#Part}} Part {{Part}}{{/Part}}: Dictation</span><h1>{{Title}}</h1><p class="lc-situation">{{Context}}</p><p class="lc-task" id="lc-task">Listen to the recording. After each part you will hear one sentence again. Write it down, word for word.</p></div>
  </header>
  <div class="lc-problems"></div>
  <details class="lc-foot"><summary>About this lesson</summary><p>{{ID}}{{#Source}} · Source: {{Source}}{{/Source}}{{^Verified}} · Not checked yet{{/Verified}}<span class="ie-hide" id="ie-ai"> · AI voices</span><span class="ie-hide" id="ie-band"></span></p></details>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-part">{{Part}}</div><div id="ie-d-context">{{Context}}</div><div id="ie-d-task">{{Task}}</div><div id="ie-d-accent">{{Accent}}</div><div id="ie-d-ideas">{{Ideas}}</div><div id="ie-d-speakers">{{Speakers}}</div><div id="ie-d-cues">{{Cues}}</div><div id="ie-d-cues2">{{Cues 2}}</div><div id="ie-d-cues3">{{Cues 3}}</div></div>
<audio id="dynPlayer" preload="auto"></audio>
<div id="avAud" hidden><span data-aud="a1">{{Audio}}</span><span data-aud="a2">{{Audio 2}}</span><span data-aud="a3">{{Audio 3}}</span><span data-aud="echo">{{Echo audio}}</span></div>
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
</script>
<script>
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
</script>
<script>
/* lesson-sound:begin */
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
/* lesson-sound:end */
</script>
<script>
/* lesson-recording:begin */
/* A listening lesson's recording, first word to last: what the Ideas field says is heard, and the
   sound of it in an audio field. Written in docs/samples/shared/lesson/recording.js: edit it
   there. It uses the kit (IELTSKit), the player (IELTSAudio), LessonCard and LessonSound. Ideas:
     narrator: You will hear a woman phoning a sports centre.    above the first idea, read out
     narrator: Complete the form. Write one word for each answer.    before it; the last line is
                                        the task. With none, the Context and the Task are read.
     ~ B(m): Bankside Sports Centre, hello.     a linking line: heard, never asked about
     ## Day | Day: ___ morning          the tab and the line of the sheet
     answer: Saturday                   also: other forms the test accepts, split by ||
     B(m): I was hoping for Friday.     a voiced line: the speaker's letter and sex
     A(f): There's space on [[Saturday]].     [[ ]]: the words that say the answer
     ~ B(m): Saturday it is, then.      it leads into the next idea and is heard with it; after
                                        the last idea, the lines that close the conversation
     trap: ...   say: the sentence Dictation asks (an idea without one is left out there)   vi: ...
   The Speakers field names the letters: A = Staff || B = Visitor.
   Audio, Audio 2 and Audio 3 each hold one of:
     one clip per line, the narrator's first, then every line in order;
     one recording whose Cues (Cues 2, Cues 3) say when each line starts: n1@0 and n2@00:05 for the
       narrator, 0.1@00:12.4 for the first line above the first idea, 1.2@00:21 for the second
       line of idea 1 (an end may follow: 1.2@00:21-00:25), 1s@00:15-00:17.2 for its say sentence;
     what older notes hold: one clip per line but for the narrator and the ~ lines, one per idea,
       or a recording whose Cues time only the ideas, 1@00:12.4-00:21.
   Echo audio holds Dictation's own task read out (or not), then one clip per say sentence; the
   task alone where Cues times the sentences. */
window.LessonRecording = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, R = {};
  var KEYS = ["narrator", "answer", "also", "wrong", "trap", "say", "vi"];
  var SPOKEN = /^([A-Z])\(([fm])\):\s*(.+)$/;
  var CUE = /^(n?\d+(?:\.\d+)?s?)\s*@\s*([\d:.]+)(?:\s*-\s*([\d:.]+))?$/;

  function field(name) { return document.getElementById("ie-d-" + name); }
  function seconds(stamp) {
    return stamp.split(":").reduce(function (sum, part) { return sum * 60 + parseFloat(part); }, 0);
  }
  /* {narrator: [text], ideas, problems}: every line is {who, letter, text, between, key}, key its
     name in Cues; an idea's heard lines are its own and those that lead into it. */
  R.read = function () {
    var found = C.parse(field("ideas"), KEYS), names = {}, problems = [];
    C.parts(K.raw("speakers")).forEach(function (part) {
      var pair = /^([A-Z])\s*=\s*(.+)$/.exec(part);
      if (pair) names[pair[1]] = pair[2].trim();
    });
    function block(rows, at, where) {
      var said = 0;
      return rows.map(function (row) {
        var spoken = SPOKEN.exec(row.text), between = row.sign === "~" || !at;
        if (!spoken && !between) {
          problems.push(where + ": this line needs its speaker, as A(f): or B(m): \u201c" +
            row.text + "\u201d");
        }
        return {who: spoken ? names[spoken[1]] || spoken[1] : "", letter: spoken ? spoken[1] : "",
          between: between, text: spoken ? spoken[3] : row.text,
          key: spoken ? at + "." + (said += 1) : ""};
      });
    }
    function one(idea, key) { return (idea.values[key] || [""])[0]; }
    var before = block(found.before, 0, "");
    var ideas = found.ideas.map(function (idea, i) {
      var name = idea.label || "Idea " + (i + 1);
      if (!one(idea, "answer")) problems.push(name + ": it has no answer: line");
      return {at: i, label: name, gap: idea.rest || name, answer: one(idea, "answer"),
        also: C.parts(one(idea, "also")), trap: one(idea, "trap"), say: one(idea, "say"),
        vi: one(idea, "vi"), lines: block(idea.lines, i + 1, name)};
    });
    if (!ideas.length) problems.push("Ideas has no idea: each one opens with ## and its name");
    var leads = before;
    ideas.forEach(function (idea, i) {
      var last = idea.lines.length;
      while (i < ideas.length - 1 && last && idea.lines[last - 1].between) last -= 1;
      idea.heard = leads.concat(idea.lines.slice(0, last));
      leads = idea.lines.slice(last);
    });
    var narrator = (found.values.narrator || []).filter(Boolean);
    if (!narrator.length) narrator = [K.raw("context"), K.raw("task")].filter(Boolean);
    return {narrator: narrator, ideas: ideas, problems: problems};
  };
  /* The ideas a card asks, each heard from where the last one ended: what leads to an idea that
     is left out is heard with the next one, and what follows the last, with the last. */
  R.asked = function (ideas, wanted) {
    var out = [], left = [];
    ideas.forEach(function (idea) {
      var all = left.concat([idea.at]);
      if (wanted(idea)) {
        out.push(Object.assign({}, idea, {parts: all}));
        left = [];
      } else left = all;
    });
    if (out.length) out[out.length - 1].parts = out[out.length - 1].parts.concat(left);
    out.forEach(function (idea) {
      idea.heard = idea.parts.reduce(function (sum, at) { return sum.concat(ideas[at].heard); }, []);
    });
    return out;
  };

  /* The times of one recording: {"1.2": [start, end or null], "1s": [start, end]}. */
  R.cues = function (text) {
    var times = {};
    C.parts(text).forEach(function (part) {
      var cue = CUE.exec(part);
      if (cue) times[cue[1]] = [seconds(cue[2]), cue[3] ? seconds(cue[3]) : null];
    });
    return times;
  };
  function stretch(file, start, end, lines) {
    return {file: file, start: start, end: end, lines: lines || [],
      url: file + "#t=" + start + (end === null ? "" : "," + end)};
  }
  function told(text, n, all) {
    return {who: "Narrator", letter: "", text: text, key: "n" + (n + 1),
      narrator: all > 1 && n === all - 1 ? "task" : "scene"};
  }
  function spoken(line) { return line.key; }
  function voiced(line) { return line.key && !line.between; }
  function count(ideas, which) {
    return ideas.reduce(function (sum, idea) { return sum + idea.heard.filter(which).length; }, 0);
  }

  /* The sound of an audio field (role): {opening: [clip], parts: [[clip]] (one list per idea
     read), whole (its first line to its last is there), made ("clips" or "recording"), problem}.
     A clip is the player's, with lines: [{at (s, in its file), line}]. */
  R.sound = function (role, cues, read) {
    var clips = A.clips(role), times = R.cues(cues), ideas = read.ideas;
    var none = {opening: [], parts: [], whole: false, made: "", problem: ""};
    if (!clips.length || !ideas.length) return none;
    if (clips.length === 1 && Object.keys(times).length) return timed(clips[0].file, times, read);
    var said = count(ideas, voiced), all = count(ideas, spoken), n = read.narrator.length, at = 0;
    function each(which) {
      return ideas.map(function (idea) {
        return idea.heard.filter(which).map(function (line) {
          return Object.assign(clips[at++], {lines: [{at: 0, line: line}]});
        });
      });
    }
    if (clips.length === n + all) {
      var opening = clips.slice(0, n).map(function (clip, i) {
        return Object.assign(clip, {lines: [{at: 0, line: told(read.narrator[i], i, n)}]});
      });
      at = n;
      return {opening: opening, parts: each(spoken), whole: true, made: "clips", problem: ""};
    }
    if (clips.length === all) {
      return {opening: [], parts: each(spoken), whole: true, made: "clips", problem: ""};
    }
    if (clips.length === said) {
      return {opening: [], parts: each(voiced), whole: false, made: "clips", problem: ""};
    }
    if (clips.length === ideas.length) {
      return {opening: [], whole: false, made: "clips", problem: "",
        parts: clips.map(function (clip) { return [Object.assign(clip, {lines: []})]; })};
    }
    none.problem = "It holds " + clips.length + " clips for " + (n + all) + " lines: make it again";
    return none;
  };
  function timed(file, times, read) {
    var ideas = read.ideas;
    function starts(lines) {
      return lines.filter(function (line) { return times[line.key]; }).map(function (line) {
        return {at: times[line.key][0], line: line};
      });
    }
    var marks = ideas.map(function (idea) { return starts(idea.heard); });
    var parts = ideas.map(function (idea, i) {
      var own = times[i + 1], next = marks[i + 1], from = marks[i];
      if (!from.length) return own ? [stretch(file, own[0], own[1])] : [];
      return [stretch(file, from[0].at, next && next.length ? next[0].at :
        times[from[from.length - 1].line.key][1], from)];
    });
    var words = starts(read.narrator.map(function (text, i) {
      return told(text, i, read.narrator.length);
    }));
    var opens = words.length && marks[0] && marks[0].length;
    return {opening: opens ? [stretch(file, words[0].at, marks[0][0].at, words)] : [],
      parts: parts, made: "recording", whole: marks.every(function (m) { return m.length; }),
      problem: parts.some(function (p) { return !p.length; }) ? "Cues does not time every idea" : ""};
  }
  /* The say sentences of ideas: {task: clip or null, clips: [clip], problem}: stretches of the
     recording where Cues times them all, else Echo audio's clips. */
  R.sentences = function (role, cues, ideas) {
    var file = A.clips(role), times = R.cues(cues);
    var cut = ideas.map(function (idea) { return times[idea.at + 1 + "s"]; });
    var clips = A.clips("echo"), more = clips.length - ideas.length, task = more === 1 ? clips[0] : null;
    if (file.length === 1 && cut.every(Boolean)) {
      if (clips.length === 1) task = clips[0];
      return {task: task, problem: "", clips: cut.map(function (time) {
        return stretch(file[0].file, time[0], time[1]);
      })};
    }
    if (!clips.length || more === 0 || more === 1) {
      return {task: task, clips: clips.slice(task ? 1 : 0), problem: ""};
    }
    return {task: null, clips: [], problem: "It holds " + clips.length + " clips for " +
      ideas.length + " sentences: make it again"};
  };
  /* What a clip says of the situation, without the task it may go on to; null when it says none. */
  R.situation = function (clip) {
    var task = clip.lines.filter(function (mark) { return mark.line.narrator === "task"; })[0];
    if (!task) return clip;
    if (task === clip.lines[0]) return null;
    return stretch(clip.file, clip.start, task.at, clip.lines.filter(function (mark) { return mark !== task; }));
  };
  /* Stretches of one recording that follow each other, as one: heard with no gap. The narrator's
     stays apart, to be skipped. */
  R.joined = function (items) {
    return items.reduce(function (out, item) {
      var last = out[out.length - 1], a = last && last.clip, b = item.clip;
      if (a && a.end !== null && a.end === b.start && a.file === b.file && last.intro === item.intro) {
        out[out.length - 1] = Object.assign({}, last,
          {clip: stretch(a.file, a.start, b.end, a.lines.concat(b.lines))});
      } else out.push(item);
      return out;
    }, []);
  };
  /* Which of Audio, Audio 2 and Audio 3 this showing plays: Audio the first three times, then
     each in turn. */
  R.slot = function () {
    var facts = window.omniaCard, reps = facts && facts.reps || 0;
    return reps < 3 ? 0 : reps % 3;
  };
  return R;
})();
/* lesson-recording:end */
</script>
<script>
/* lesson-listening:begin */
/* A listening lesson drawn as Fill in or Dictation, and played as the test plays it: the narrator
   says who is speaking and what to do, a short silence, then the conversation from its first line
   to its last, an idea at a time, each from where the last one ended. Written in
   docs/samples/shared/lesson/listening.js: edit it there. It uses the kit (IELTSKit), the player
   (IELTSAudio), LessonCard, LessonPlaylist, LessonSound and LessonRecording (which says what the
   fields hold), which come before it.
   The narrator belongs to the first idea and is heard once a showing: the title, the situation
   and the task light up as they are read, and the play control or Enter skips to the
   conversation. Dictation plays an idea's part of the conversation, then its sentence once more;
   the play control repeats that sentence alone. */
window.ListeningLesson = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, S = window.LessonSound;
  var P = window.LessonPlaylist, R = window.LessonRecording, L = {};

  L.read = function () { return R.read(); };
  function setting(cfg, name, fallback) { return typeof cfg[name] === "number" ? cfg[name] : fallback; }

  /* o: exercise ("fill" or "dictation"), and the card's settings, cfg. */
  L.start = function (o) {
    var root = document.getElementById("lc"), cfg = o.cfg, dictation = o.exercise === "dictation";
    if (!root || !K || !A || !C || !P || !S || !R) return null;
    var read = R.read(), problems = read.problems;
    var ideas = R.asked(read.ideas, function (idea) { return !dictation || idea.say; });
    if (dictation && read.ideas.length && !ideas.length) {
      problems.push("No idea has a say: line, the sentence to write");
    }
    var sound = audio(), lesson = null;
    var parts = ideas.map(function (idea) {
      return idea.parts.reduce(function (all, at) { return all.concat(sound.parts[at] || []); }, []);
    });
    var sounds = parts.some(function (part) { return part.length; }) || sound.says.length > 0;

    /* This showing's audio: the first field, from its slot on, that can be played. */
    function audio() {
      var slot = R.slot(), first = null, says = null;
      for (var n = 0; n < 3; n++) {
        var at = (slot + n) % 3, role = ["a1", "a2", "a3"][at], cues = K.raw(["cues", "cues2", "cues3"][at]);
        var found = R.sound(role, cues, read);
        if (dictation) {
          says = R.sentences(role, cues, ideas);
          /* Echo audio speaks in the voices of Audio. */
          if (at && !(found.made === "recording" && says.clips[0] && says.clips[0].start !== null)) continue;
        }
        if (found.parts.length) return with_(found, says);
        first = first || found.problem && found;
      }
      says = dictation ? R.sentences("a1", K.raw("cues"), ideas) : null;
      return with_(first && !(says && says.clips.length) ? first : {opening: [], parts: [], problem: ""}, says);
    }
    function with_(found, says) {
      found.says = says ? says.clips : [];
      found.task = says && says.task;
      found.problem = found.problem || says && says.problem || "";
      return found;
    }
    if (sound.problem) problems.push("Audio: " + sound.problem);
    else if (ideas.length && !sounds) problems.push("No audio yet: make it with Smart Notes.");
    problems.forEach(function (text) {
      C.el(root.querySelector(".lc-problems"), "p", "", text);
    });
    A.aiVoice(document.getElementById("ie-ai"), [].concat.apply(sound.opening.concat(sound.says), parts));
    if (!ideas.length) return null;

    /* --- what is played, in order: [{clip, idea, intro}] ------------------------------------- */
    var scene = S.scene(K.raw("tags"), [K.raw("context"), K.raw("speakers"), K.raw("task")].join(" "),
      K.raw("part"));
    var far = ((ideas[0].heard.filter(function (line) { return line.key; })[0]) || {}).letter;
    var opening = opens(), written = {};
    function item(clip, idea, intro) { return {clip: clip, idea: idea, intro: !!intro}; }
    function say(clip, who, narrator) {
      return Object.assign({}, clip, {lines: [{at: 0, line: {who: who, narrator: narrator || ""}}]});
    }
    /* The narrator, the silence after them, and a phone's ring. Dictation has a task of its own. */
    function opens() {
      var words = sound.opening.slice(), pause = setting(cfg, "NARRATOR_PAUSE_SECONDS", 2.5);
      if (dictation) {
        words = words.map(R.situation).filter(Boolean);
        if (sound.task) words.push(say(sound.task, "Narrator", "task"));
      }
      if (!words.length) return [];
      var out = words.map(function (clip) { return item(clip, 0, true); });
      if (sound.made === "recording" && !dictation) return out;   /* it holds its own silence */
      out.push(item(say(S.silence(pause), "The recording starts now"), 0, true));
      if (sound.whole && scene.kind === "phone" && scene.rings) {
        out.push(item(say(S.ring(K.raw("accent")), "Phone"), 0));
      }
      return out;
    }
    if (sound.made === "clips") {
      S.dress([].concat.apply([], parts).map(function (clip) {
        var line = clip.lines[0];
        return {clip: clip, how: line ? S.of(scene, line.line.letter, far) : ""};
      }));
    }
    /* how: "" as the idea is reached, "again" replayed, "on" from there to the last line, "all"
       the whole recording. */
    function list(i, how) {
      var on = how === "on" || how === "all";
      var out = how === "all" || !i && !tape.told() ? opening.slice() : [];
      for (var j = i; j < (on ? ideas.length : i + 1); j++) {
        var only = dictation && how === "again" && written[j];
        if (!only) out = out.concat(parts[j].map(function (clip) { return item(clip, j); }));
        if (!on && sound.says[j]) {
          if (!only && parts[j].length) out.push(item(say(S.silence(1), "Now write this sentence"), j));
          out.push(Object.assign(item(say(sound.says[j], "The sentence to write"), j), {says: true}));
        }
      }
      return on ? R.joined(out) : out;
    }

    var rows = [], filled = {}, saying = null;
    var tape = P.of({
      root: root, lesson: function () { return lesson; },
      /* On the back the learner looks for a line again: the narrator is in the whole recording only. */
      told: !opening.length || !!document.getElementById("lc-back"),
      started: function (one) {
        saying = null;
        if (one.says) written[one.idea] = true;
      },
      said: function (one, line, how) {
        light(one.intro && line ? line.narrator : "");
        if (line && line !== saying) follows(line, how === "on" || how === "all");
      },
      stopped: function () {
        light("");
        rows.forEach(function (row) { row.node.classList.remove("lc-saying"); });
      }
    });
    function light(what) {
      ["scene", "task"].forEach(function (one) { root.classList.toggle("lc-told-" + one, what === one); });
    }
    /* The line being said, marked in the whole conversation; all: it plays on through the ideas. */
    function follows(line, all) {
      saying = line;
      if (all && line.key) {
        ideas.forEach(function (idea, i) {
          if (idea.heard.indexOf(line) < 0) return;
          lesson.reached(i);
          if (filled[i]) filled[i]();
        });
      }
      rows.forEach(function (row) {
        var on = row.line === line;
        row.node.classList.toggle("lc-saying", on);
        if (on && all && row.node.scrollIntoView) row.node.scrollIntoView({block: "nearest"});
      });
    }
    var player = sounds ? tape.player(list) : null;

    /* --- the lines, with what is not answered yet hidden ------------------------------------- */
    /* The words that answer the ideas still open. */
    function open() {
      return dictation ? [] : [].concat.apply([], ideas.map(function (idea, i) {
        return lesson.done(i) ? [] : forms(idea);
      }));
    }
    function forms(idea) { return [idea.answer].concat(idea.also); }
    /* Whether a line gives idea away: it says its answer, or the sentence to write. */
    function tells(idea, text) {
      if (dictation) {
        var a = C.fold(C.plain(text), true), b = C.fold(idea.say, true);
        return a.indexOf(b) >= 0 || b.indexOf(a) >= 0;
      }
      return C.pieces(text, forms(idea)).some(function (p) { return p.key; });
    }
    /* One line in parent, its row returned; hide: all of it blurred. Its [[ ]] are the answer of
       the idea it is written under, which it may lead on from: marked once that is answered. */
    function draw(parent, line, hide) {
      var row = C.el(parent, "p", "lc-spoken" + (line.between ? " lc-between" : ""));
      if (line.who) C.el(row, "b", "", line.who + " ");
      if (hide) C.blur(row, line.text);
      else if (dictation) C.words(row, [{text: C.plain(line.text)}], true);
      else {
        var under = ideas[parseInt(line.key, 10) - 1], seen = under && lesson.done(under.at);
        C.pieces(line.text, seen ? forms(under) : open()).forEach(function (p) {
          if (p.key) C.words(row, [p], seen);
          else C.words(row, C.pieces(p.text, open()), false);
        });
      }
      return row;
    }
    /* What is heard for idea i, what is not answered yet hidden: [{line, node}]. */
    function lines(parent, i) {
      var idea = ideas[i], done = lesson.done(i);
      var known = idea.heard.some(function (l) { return !l.between && tells(idea, l.text); });
      return idea.heard.map(function (line) {
        var hide = !done && (tells(idea, line.text) || !known && !line.between);
        return {line: line, node: draw(parent, line, hide)};
      });
    }
    function peek(box, i) {
      if (!lesson.heard(i)) {
        C.el(box, "p", "", "Listen once first.");
        return;
      }
      lines(box, i);
      if (lesson.done(i) && ideas[i].vi) translated(box, ideas[i].vi);
    }
    function translated(box, text) { C.el(box, "p", "lc-vi", text).setAttribute("lang", "vi"); }
    /* What was written, its words found in key green and the others red. */
    function compared(parent, m, key) {
      C.compare(key, m ? m.text : "").words.forEach(function (w) {
        C.el(parent, "span", w.got ? "lc-got" : "lc-lost", w.text);
        if (!/-$/.test(w.text)) parent.appendChild(document.createTextNode(" "));
      });
    }
    /* The whole conversation: it plays from the start, or from the part that is pressed. */
    function whole(box) {
      rows = [];
      filled = {};
      if (player) lesson.playRow(box);
      ideas.forEach(function (idea, i) {
        var row = C.button(box, "lc-part", "", function () { if (player) lesson.play(i); });
        var m = lesson.mark(i);
        C.el(row, "small", m ? (m.right ? "lc-ok" : "lc-no") : "",
          (m ? (m.right ? "\u2713 " : "\u2717 ") : "") + (dictation ? "Sentence " + (i + 1) : idea.label));
        var side = C.el(row, "span");
        function fill() {
          C.clear(side);
          delete filled[i];
          rows = rows.concat(lines(side, i));
          if (m && !m.right) {
            C.el(side, "p", "lc-yours", m.text ?
              (m.said ? "You said " : "You wrote ") + m.text : "No answer.");
          }
        }
        if (lesson.heard(i)) fill();
        else {
          C.el(side, "p", "lc-spoken lc-between", "Listen once first.");
          filled[i] = fill;
        }
      });
    }

    /* --- the two sides of the stage ----------------------------------------------------------- */
    /* A line of the sheet, its gap given to draw(parent). */
    function gapped(parent, text, gap) {
      var cut = /_{2,}/.exec(text);
      var before = cut ? text.slice(0, cut.index) : text + " ";
      parent.appendChild(document.createTextNode(before));
      gap(parent);
      if (cut) parent.appendChild(document.createTextNode(text.slice(cut.index + cut[0].length)));
    }
    function sheet(parent) {
      var list = C.el(parent, "ul", "lc-sheet");
      ideas.forEach(function (idea, i) {
        var row = C.el(list, "li", i === lesson.index() ? "lc-now" : ""), m = lesson.mark(i);
        var named = idea.gap.indexOf(idea.label + ":") === 0;
        if (named) C.el(row, "span", "lc-name", idea.label);
        gapped(C.el(row, "span"), named ? idea.gap.slice(idea.label.length + 1).trim() : idea.gap,
          function (at) {
            var done = lesson.done(i);
            C.el(at, "span", "lc-gap" + (m ? (m.right ? " lc-ok" : " lc-no") : ""),
              done ? idea.answer + (m ? (m.right ? " \u2713" : " \u2717") : "") : "\u00a0");
          });
      });
    }
    function sentences(parent) {
      var list = C.el(parent, "div", "lc-sentences");
      ideas.forEach(function (idea, i) {
        var row = C.button(list, "lc-sentence" + (i === lesson.index() ? " lc-now" : ""), "",
          function () { lesson.open(i); });
        C.el(row, "b", "", String(i + 1));
        var side = C.el(row, "span");
        if (lesson.done(i)) {
          compared(side, lesson.mark(i), idea.say);
          if (idea.vi) lesson.hint(row, function (box) { translated(box, idea.vi); });
        } else {
          side.className = "lc-dots";
          side.textContent = C.clean(idea.say).split(" ")
            .map(function () { return "\u2022\u2022\u2022"; }).join(" ");
          row.setAttribute("aria-label", "Sentence " + (i + 1) + ", not written yet");
        }
      });
    }
    function stage(box) {
      var i = lesson.index(), idea = ideas[i], done = lesson.done(i), m = lesson.mark(i);
      var left = C.el(box, "div", "lc-left-side"), side = C.el(box, "div", "lc-right-side");
      if (dictation) sentences(left);
      else sheet(left);
      if (done && dictation) {
        var c = C.compare(idea.say, m ? m.text : "");
        lesson.verdict(side, i, c.got + " of " + c.of + " words");
      } else if (done) lesson.verdict(side, i, idea.answer);
      else if (dictation) C.el(side, "p", "lc-question", "Write sentence " + (i + 1));
      else {
        gapped(C.el(side, "p", "lc-question"), idea.gap, function (at) {
          C.el(at, "em", "", "?");
        });
      }
      if (player) lesson.playRow(side);
      if (!done) {
        lesson.box(side, dictation ? "Write the sentence" : "Type your answer", dictation);
        return;
      }
      if (!dictation && idea.trap) C.el(side, "p", "lc-why", idea.trap);
      lesson.next(side);
    }

    lesson = C.start({
      root: root, id: K.key() + ":" + o.exercise, look: cfg.LOOK,
      /* The narrator says what there is to read. */
      readSeconds: opening.length ? 0 : cfg.READ_SECONDS,
      questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: ideas.map(function (idea, i) {
        return dictation ?
          {label: String(i + 1), answer: idea.say, loose: true} :
          {label: idea.label, answer: idea.answer, accepts: idea.also,
            context: idea.gap};
      }),
      tabs: dictation ? "" : "Full conversation", unit: dictation ? "sentence" : "",
      judge: dictation ? function (idea, text) {
        var c = C.compare(idea.answer, text);
        return c.got >= c.of * cfg.RIGHT_SHARE;
      } : null,
      draw: {
        stage: function (box, now) { lesson = now; stage(box); },
        whole: function (box, now) { lesson = now; whole(box); },
        peek: peek
      },
      player: player
    });
    A.replayWith(lesson.replay);
    return lesson;
  };
  return L;
})();
/* lesson-listening:end */
</script>
<script>
/* Dictation: each idea's part of the conversation plays, then one sentence of it again, which is
   written word for word. */
if (window.ListeningLesson) window.ListeningLesson.start({exercise: "dictation", cfg: CFG});
</script>
{{/Ideas}}
```

```html back
<div id="lc-back" hidden></div>
{{FrontSide}}
```

### Exam

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    LOOK: "dark",              // "auto": light when Anki is light
    MINUTES: 10,               // the time when ExamCard holds no number of minutes
    READ_SECONDS: 30,          // time to read the questions before the recording starts
    NARRATOR_PAUSE_SECONDS: 2.5, // the silence between the narrator and the conversation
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
<div class="ie ie-listening ie-exam ie-x ie-on-right" id="ie-exam" lang="en" data-topic="{{Topic}}">
  <div class="ie-strip"><div class="lc-scene"></div><h1>{{#Title}}{{Title}}{{/Title}}{{^Title}}{{Context}}{{/Title}}</h1><span>Listening{{#Part}} Part {{Part}}{{/Part}}</span><span class="ie-hide" id="ie-range"></span><span class="ie-spacer"></span><span class="ie-chip ie-clock" id="ie-clock"></span>{{#Title}}<div class="ie-row ie-hide" id="ie-row"><p class="ie-situation">{{Context}}</p></div>{{/Title}}</div>
  <div class="ie-once"><i id="ie-once"></i></div>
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
  <div class="ie-bar"><div class="ie-nav" id="ie-nav"></div><button type="button" class="ie-btn" id="ie-flag">Flag</button><button type="button" class="ie-btn ie-primary" id="ie-finish">Finish</button></div>
  <div class="ie-result" id="ie-result"></div>
  <div class="ie-foot"><span id="ie-how">The recording plays once · select text to highlight it · keys 1–4 pick, ← → move</span></div>
</div>
<div class="ie-data"><div id="ie-d-id">{{ID}}</div><div id="ie-d-tags">{{Tags}}</div><div id="ie-d-examcard">{{ExamCard}}</div><div id="ie-d-sheet">{{Sheet}}</div><div id="ie-d-answers">{{Answers}}</div><div id="ie-d-script">{{Script}}</div><div id="ie-d-part">{{Part}}</div><div id="ie-d-context">{{Context}}</div><div id="ie-d-accent">{{Accent}}</div></div>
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

  /* The band the learner aims for: Omnia's Target Band, else the card's own. */
  S.target = function (cfg) {
    var told = window.omniaIelts;
    return told && told.target || cfg.TARGET_BAND;
  };
  /* What a mean band comes to against it, the card's share: all of it at the target, 0.2 less for
     each half band under it. */
  S.against = function (mean, target) {
    return Math.max(0, Math.min(1, 1 - (target - mean) / 2.5));
  };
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
   evidence, a play button). reveal(pane, el) scrolls a pane to el. */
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
      function flag() {
        flags[n] = !flags[n];
        b.classList.toggle("ie-flagged", flags[n]);
        if (opts.flagged) opts.flagged(n, flags[n]);
      }
      var b = K.button(parent, "ie-qn", String(n), flag);
      b.title = "Flag for review";
      b.ieFlag = flag;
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
      /* Flag (or unflag) the question on screen, the first one before any was looked at. */
      flag: function () {
        var c = controls[current || numbers[0]];
        if (c && !locked) c.badge.ieFlag();
      },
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

  /* Question n as the paper asks it, its own gap a line, any other gap of the line dots. */
  function asked(sheet, n) {
    var found = {text: "", options: []};
    sheet.groups.forEach(function (g) {
      g.lines.forEach(function (ln) {
        if (ln.numbers.indexOf(n) < 0) return;
        found.text = ln.parts.join(" \u00b7 ").replace(/\{(\d+)\}/g, function (gap, m) {
          return parseInt(m, 10) !== n ? "\u2026" : LISTED.indexOf(g.kind) >= 0 || WORDS[g.kind] ? "" :
            "_____";
        }).trim();
        found.options = ln.options && ln.options.length ? ln.options : g.options;
      });
    });
    return found;
  }
  /* The words of the choices a letter key names, or "". */
  function choice(options, key) {
    var keys = key.split(/\s*,\s*/);
    return options.filter(function (c) { return keys.indexOf(c.key) >= 0; })
      .map(function (c) { return c.text; }).join(" \u00b7 ");
  }
  /* Bring el into view: inside pane when that scrolls (the page stays put), else in the page. */
  P.reveal = function (pane, el) {
    if (!el) return;
    if (pane && pane.scrollHeight > pane.clientHeight + 1 && pane.getBoundingClientRect) {
      pane.scrollTop += el.getBoundingClientRect().top - pane.getBoundingClientRect().top -
        pane.clientHeight / 3;
    } else K.show(el);
  };
  /* The back's list: one row per question with its words, the key always, right or wrong once
     answered. */
  P.results = function (box, sheet, key, given, marks, extra) {
    var M = window.IELTSMarkup;
    M.sheet.numbers(sheet).forEach(function (n, index) {
      var answer = M.answers.answer(key, n), said = given ? given[n] || "" : "";
      var state = marks ? (marks[n] ? "ie-ok" : "ie-bad") : "ie-off";
      var row = K.el(box, "div", "ie-res " + state), about = asked(sheet, n);
      K.el(row, "span", "ie-qn", String(n));
      if (marks) K.el(row, "span", "ie-res-mark", marks[n] ? "✓" : "✗");
      if (marks && !marks[n]) K.el(row, "span", "ie-res-you", said || "–");
      K.el(row, "span", "ie-res-key",
        (marks && !marks[n] ? "→ " : "") + (answer ? answer.text : ""));
      var words = answer ? choice(about.options, answer.text) : "";
      if (words) html(K.el(row, "span", "ie-res-opt"), words);
      if (about.text) html(K.el(row, "div", "ie-res-ask"), about.text);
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
  /* How many lines the narrator opens the Script with: N(f): You will hear ... */
  L.narrated = function (lines) {
    var n = 0;
    while (lines[n] && lines[n].who === "N") n += 1;
    return n;
  };
  /* The lines drawn in box, one row each: the speaker, then the words. The rows, in order. */
  L.script = function (box, lines) {
    var told = L.narrated(lines);
    return lines.map(function (line, i) {
      var row = K.el(box, "div", "ie-sline" + (i < told ? " ie-narrator" : ""));
      K.el(row, "span", "ie-who", i < told ? "Narrator" : line.who);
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
/* lesson-sound:begin */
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
/* lesson-sound:end */
</script>
<script>
/* Listening Exam front: one part of the computer-delivered test. CFG.READ_SECONDS to read the
   questions, then the Exam audio plays once, in order (▶ or P starts it early; R does nothing),
   then CFG.CHECK_SECONDS to check, and the paper is handed in; Finish hands it in at any
   time. The clock counts down ExamCard's minutes. Handing in marks the paper, reports the
   score to Omnia's Answer Grading and turns the card over; without Omnia, Check marks it here
   and you grade yourself. A map or plan (Figure) sits beside the questions (tabs on a phone).
   A Script that opens with the narrator, N(f): You will hear ..., is run as the test runs it:
   the situation is read out as the card opens, then comes the time to read, then their last line
   (Now listen carefully ...), CFG.NARRATOR_PAUSE_SECONDS of silence, and the recording. Its audio
   holds one clip per line of the Script, or two stretches of one recording: what is read out at
   the opening, and the rest. */
(function () {
  var K = window.IELTSKit, S = window.IELTSShell, M = window.IELTSMarkup, P = window.IELTSPaper;
  var A = window.IELTSAudio, X = window.IELTSListeningExam, root = document.getElementById("ie-exam");
  var Q = window.LessonSound, L = window.IELTSListening;
  if (!K || !S || !M || !P || !A || !X || !Q || !L || !root) return;
  var paperBox = document.getElementById("ie-paper"), result = document.getElementById("ie-result");
  var how = document.getElementById("ie-how"), nav = document.getElementById("ie-nav");
  var range = document.getElementById("ie-range"), phase = document.getElementById("ie-phase");
  var play = document.getElementById("ie-play"), noAudio = document.getElementById("ie-noaudio");
  var read = X.read(), clips = A.clips("exam"), tab = S.tabs(root);
  var paper = null, navigator = null, sitting = null, stage = "tell", timer = null, player = null;
  if (!document.getElementById("ie-left").querySelector(".ie-figure")) root.classList.add("ie-single");
  if (CFG.LOOK === "auto") root.classList.add("ie-auto");
  tab("right");
  S.highlight([document.getElementById("ie-left"), document.getElementById("ie-right")]);
  A.once();
  var opening = [], situation = document.getElementById("ie-row");
  (function () {
    var lines = L.lines(K.html("script")), told = L.narrated(lines);
    var each = clips.length === lines.length;
    if (!told || !each && clips.length !== 2) return;
    root.classList.add("ie-narrated");
    if (situation) situation.classList.remove("ie-hide");
    var cut = each ? Math.max(1, told - 1) : 1, said = each ? clips.slice(told) : [];
    opening = clips.slice(0, cut);
    if (!each) {
      clips = clips.slice(cut);
      return;
    }
    var scene = Q.scene(K.raw("tags"), K.raw("context"), K.raw("part")), between = [];
    Q.dress(said.map(function (clip, i) {
      return {clip: clip, how: Q.of(scene, lines[told + i].who, lines[told].who)};
    }));
    between.push(Q.silence(CFG.NARRATOR_PAUSE_SECONDS));
    if (scene.kind === "phone" && scene.rings) between.push(Q.ring(K.raw("accent")));
    clips = clips.slice(cut, told).concat(between, said);
  })();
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
    button: document.getElementById("ie-finish"), finishLabel: "Finish", checkLabel: "Check",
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
  /* How far the recording is, along the line under the title. */
  var media = document.getElementById("dynPlayer"), now = null, sounded = 0;
  media.addEventListener("playing", function () { sounded = sounded || Date.now(); });
  media.addEventListener("timeupdate", function () {
    if (!now || stage !== "listen") return;
    var long = (now.end === null ? media.duration : now.end) - now.from;
    var share = long > 0 ? Math.min(1, (media.currentTime - now.from) / long) : 0;
    document.getElementById("ie-once").style.width = (now.at + share) / clips.length * 100 + "%";
  });
  /* The stages: tell (the narrator opens), read, listen (the recording, once), check (then hand
     in). The play control goes on to the next one. */
  function phaseClock(seconds, prefix, up) {
    phase.classList.remove("ie-amber", "ie-time-up");
    timer = K.clock(phase, seconds, {prefix: prefix, up: up});
  }
  function told(on) {
    root.classList.toggle("ie-told", on);
    play.textContent = on ? "Skip" : "▶ Play now";
  }
  function tell() {
    if (!opening.length) {
      reading();
      return;
    }
    told(true);
    phase.textContent = "The narrator tells you what you will hear";
    player = A.play(opening, {
      started: function (i) { root.classList.toggle("ie-told-read", i > 0); },
      failed: failed,
      done: reading
    });
  }
  function reading() {
    if (stage !== "tell") return;
    stage = "read";
    if (player) player.stop();
    told(false);
    phaseClock(CFG.READ_SECONDS, "Read the questions · ", listen);
  }
  /* A tap that lets the sound start, where an app holds it back, reaches the button too: it is no
     press to skip. */
  function onward() {
    if (stage !== "tell") listen();
    else if (sounded && Date.now() - sounded > 400) reading();
  }
  function failed(_, clip) {
    noAudio.textContent = "This audio cannot be played: " + clip.file;
    noAudio.classList.remove("ie-hide");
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
    player = A.play(clips, {
      started: function (i, clip) { now = {at: i, from: clip.start || 0, end: clip.end}; },
      failed: failed,
      done: check
    });
  }
  function check() {
    if (stage !== "listen") return;
    stage = "check";
    play.classList.add("ie-hide");
    phaseClock(CFG.CHECK_SECONDS, "Check your answers · ", function () {
      sitting.finish("check");
    });
  }
  document.getElementById("ie-flag").addEventListener("click", function () {
    if (paper) paper.flag();
  });
  play.addEventListener("click", onward);
  tell();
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
    if ((key === "p" || key === "P") && (stage === "tell" || stage === "read")) {
      onward();
      return true;
    }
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
    LOOK: "dark",       // "auto": light when Anki is light
    TARGET_BAND: 7.5,   // the band you aim for (Omnia: Target Band): the back says what it needs on this part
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
<div class="ie ie-listening ie-exam ie-x ie-back ie-on-right" id="ie-exam" lang="en" data-topic="{{Topic}}">
  <div class="ie-strip"><div class="lc-scene"></div><h1>{{#Title}}{{Title}}{{/Title}}{{^Title}}{{Context}}{{/Title}}</h1><span>Listening{{#Part}} Part {{Part}}{{/Part}}</span><span class="ie-hide" id="ie-range"></span><span class="ie-spacer"></span></div>
  <div class="ie-sum"><div class="ie-verdict" id="ie-verdict"></div><div class="ie-tocheck" id="ie-tocheck"></div><div class="ie-grade" id="ie-grade"></div><div class="ie-bandline" id="ie-bandline"></div></div>
  <div class="ie-problem ie-hide" id="ie-problem"></div>
  <div class="ie-tabs"><button type="button" class="ie-tab" data-pane="left">Script</button><button type="button" class="ie-tab" data-pane="right">Questions</button></div>
  <div class="ie-split">
    <div class="ie-pane ie-pane-left" id="ie-left"><div class="ie-script" id="ie-script"></div></div>
    <div class="ie-pane ie-pane-right" id="ie-right">
      {{#Figure}}<div class="ie-figure">{{Figure}}</div>{{/Figure}}
      <div class="ie-results" id="ie-results"></div>
    </div>
  </div>
  <div class="ie-bar"><div class="ie-nav" id="ie-nav"></div></div>
  <div class="ie-foot"><span id="ie-how">Click a question to see the line that answers it; ▶ plays it.</span><details><summary>About this part</summary>{{ID}}{{#Source}} · Source: {{Source}}{{/Source}}{{^Verified}} · Not checked yet{{/Verified}}<span class="ie-hide" id="ie-ai"> · AI voices</span> <span class="ie-hide" id="ie-band"></span></details></div>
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

  /* The band the learner aims for: Omnia's Target Band, else the card's own. */
  S.target = function (cfg) {
    var told = window.omniaIelts;
    return told && told.target || cfg.TARGET_BAND;
  };
  /* What a mean band comes to against it, the card's share: all of it at the target, 0.2 less for
     each half band under it. */
  S.against = function (mean, target) {
    return Math.max(0, Math.min(1, 1 - (target - mean) / 2.5));
  };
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
   evidence, a play button). reveal(pane, el) scrolls a pane to el. */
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
      function flag() {
        flags[n] = !flags[n];
        b.classList.toggle("ie-flagged", flags[n]);
        if (opts.flagged) opts.flagged(n, flags[n]);
      }
      var b = K.button(parent, "ie-qn", String(n), flag);
      b.title = "Flag for review";
      b.ieFlag = flag;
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
      /* Flag (or unflag) the question on screen, the first one before any was looked at. */
      flag: function () {
        var c = controls[current || numbers[0]];
        if (c && !locked) c.badge.ieFlag();
      },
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

  /* Question n as the paper asks it, its own gap a line, any other gap of the line dots. */
  function asked(sheet, n) {
    var found = {text: "", options: []};
    sheet.groups.forEach(function (g) {
      g.lines.forEach(function (ln) {
        if (ln.numbers.indexOf(n) < 0) return;
        found.text = ln.parts.join(" \u00b7 ").replace(/\{(\d+)\}/g, function (gap, m) {
          return parseInt(m, 10) !== n ? "\u2026" : LISTED.indexOf(g.kind) >= 0 || WORDS[g.kind] ? "" :
            "_____";
        }).trim();
        found.options = ln.options && ln.options.length ? ln.options : g.options;
      });
    });
    return found;
  }
  /* The words of the choices a letter key names, or "". */
  function choice(options, key) {
    var keys = key.split(/\s*,\s*/);
    return options.filter(function (c) { return keys.indexOf(c.key) >= 0; })
      .map(function (c) { return c.text; }).join(" \u00b7 ");
  }
  /* Bring el into view: inside pane when that scrolls (the page stays put), else in the page. */
  P.reveal = function (pane, el) {
    if (!el) return;
    if (pane && pane.scrollHeight > pane.clientHeight + 1 && pane.getBoundingClientRect) {
      pane.scrollTop += el.getBoundingClientRect().top - pane.getBoundingClientRect().top -
        pane.clientHeight / 3;
    } else K.show(el);
  };
  /* The back's list: one row per question with its words, the key always, right or wrong once
     answered. */
  P.results = function (box, sheet, key, given, marks, extra) {
    var M = window.IELTSMarkup;
    M.sheet.numbers(sheet).forEach(function (n, index) {
      var answer = M.answers.answer(key, n), said = given ? given[n] || "" : "";
      var state = marks ? (marks[n] ? "ie-ok" : "ie-bad") : "ie-off";
      var row = K.el(box, "div", "ie-res " + state), about = asked(sheet, n);
      K.el(row, "span", "ie-qn", String(n));
      if (marks) K.el(row, "span", "ie-res-mark", marks[n] ? "✓" : "✗");
      if (marks && !marks[n]) K.el(row, "span", "ie-res-you", said || "–");
      K.el(row, "span", "ie-res-key",
        (marks && !marks[n] ? "→ " : "") + (answer ? answer.text : ""));
      var words = answer ? choice(about.options, answer.text) : "";
      if (words) html(K.el(row, "span", "ie-res-opt"), words);
      if (about.text) html(K.el(row, "div", "ie-res-ask"), about.text);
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
  /* How many lines the narrator opens the Script with: N(f): You will hear ... */
  L.narrated = function (lines) {
    var n = 0;
    while (lines[n] && lines[n].who === "N") n += 1;
    return n;
  };
  /* The lines drawn in box, one row each: the speaker, then the words. The rows, in order. */
  L.script = function (box, lines) {
    var told = L.narrated(lines);
    return lines.map(function (line, i) {
      var row = K.el(box, "div", "ie-sline" + (i < told ? " ie-narrator" : ""));
      K.el(row, "span", "ie-who", i < told ? "Narrator" : line.who);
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
   with its words, the key and a ▶ for the words that give it (its [Qn] line of the Exam audio,
   or with Cues a stretch of the recording); the whole script beside them, the answers green. A
   question chosen lights its line. A card turned over before Finish is scored and reported
   here. */
(function () {
  var K = window.IELTSKit, S = window.IELTSShell, M = window.IELTSMarkup, P = window.IELTSPaper;
  var A = window.IELTSAudio, L = window.IELTSListening, X = window.IELTSListeningExam;
  var verdict = document.getElementById("ie-verdict"), grade = document.getElementById("ie-grade");
  var bandline = document.getElementById("ie-bandline"), results = document.getElementById("ie-results");
  var box = document.getElementById("ie-script"), range = document.getElementById("ie-range");
  if (!K || !S || !M || !P || !A || !L || !X || !verdict || !grade || !bandline || !results ||
    !box || !range) return;
  var root = document.getElementById("ie-exam"), tocheck = document.getElementById("ie-tocheck");
  var left = document.getElementById("ie-left"), right = document.getElementById("ie-right");
  if (CFG.LOOK === "auto") root.classList.add("ie-auto");
  var tab = S.tabs(root), rows = {};
  tab("right");
  var read = X.read(), clips = A.clips("exam"), lines = L.lines(K.html("script"));
  var said = L.script(box, lines);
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
    verdict.textContent = state.correct + " of " + state.total;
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
      L.mark([said[at]], key.forms.slice().sort(function (a, b) { return b.length - a.length; }),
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
      var heard = stretch(n);
      rows[n] = row;
      if (!heard) return;
      K.button(row, "ie-play ie-play-small", "▶", function () { A.play(heard, {}); })
        .setAttribute("aria-label", "Play the line that answers question " + n);
    });
  /* The line that answers question n, lit. */
  function find(n) {
    var at = lineOf(n);
    said.forEach(function (row, i) { row.classList.toggle("ie-now", i === at); });
    return at >= 0 ? said[at] : null;
  }
  /* The questions to look at again, and the bar of numbers: one chosen shows the line that answers it. */
  var numbers = M.sheet.numbers(read.sheet), marks = state ? state.marks : null, current = null;
  var wrong = marks ? numbers.filter(function (n) { return !marks[n]; }) : [];
  var bar = S.navigator(document.getElementById("ie-nav"), numbers, choose);
  var chips = document.querySelectorAll("#ie-nav .ie-nav-q");
  numbers.forEach(function (n, i) {
    if (marks) chips[i].classList.add(marks[n] ? "ie-ok" : "ie-bad");
    rows[n].addEventListener("click", function () { choose(n); });
  });
  if (marks) {
    tocheck.textContent = (wrong.length ? "Check " + wrong.join(", ") : "All correct");
  }
  function show(n) {
    if (current !== null) rows[current].classList.remove("ie-now");
    current = n;
    rows[n].classList.add("ie-now");
    bar.paint({}, {}, n);
    return find(n);
  }
  function choose(n) {
    var at = show(n);
    tab(at ? "left" : "right");
    P.reveal(right, rows[n]);
    P.reveal(left, at);
  }
  K.keys(root, function (key) {
    var to = numbers.indexOf(current) + (key === "ArrowRight" ? 1 : key === "ArrowLeft" ? -1 : 0);
    if (!/^Arrow(Left|Right)$/.test(key) || !numbers[to]) return false;
    choose(numbers[to]);
    return true;
  });
  var first = show(wrong.length ? wrong[0] : numbers[0]);
  if (left.scrollHeight > left.clientHeight + 1) P.reveal(left, first);
  /* About what a whole test at this rate scores, and what the target band needs here. */
  function band(correct, of) {
    var target = S.target(CFG), raw = Math.round(correct / of * 40), reached = null, needs = null;
    CFG.BANDS.forEach(function (row) {
      if (reached === null && raw >= row[0]) reached = row[1];
      if (row[1] >= target) needs = row[0];
    });
    var line = "At this rate a whole test scores about " + raw + "/40" +
      (reached !== null ? ", band " + reached : "");
    if (needs !== null) {
      line += " · band " + target + " needs about " + needs + "/40 (" +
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

/* lesson-scenes:begin */
/* The scenes, one per topic (docs/samples/shared/lesson/scenes): a card whose
   data-topic names none keeps its skill's own colours. */
[data-topic~="arts" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%232a0f2e'/%3E%3Cstop offset='1' stop-color='%234a1638'/%3E%3C/linearGradient%3E%3ClinearGradient id='c' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23b3263f'/%3E%3Cstop offset='1' stop-color='%235c1230'/%3E%3C/linearGradient%3E%3ClinearGradient id='b' x1='1' x2='.2' y2='1'%3E%3Cstop stop-color='%23fff1c4' stop-opacity='.9'/%3E%3Cstop offset='1' stop-color='%23fff1c4' stop-opacity='.06'/%3E%3C/linearGradient%3E%3ClinearGradient id='f' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23c4744a'/%3E%3Cstop offset='1' stop-color='%234f2430'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Cpath d='M0 296H1200V420H0z' fill='url(%23f)'/%3E%3Cpath d='M1090 30L560 330H1010z' fill='url(%23b)'/%3E%3Cellipse cx='800' cy='330' rx='270' ry='30' fill='%23ffe6ae' opacity='.7'/%3E%3Cpath d='M0 0H400Q330 190 420 330H0z' fill='url(%23c)'/%3E%3Cpath d='M40 0h44Q70 210 70 330h-44Q30 200 40 0zM130 0h44Q160 210 160 330h-44Q120 200 130 0zM220 0h44Q250 210 250 330h-44Q210 200 220 0zM310 0h44Q340 210 340 330h-44Q300 200 310 0z' fill='%237d1a38' opacity='.8'/%3E%3Cpath d='M1200 0H1120Q1160 190 1110 330H1200z' fill='url(%23c)'/%3E%3Cpath d='M0 0H1200V34Q1100 74 1000 34T800 34 600 34 400 34 200 34 0 34z' fill='%23c9304a'/%3E%3Cpath d='M690 214L930 128 962 144 912 216z' fill='%231b0f22'/%3E%3Cpath d='M700 212L932 132l22 10-46 70z' fill='%236d4a58'/%3E%3Cpath d='M890 214l14-52' stroke='%23ffd98c' stroke-width='4' fill='none' stroke-linecap='round'/%3E%3Cpath d='M672 214h250q46 4 40 34t-60 26H672z' fill='%23120a18'/%3E%3Cpath d='M672 214h250q24 2 34 12H672z' fill='%238d6470'/%3E%3Crect x='654' y='236' width='40' height='14' fill='%23fff6e2'/%3E%3Crect x='654' y='250' width='40' height='8' fill='%23120a18'/%3E%3Cpath d='M690 274v50M806 274v52M930 268v56' stroke='%23120a18' stroke-width='9' fill='none' stroke-linecap='round'/%3E%3Cg fill='%23120a18'%3E%3Ccircle cx='606' cy='190' r='15'/%3E%3Cpath d='M590 208q24-8 34 10l4 26 34-6 3 9-46 14-22 6-4 14h42v8h-14v50h-7v-50h-26v50h-7v-60z'/%3E%3C/g%3E%3Cpath d='M617 182q6 8 1 18M622 214l5 26' stroke='%23ffd98c' stroke-width='4' fill='none' stroke-linecap='round'/%3E%3C/svg%3E"); }
[data-topic~="booking" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%235a2430'/%3E%3Cstop offset='1' stop-color='%238a3a3a'/%3E%3C/linearGradient%3E%3ClinearGradient id='d' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23e39a5c'/%3E%3Cstop offset='1' stop-color='%238c4327'/%3E%3C/linearGradient%3E%3CradialGradient id='l'%3E%3Cstop stop-color='%23ffdf9e'/%3E%3Cstop offset='1' stop-color='%23ffdf9e' stop-opacity='0'/%3E%3C/radialGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Cpath d='M0 0H560V300H0z' fill='%234a1c2a'/%3E%3Crect x='560' y='0' width='14' height='300' fill='%236d2b33'/%3E%3Ccircle cx='1010' cy='150' r='260' fill='url(%23l)' opacity='.75'/%3E%3Crect x='636' y='90' width='274' height='134' fill='%23c57a48'/%3E%3Crect x='636' y='90' width='8' height='134' fill='%238f4a30'/%3E%3Cpath d='M650 104h34v30h-34zM692 104h34v30h-34zM734 104h34v30h-34zM776 104h34v30h-34zM818 104h34v30h-34zM860 104h34v30h-34zM650 142h34v30h-34zM692 142h34v30h-34zM734 142h34v30h-34zM776 142h34v30h-34zM818 142h34v30h-34zM860 142h34v30h-34zM650 180h34v30h-34zM692 180h34v30h-34zM734 180h34v30h-34zM776 180h34v30h-34zM818 180h34v30h-34zM860 180h34v30h-34z' fill='%236a2c2a'/%3E%3Cpath d='M668 112v9M752 112v9M794 150v9M878 112v9M668 188v9M710 150v9M836 188v9' stroke='%23ffd98c' stroke-width='4' fill='none' stroke-linecap='round'/%3E%3Cg fill='%23ffd98c'%3E%3Crect x='663' y='121' width='10' height='7'/%3E%3Crect x='747' y='121' width='10' height='7'/%3E%3Crect x='789' y='159' width='10' height='7'/%3E%3Crect x='873' y='121' width='10' height='7'/%3E%3Crect x='663' y='197' width='10' height='7'/%3E%3Crect x='705' y='159' width='10' height='7'/%3E%3Crect x='831' y='197' width='10' height='7'/%3E%3C/g%3E%3Crect x='420' y='258' width='780' height='18' fill='%23f2b57a'/%3E%3Crect x='420' y='276' width='780' height='144' fill='url(%23d)'/%3E%3Cpath d='M500 300h180v90H500zM720 300h180v90H720zM940 300h180v90H940z' fill='%237a3824' opacity='.45'/%3E%3Crect x='1003' y='170' width='12' height='84' fill='%233c1720'/%3E%3Cpath d='M985 258q24-16 48 0z' fill='%233c1720'/%3E%3Cpath d='M962 172l26-62h42l26 62z' fill='%23ffe6ae'/%3E%3Cpath d='M962 172l26-62h12l-14 62z' fill='%23e9a95f'/%3E%3Cpath d='M700 252a42 38 0 0 1 84 0z' fill='%23ffcf6b'/%3E%3Cpath d='M700 252a42 38 0 0 1 40-38q-22 14-20 38z' fill='%23c57a2e'/%3E%3Crect x='692' y='250' width='100' height='9' fill='%234a1c2a'/%3E%3Crect x='738' y='206' width='8' height='10' fill='%234a1c2a'/%3E%3Ccircle cx='742' cy='204' r='6' fill='%23ffe6ae'/%3E%3Cpath d='M560 258l60-8 34 6-52 8z' fill='%23fff1d6'/%3E%3Cpath d='M640 242l-34 14' stroke='%233c1720' stroke-width='5' fill='none' stroke-linecap='round'/%3E%3C/svg%3E"); }
[data-topic~="campus" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%237fb2c9'/%3E%3Cstop offset='1' stop-color='%23f6dcb0'/%3E%3C/linearGradient%3E%3ClinearGradient id='w' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23e9b98a'/%3E%3Cstop offset='1' stop-color='%23c98562'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%237c9a5c'/%3E%3Cstop offset='1' stop-color='%233c5a3d'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Ccircle cx='1090' cy='110' r='44' fill='%23fff6da'/%3E%3Cpath d='M0 240Q240 190 480 230T1200 220V420H0z' fill='%239db48f'/%3E%3Cpath d='M0 296H1200V420H0z' fill='url(%23g)'/%3E%3Crect x='560' y='186' width='520' height='114' fill='url(%23w)'/%3E%3Cpath d='M548 186l26-26h492l26 26z' fill='%238a4a40'/%3E%3Cpath d='M768 92h92v208h-92z' fill='%23f3cb9c'/%3E%3Cpath d='M768 92h28v208h-28z' fill='%23b1735a'/%3E%3Cpath d='M758 94l56-54 56 54z' fill='%238a4a40'/%3E%3Cpath d='M758 94l56-54v54z' fill='%236a3336'/%3E%3Ccircle cx='822' cy='124' r='18' fill='%23fffaf0'/%3E%3Cpath d='M822 124v-11M822 124h8' stroke='%236a3336' stroke-width='3' fill='none' stroke-linecap='round'/%3E%3Cg fill='%235a3b46'%3E%3Crect x='584' y='206' width='20' height='34'/%3E%3Crect x='620' y='206' width='20' height='34'/%3E%3Crect x='656' y='206' width='20' height='34'/%3E%3Crect x='692' y='206' width='20' height='34'/%3E%3Crect x='728' y='206' width='20' height='34'/%3E%3Crect x='884' y='206' width='20' height='34'/%3E%3Crect x='920' y='206' width='20' height='34'/%3E%3Crect x='956' y='206' width='20' height='34'/%3E%3Crect x='992' y='206' width='20' height='34'/%3E%3Crect x='1028' y='206' width='20' height='34'/%3E%3Crect x='584' y='254' width='20' height='32'/%3E%3Crect x='620' y='254' width='20' height='32'/%3E%3Crect x='656' y='254' width='20' height='32'/%3E%3Crect x='692' y='254' width='20' height='32'/%3E%3Crect x='884' y='254' width='20' height='32'/%3E%3Crect x='920' y='254' width='20' height='32'/%3E%3Crect x='956' y='254' width='20' height='32'/%3E%3Crect x='992' y='254' width='20' height='32'/%3E%3Crect x='1028' y='254' width='20' height='32'/%3E%3C/g%3E%3Cpath d='M796 300v-44a20 20 0 0 1 40 0v44z' fill='%235a3b46'/%3E%3Cpath d='M796 300h40l110 120H640z' fill='%23f2ddb8'/%3E%3Crect x='500' y='236' width='12' height='66' fill='%235d4a3c'/%3E%3Ccircle cx='506' cy='204' r='46' fill='%234f7a4a'/%3E%3Ccircle cx='524' cy='192' r='30' fill='%2386ab62'/%3E%3Crect x='1128' y='240' width='12' height='62' fill='%235d4a3c'/%3E%3Ccircle cx='1134' cy='210' r='44' fill='%235f8a50'/%3E%3Ccircle cx='1150' cy='196' r='28' fill='%239cbc6c'/%3E%3Cg fill='%232d3a4a'%3E%3Ccircle cx='766' cy='318' r='8'/%3E%3Cpath d='M756 330h20l4 40h-8l-6 32-8-32h-8z'/%3E%3C/g%3E%3Cg fill='%23b5443a'%3E%3Ccircle cx='880' cy='330' r='9'/%3E%3Cpath d='M868 344h24l5 40h-10l-7 32-7-32h-10z'/%3E%3C/g%3E%3Cpath d='M776 330l10 8v20l-10-2z' fill='%23d98a4a'/%3E%3C/svg%3E"); }
[data-topic~="city" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%2328305e'/%3E%3Cstop offset='0.5' stop-color='%238a5c8f'/%3E%3Cstop offset='1' stop-color='%23ffb082'/%3E%3C/linearGradient%3E%3ClinearGradient id='w' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23e08f7d'/%3E%3Cstop offset='1' stop-color='%232a2850'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Ccircle cx='1070' cy='150' r='42' fill='%23ffe9bd'/%3E%3Cg fill='%235a4a80'%3E%3Crect x='40' y='170' width='90' height='120'/%3E%3Crect x='150' y='130' width='70' height='160'/%3E%3Crect x='240' y='190' width='110' height='100'/%3E%3Crect x='380' y='150' width='80' height='140'/%3E%3Crect x='480' y='200' width='100' height='90'/%3E%3Crect x='1010' y='190' width='80' height='100'/%3E%3Crect x='1110' y='160' width='90' height='130'/%3E%3C/g%3E%3Crect x='600' y='140' width='84' height='150' fill='%2333305e'/%3E%3Crect x='652' y='140' width='32' height='150' fill='%238a5a86'/%3E%3Crect x='700' y='96' width='70' height='194' fill='%2329264e'/%3E%3Crect x='743' y='96' width='27' height='194' fill='%23a5698a'/%3E%3Cpath d='M700 96l35-46 35 46z' fill='%2329264e'/%3E%3Cpath d='M735 50l35 46h-26z' fill='%23a5698a'/%3E%3Crect x='790' y='160' width='92' height='130' fill='%2333305e'/%3E%3Crect x='847' y='160' width='35' height='130' fill='%23b87488'/%3E%3Crect x='900' y='114' width='78' height='176' fill='%2329264e'/%3E%3Crect x='948' y='114' width='30' height='176' fill='%23c98288'/%3E%3Crect x='936' y='80' width='5' height='34' fill='%23c98288'/%3E%3Crect x='990' y='184' width='70' height='106' fill='%2333305e'/%3E%3Crect x='1033' y='184' width='27' height='106' fill='%23b87488'/%3E%3Cg fill='%23ffd98a'%3E%3Crect x='612' y='160' width='10' height='12'/%3E%3Crect x='630' y='160' width='10' height='12'/%3E%3Crect x='612' y='184' width='10' height='12'/%3E%3Crect x='630' y='208' width='10' height='12'/%3E%3Crect x='612' y='232' width='10' height='12'/%3E%3Crect x='712' y='118' width='10' height='12'/%3E%3Crect x='728' y='142' width='10' height='12'/%3E%3Crect x='712' y='166' width='10' height='12'/%3E%3Crect x='728' y='190' width='10' height='12'/%3E%3Crect x='712' y='214' width='10' height='12'/%3E%3Crect x='802' y='180' width='10' height='12'/%3E%3Crect x='820' y='204' width='10' height='12'/%3E%3Crect x='802' y='228' width='10' height='12'/%3E%3Crect x='912' y='136' width='10' height='12'/%3E%3Crect x='928' y='160' width='10' height='12'/%3E%3Crect x='912' y='184' width='10' height='12'/%3E%3Crect x='928' y='208' width='10' height='12'/%3E%3Crect x='1002' y='204' width='10' height='12'/%3E%3Crect x='1018' y='228' width='10' height='12'/%3E%3C/g%3E%3Crect x='0' y='288' width='1200' height='132' fill='url(%23w)'/%3E%3Cpath d='M620 306h60M716 316h44M800 306h70M906 320h60M1040 304h80M1020 326h110M1050 348h60' stroke='%23ffd2a0' stroke-width='5' fill='none' stroke-linecap='round' opacity='.55'/%3E%3Cpath d='M0 282H1200' stroke='%23201d40' stroke-width='10' fill='none' stroke-linecap='round'/%3E%3Cpath d='M330 282V196M560 282V196M330 200Q445 300 560 200M330 200Q250 290 150 280M560 200Q590 250 640 280' stroke='%23201d40' stroke-width='7' fill='none' stroke-linecap='round'/%3E%3Cpath d='M365 282V228M400 282V250M445 282V256M490 282V250M525 282V228' stroke='%23201d40' stroke-width='3' fill='none' stroke-linecap='round'/%3E%3Cpath d='M760 344h110l-18 26h-72z' fill='%23201d40'/%3E%3Cpath d='M790 344v-18h40l10 18z' fill='%23ffb082'/%3E%3C/svg%3E"); }
[data-topic~="health" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23ff9a7a'/%3E%3Cstop offset='1' stop-color='%23ffd9a0'/%3E%3C/linearGradient%3E%3ClinearGradient id='w' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23f7b48c'/%3E%3Cstop offset='1' stop-color='%234f8a92'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%233f7a62'/%3E%3Cstop offset='1' stop-color='%231f4640'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Ccircle cx='980' cy='176' r='54' fill='%23fff5d6'/%3E%3Cpath d='M0 210Q200 150 430 200T900 196T1200 190V260H0z' fill='%23c9707a'/%3E%3Cpath d='M0 232Q300 196 620 228T1200 220V270H0z' fill='%238f5470'/%3E%3Crect x='0' y='250' width='1200' height='90' fill='url(%23w)'/%3E%3Cpath d='M930 262h100M900 276h150M944 290h84M880 304h60' stroke='%23fff1cf' stroke-width='5' fill='none' stroke-linecap='round' opacity='.8'/%3E%3Cpath d='M0 330Q400 296 760 312T1200 300V420H0z' fill='url(%23g)'/%3E%3Cpath d='M300 420Q640 326 1200 326V346Q760 352 560 420z' fill='%23efc79a'/%3E%3Cg fill='none' stroke='%232a1b30' stroke-width='14' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M796 196l-16 48 28 26-10 48M780 244l-22 26-34-4M796 202l30 22 22-12M790 206l-26 20 4 22'/%3E%3C/g%3E%3Cpath d='M797 202l-13 36' stroke='%23ff6f59' stroke-width='22' fill='none' stroke-linecap='round'/%3E%3Ccircle cx='803' cy='176' r='14' fill='%23d9946f'/%3E%3Cpath d='M788 180q-4-22 16-20 14 2 12 12-14-2-18 4-2 6-10 4z' fill='%232a1b30'/%3E%3Cg fill='none' stroke='%233a2238' stroke-width='13' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M910 210l-14 44 26 24-10 44M896 254l-20 24-30-4M910 216l28 20 20-10M904 218l-24 18 4 20'/%3E%3C/g%3E%3Cpath d='M911 215l-11 32' stroke='%23ffe08a' stroke-width='20' fill='none' stroke-linecap='round'/%3E%3Ccircle cx='917' cy='190' r='13' fill='%23a9684e'/%3E%3Cpath d='M903 193q-3-20 15-18 13 2 11 11-13-2-16 4-2 5-10 3zM903 186l-15 8 4 7 12-6z' fill='%233a2238'/%3E%3Crect x='1106' y='190' width='13' height='140' fill='%233a2a30'/%3E%3Ccircle cx='1110' cy='164' r='56' fill='%232f6a56'/%3E%3Ccircle cx='1130' cy='146' r='38' fill='%236fa56f'/%3E%3Crect x='596' y='240' width='9' height='80' fill='%233a2a30'/%3E%3Ccircle cx='600' cy='226' r='34' fill='%232f6a56'/%3E%3Ccircle cx='612' cy='216' r='22' fill='%235b9468'/%3E%3C/svg%3E"); }
[data-topic~="history" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%237a3a55'/%3E%3Cstop offset='0.5' stop-color='%23f08a5a'/%3E%3Cstop offset='1' stop-color='%23ffd592'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23d98d58'/%3E%3Cstop offset='1' stop-color='%236a3340'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Ccircle cx='1030' cy='196' r='58' fill='%23fff2c8'/%3E%3Cpath d='M0 262L190 200 330 250 520 196 700 262 1200 250V420H0z' fill='%23b05a58'/%3E%3Cpath d='M0 292H1200V420H0z' fill='url(%23g)'/%3E%3Crect x='660' y='160' width='30' height='128' fill='%23a85f45'/%3E%3Crect x='676' y='160' width='14' height='128' fill='%23ffd9a3'/%3E%3Crect x='655' y='284' width='40' height='8' fill='%23e9b07c'/%3E%3Crect x='722' y='160' width='30' height='128' fill='%23a85f45'/%3E%3Crect x='738' y='160' width='14' height='128' fill='%23ffd9a3'/%3E%3Crect x='717' y='284' width='40' height='8' fill='%23e9b07c'/%3E%3Crect x='784' y='160' width='30' height='128' fill='%23a85f45'/%3E%3Crect x='800' y='160' width='14' height='128' fill='%23ffd9a3'/%3E%3Crect x='779' y='284' width='40' height='8' fill='%23e9b07c'/%3E%3Crect x='846' y='160' width='30' height='128' fill='%23a85f45'/%3E%3Crect x='862' y='160' width='14' height='128' fill='%23ffd9a3'/%3E%3Crect x='841' y='284' width='40' height='8' fill='%23e9b07c'/%3E%3Crect x='908' y='196' width='30' height='92' fill='%23a85f45'/%3E%3Crect x='924' y='196' width='14' height='92' fill='%23ffd9a3'/%3E%3Crect x='903' y='284' width='40' height='8' fill='%23e9b07c'/%3E%3Crect x='970' y='236' width='30' height='52' fill='%23a85f45'/%3E%3Crect x='986' y='236' width='14' height='52' fill='%23ffd9a3'/%3E%3Crect x='965' y='284' width='40' height='8' fill='%23e9b07c'/%3E%3Cpath d='M640 140h256v20H640z' fill='%23e9b07c'/%3E%3Cpath d='M640 150h256v10H640z' fill='%23a85f45'/%3E%3Cpath d='M632 140l136-54 60 24-6 10 78 20z' fill='%23c97a55'/%3E%3Cpath d='M768 86l60 24-6 10 78 20H780z' fill='%23ffd9a3'/%3E%3Cpath d='M903 196l10-9 12 5 14-6v10z' fill='%23ffd9a3'/%3E%3Cpath d='M965 236l14-7 22 7z' fill='%23ffd9a3'/%3E%3Crect x='620' y='290' width='410' height='12' fill='%23ffe0ae'/%3E%3Crect x='600' y='302' width='450' height='14' fill='%23a85f45'/%3E%3Cpath d='M600 316h450L900 372H380z' fill='%234f2436' opacity='.45'/%3E%3Crect x='1066' y='284' width='70' height='24' fill='%23c97a55' transform='rotate(-7 1100 296)'/%3E%3Ccircle cx='1066' cy='300' r='14' fill='%23a85f45'/%3E%3Cg fill='%233c1a2b'%3E%3Ccircle cx='560' cy='300' r='8'/%3E%3Cpath d='M550 311h20l6 46h-32z'/%3E%3Ccircle cx='592' cy='312' r='6'/%3E%3Cpath d='M584 320h16l4 36h-24z'/%3E%3C/g%3E%3Cpath d='M1140 292q10-40 4-70M1144 222q-26-10-40 8M1144 222q-10-24-34-20M1144 222q24-14 40 2M1144 222q6-24 28-24' stroke='%233c1a2b' stroke-width='6' fill='none' stroke-linecap='round'/%3E%3C/svg%3E"); }
[data-topic~="home" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%231d2c55'/%3E%3Cstop offset='0.5' stop-color='%235a5a93'/%3E%3Cstop offset='1' stop-color='%23e79a83'/%3E%3C/linearGradient%3E%3CradialGradient id='w'%3E%3Cstop stop-color='%23ffdf94'/%3E%3Cstop offset='1' stop-color='%23ffdf94' stop-opacity='0'/%3E%3C/radialGradient%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%232e4a4c'/%3E%3Cstop offset='1' stop-color='%23142528'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Ccircle cx='1050' cy='120' r='30' fill='%23fff3d2'/%3E%3Cg fill='%23fff' fill-opacity='.8'%3E%3Crect x='640' y='60' width='3' height='3'/%3E%3Crect x='720' y='110' width='3' height='3'/%3E%3Crect x='930' y='70' width='3' height='3'/%3E%3Crect x='560' y='130' width='3' height='3'/%3E%3Crect x='1140' y='90' width='3' height='3'/%3E%3C/g%3E%3Cpath d='M0 270Q180 200 380 250T760 240T1200 250V420H0z' fill='%2339406d'/%3E%3Cpath d='M0 300H1200V420H0z' fill='url(%23g)'/%3E%3Ccircle cx='812' cy='250' r='190' fill='url(%23w)' opacity='.5'/%3E%3Cpath d='M700 186h210v124H700z' fill='%23f0c7a0'/%3E%3Cpath d='M700 186h70v124h-70z' fill='%239c6a72'/%3E%3Cpath d='M770 186l70-64 70 64z' fill='%23f0c7a0'/%3E%3Cpath d='M682 194l78-82h92l-78 82z' fill='%235b2f45'/%3E%3Cpath d='M852 112l74 80-12 8-68-72z' fill='%238c4756'/%3E%3Crect x='716' y='104' width='20' height='48' fill='%237a3c4c'/%3E%3Cg fill='%23ffe08e'%3E%3Crect x='716' y='214' width='36' height='36'/%3E%3Crect x='790' y='206' width='36' height='40'/%3E%3Crect x='856' y='206' width='36' height='40'/%3E%3C/g%3E%3Cpath d='M734 214v36M716 232h36M808 206v40M790 226h36M874 206v40M856 226h36' fill='none' stroke='%235b2f45' stroke-width='3'/%3E%3Crect x='822' y='258' width='34' height='52' fill='%235b2f45'/%3E%3Ccircle cx='848' cy='284' r='3' fill='%23ffe08e'/%3E%3Cpath d='M820 310h38l60 110H700z' fill='%23c99a7d' opacity='.55'/%3E%3Crect x='1012' y='220' width='14' height='92' fill='%232a2338'/%3E%3Ccircle cx='1018' cy='186' r='52' fill='%233d6a5c'/%3E%3Ccircle cx='1036' cy='172' r='34' fill='%236ea183'/%3E%3Ccircle cx='596' cy='262' r='34' fill='%2320393c'/%3E%3Ccircle cx='640' cy='276' r='28' fill='%232b4d4b'/%3E%3Cpath d='M930 300q40-26 80 0t80 0 80 0v14H930z' fill='%233d6a5c'/%3E%3Cpath d='M560 300v24M590 300v24M620 300v24M650 300v24M552 308h108' stroke='%23e8cdb8' stroke-width='5' fill='none' stroke-linecap='round'/%3E%3C/svg%3E"); }
[data-topic~="nature" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%236fb0b8'/%3E%3Cstop offset='1' stop-color='%23fbe6b4'/%3E%3C/linearGradient%3E%3ClinearGradient id='w' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23cfe2c0'/%3E%3Cstop offset='1' stop-color='%232f6f73'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Ccircle cx='1000' cy='130' r='42' fill='%23fffbe2'/%3E%3Cpath d='M260 262L470 110 560 180 700 84 900 262z' fill='%235d8f9a'/%3E%3Cpath d='M700 84L900 262H770L720 190 734 150zM470 110l90 70-20 40-50-50z' fill='%23a9c9b4'/%3E%3Cpath d='M700 84l34 36-18 12-18-10-24 16z' fill='%23fff'/%3E%3Cpath d='M0 250Q160 200 330 244T1200 236V300H0z' fill='%233f7a72'/%3E%3Crect x='0' y='284' width='1200' height='70' fill='url(%23w)'/%3E%3Cpath d='M930 296h130M960 310h90M900 322h70M560 304h80' stroke='%23fffbe2' stroke-width='4' fill='none' stroke-linecap='round' opacity='.7'/%3E%3Cpath d='M0 330Q300 296 620 330T1200 312V420H0z' fill='%231d4a45'/%3E%3Cg transform='translate(560 290) scale(1.1)'%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H-52L-20-4H-46L-18-50H-36z' fill='%2317403d'/%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H8z' fill='%232f6a58'/%3E%3C/g%3E%3Cg transform='translate(1070 286) scale(1.35)'%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H-52L-20-4H-46L-18-50H-36z' fill='%2317403d'/%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H8z' fill='%233d7d62'/%3E%3C/g%3E%3Cg transform='translate(1140 300) scale(1)'%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H-52L-20-4H-46L-18-50H-36z' fill='%23123431'/%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H8z' fill='%232f6a58'/%3E%3C/g%3E%3Cg transform='translate(500 304) scale(0.8)'%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H-52L-20-4H-46L-18-50H-36z' fill='%23123431'/%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H8z' fill='%232a5f52'/%3E%3C/g%3E%3Cg fill='%233a231f'%3E%3Cpath d='M786 240q40-10 74 2l18-34 14-14 24 6 2 9-20 5-12 40-6 24-2 54h-9l-4-46-52-2-6 50h-9l-3-52q-14-10-14-30z'/%3E%3C/g%3E%3Cpath d='M890 196q-16-14-14-38M880 178l-16-12M900 194q10-18 24-34M912 176l16-4' stroke='%233a231f' stroke-width='5' fill='none' stroke-linecap='round'/%3E%3Cpath d='M862 240l18-34 12-10' stroke='%23c58a5c' stroke-width='4' fill='none' stroke-linecap='round'/%3E%3Cpath d='M700 420Q760 360 900 344T1200 350V420z' fill='%232f6a58'/%3E%3C/svg%3E"); }
[data-topic~="science" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%2310173f'/%3E%3Cstop offset='0.5' stop-color='%232f3f86'/%3E%3Cstop offset='1' stop-color='%23a57ab8'/%3E%3C/linearGradient%3E%3CradialGradient id='m'%3E%3Cstop stop-color='%23dfe6ff'/%3E%3Cstop offset='1' stop-color='%23dfe6ff' stop-opacity='0'/%3E%3C/radialGradient%3E%3ClinearGradient id='d' %3E%3Cstop offset='0' stop-color='%237d8bc4'/%3E%3Cstop offset='1' stop-color='%23f1f0ff'/%3E%3C/linearGradient%3E%3ClinearGradient id='b' %3E%3Cstop offset='0' stop-color='%235663a3'/%3E%3Cstop offset='1' stop-color='%23cfd2f2'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Cpath d='M543 199h3M1105 17h4M530 176h2M341 38h3M980 73h4M1133 36h2M46 197h2M855 81h2M817 50h2M304 168h4M279 43h2M30 63h2M359 52h3M662 60h2M392 186h2M804 86h2M759 116h2M318 77h2M699 87h2M712 26h3M747 88h4M666 57h4M987 190h2M136 75h2M752 113h2M1144 117h3M790 158h2M947 21h2M422 40h2M966 98h3M1094 74h4M241 160h3M625 19h4M206 63h3M1070 166h3M323 97h3M1136 33h3M668 88h2M180 170h2M653 133h2M119 30h4M85 70h3M532 126h4M318 24h2M1030 95h2M287 197h2' stroke='%23fff' stroke-width='3' fill='none' stroke-linecap='round' opacity='.85'/%3E%3Cpath d='M0 120Q500-30 1200 60V110Q560 20 0 190z' fill='%238d9be0' opacity='.16'/%3E%3Ccircle cx='1080' cy='120' r='120' fill='url(%23m)' opacity='.55'/%3E%3Ccircle cx='1080' cy='120' r='32' fill='%23fbfaff'/%3E%3Ccircle cx='1070' cy='114' r='6' fill='%23d5d7ee'/%3E%3Ccircle cx='1092' cy='130' r='8' fill='%23d5d7ee'/%3E%3Cpath d='M0 290Q220 210 460 270T900 250T1200 270V420H0z' fill='%2327306b'/%3E%3Cpath d='M300 420Q520 270 840 262T1200 330V420z' fill='%23161c47'/%3E%3Crect x='726' y='196' width='210' height='74' fill='url(%23b)'/%3E%3Crect x='718' y='188' width='226' height='12' fill='%23eceafe'/%3E%3Cpath d='M730 190a101 96 0 0 1 202 0z' fill='url(%23d)'/%3E%3Cpath d='M838 95l34 5q24 40 24 90h-44q2-54-14-95z' fill='%231a2050'/%3E%3Cpath d='M846 176l66-92 22 15-62 92z' fill='%23c9cdf0'/%3E%3Cpath d='M846 176l66-92 7 5-64 92z' fill='%236f7ab5'/%3E%3Cpath d='M908 80l32 21-5 8-32-21z' fill='%23fff'/%3E%3Crect x='816' y='224' width='32' height='46' fill='%231a2050'/%3E%3Cg fill='%23ffdf94'%3E%3Crect x='752' y='218' width='22' height='18'/%3E%3Crect x='886' y='218' width='22' height='18'/%3E%3C/g%3E%3Cg fill='%230d1233'%3E%3Ccircle cx='668' cy='262' r='8'/%3E%3Cpath d='M659 273h18l4 44h-26z'/%3E%3Cpath d='M676 280l24-18 4 5-24 20z'/%3E%3C/g%3E%3Cg transform='translate(560 350) scale(0.8)'%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H-52L-20-4H-46L-18-50H-36z' fill='%230d1233'/%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H8z' fill='%23232c63'/%3E%3C/g%3E%3Cg transform='translate(1130 350) scale(0.9)'%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H-52L-20-4H-46L-18-50H-36z' fill='%230d1233'/%3E%3Cpath d='M0-110L36-50H18L46-4H20L52 40H8z' fill='%23232c63'/%3E%3C/g%3E%3C/svg%3E"); }
[data-topic~="technology" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a86c4'/%3E%3Cstop offset='0.5' stop-color='%23bfe0ea'/%3E%3Cstop offset='1' stop-color='%23ffe7b8'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%237fb06a'/%3E%3Cstop offset='1' stop-color='%232f6650'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Ccircle cx='1060' cy='150' r='40' fill='%23fffbe0'/%3E%3Cpath d='M0 246Q240 170 520 236T1200 214V420H0z' fill='%238fb9a8'/%3E%3Cg transform='translate(610 176) scale(0.55)'%3E%3Cpath d='M-5 0h10l5 190h-20z' fill='%23c3d2e0'/%3E%3Cpath d='M1 0h4l5 190H1z' fill='%23fff'/%3E%3Cg transform='rotate(20)'%3E%3Cpath id='x' d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23fff'/%3E%3Cpath d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23dbe6f0' transform='rotate(120)'/%3E%3Cpath d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23dbe6f0' transform='rotate(240)'/%3E%3C/g%3E%3Ccircle r='9' fill='%23fff'/%3E%3C/g%3E%3Cpath d='M0 290Q300 226 640 276T1200 258V420H0z' fill='%235f9a78'/%3E%3Cg transform='translate(820 116) scale(1)'%3E%3Cpath d='M-5 0h10l5 190h-20z' fill='%23c3d2e0'/%3E%3Cpath d='M1 0h4l5 190H1z' fill='%23fff'/%3E%3Cg transform='rotate(8)'%3E%3Cpath id='x' d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23fff'/%3E%3Cpath d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23dbe6f0' transform='rotate(120)'/%3E%3Cpath d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23dbe6f0' transform='rotate(240)'/%3E%3C/g%3E%3Ccircle r='9' fill='%23fff'/%3E%3C/g%3E%3Cg transform='translate(1000 170) scale(0.72)'%3E%3Cpath d='M-5 0h10l5 190h-20z' fill='%23c3d2e0'/%3E%3Cpath d='M1 0h4l5 190H1z' fill='%23fff'/%3E%3Cg transform='rotate(48)'%3E%3Cpath id='x' d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23fff'/%3E%3Cpath d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23dbe6f0' transform='rotate(120)'/%3E%3Cpath d='M-5 0Q-12-50 0-112 8-50 5 0z' fill='%23dbe6f0' transform='rotate(240)'/%3E%3C/g%3E%3Ccircle r='9' fill='%23fff'/%3E%3C/g%3E%3Cpath d='M0 342Q360 280 700 318T1200 306V420H0z' fill='url(%23g)'/%3E%3Cpath d='M600 330l26-58h110l-14 58z' fill='%231d3f78'/%3E%3Cpath d='M692 330l20-58h24l-14 58z' fill='%235f9ad6'/%3E%3Cpath d='M613 301h117M638 330l22-58M676 330l18-58' stroke='%23a9cdf0' stroke-width='3'/%3E%3Cpath d='M650 330v20M692 330v20' stroke='%231b3350' stroke-width='6'/%3E%3Cpath d='M746 330l26-58h110l-14 58z' fill='%231d3f78'/%3E%3Cpath d='M838 330l20-58h24l-14 58z' fill='%235f9ad6'/%3E%3Cpath d='M759 301h117M784 330l22-58M822 330l18-58' stroke='%23a9cdf0' stroke-width='3'/%3E%3Cpath d='M796 330v20M838 330v20' stroke='%231b3350' stroke-width='6'/%3E%3Cpath d='M892 330l26-58h110l-14 58z' fill='%231d3f78'/%3E%3Cpath d='M984 330l20-58h24l-14 58z' fill='%235f9ad6'/%3E%3Cpath d='M905 301h117M930 330l22-58M968 330l18-58' stroke='%23a9cdf0' stroke-width='3'/%3E%3Cpath d='M942 330v20M984 330v20' stroke='%231b3350' stroke-width='6'/%3E%3Cpath d='M1038 330l26-58h110l-14 58z' fill='%231d3f78'/%3E%3Cpath d='M1130 330l20-58h24l-14 58z' fill='%235f9ad6'/%3E%3Cpath d='M1051 301h117M1076 330l22-58M1114 330l18-58' stroke='%23a9cdf0' stroke-width='3'/%3E%3Cpath d='M1088 330v20M1130 330v20' stroke='%231b3350' stroke-width='6'/%3E%3Cpath d='M560 386h560' stroke='%23d7e8b0' stroke-width='4' fill='none' stroke-linecap='round' opacity='.5'/%3E%3Cg fill='%2323384a'%3E%3Ccircle cx='548' cy='304' r='8'/%3E%3Cpath d='M538 315h20l4 46h-28z'/%3E%3C/g%3E%3Cpath d='M540 303a9 9 0 0 1 17 0z' fill='%23ffb84a'/%3E%3C/svg%3E"); }
[data-topic~="travel" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%2333406f'/%3E%3Cstop offset='0.5' stop-color='%23b86a7b'/%3E%3Cstop offset='1' stop-color='%23ffc58a'/%3E%3C/linearGradient%3E%3ClinearGradient id='v' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%235b3550'/%3E%3Cstop offset='1' stop-color='%232b1a33'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Ccircle cx='1040' cy='168' r='46' fill='%23fff0c9'/%3E%3Cpath d='M0 250L170 130 300 220 440 110 620 260 760 150 900 250 1030 170 1200 260V420H0z' fill='%237a4f78'/%3E%3Cpath d='M440 110L620 260H520L456 170zM760 150L900 250H820L770 196zM170 130L300 220H226z' fill='%23c98290'/%3E%3Cpath d='M0 300Q200 240 420 290T820 280T1200 290V420H0z' fill='%234a2f55'/%3E%3Cpath d='M380 248H1200V420H380zM452 420V300a32 32 0 0 1 64 0V420zM538 420V300a32 32 0 0 1 64 0V420zM624 420V300a32 32 0 0 1 64 0V420zM710 420V300a32 32 0 0 1 64 0V420zM796 420V300a32 32 0 0 1 64 0V420zM882 420V300a32 32 0 0 1 64 0V420zM968 420V300a32 32 0 0 1 64 0V420zM1054 420V300a32 32 0 0 1 64 0V420zM1140 420V300a32 32 0 0 1 64 0V420z' fill='url(%23v)' fill-rule='evenodd'/%3E%3Crect x='380' y='244' width='820' height='8' fill='%23e39a86'/%3E%3Cpath d='M560 200h470q46 0 66 44H560z' fill='%23f4ece4'/%3E%3Cpath d='M560 226h528l8 18H560z' fill='%23d8553f'/%3E%3Cpath d='M560 200h12v44h-12z' fill='%23a59aa6'/%3E%3Cg fill='%2333406f'%3E%3Crect x='590' y='208' width='34' height='13'/%3E%3Crect x='636' y='208' width='34' height='13'/%3E%3Crect x='682' y='208' width='34' height='13'/%3E%3Crect x='728' y='208' width='34' height='13'/%3E%3Crect x='774' y='208' width='34' height='13'/%3E%3Crect x='820' y='208' width='34' height='13'/%3E%3Crect x='866' y='208' width='34' height='13'/%3E%3Crect x='912' y='208' width='34' height='13'/%3E%3Crect x='958' y='208' width='34' height='13'/%3E%3C/g%3E%3Cpath d='M1030 208q28 2 42 18h-42z' fill='%2333406f'/%3E%3Cpath d='M380 420Q420 330 380 252L300 262Q240 330 120 420z' fill='%232b1a33'/%3E%3Cpath d='M610 268v0M700 268v0M800 268v0M900 268v0M1000 268v0' stroke='%238d5a72' stroke-width='6' fill='none' stroke-linecap='round'/%3E%3C/svg%3E"); }
[data-topic~="work" i] .lc-scene { background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 420'%3E%3Cdefs%3E%3ClinearGradient id='s' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%232d4a63'/%3E%3Cstop offset='1' stop-color='%2346647a'/%3E%3C/linearGradient%3E%3ClinearGradient id='o' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%239fd0dc'/%3E%3Cstop offset='1' stop-color='%23ffe3b0'/%3E%3C/linearGradient%3E%3ClinearGradient id='d' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23d99a62'/%3E%3Cstop offset='1' stop-color='%238a5238'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='0' y='0' width='1200' height='420' fill='url(%23s)'/%3E%3Crect x='560' y='40' width='560' height='214' fill='url(%23o)'/%3E%3Ccircle cx='1050' cy='110' r='34' fill='%23fffbe6'/%3E%3Cg fill='%237fa9b4'%3E%3Crect x='590' y='150' width='60' height='104'/%3E%3Crect x='664' y='120' width='54' height='134'/%3E%3Crect x='740' y='166' width='80' height='88'/%3E%3Crect x='842' y='110' width='52' height='144'/%3E%3Crect x='910' y='150' width='70' height='104'/%3E%3Crect x='1000' y='170' width='90' height='84'/%3E%3C/g%3E%3Cg fill='%23b8cdbd'%3E%3Crect x='632' y='150' width='18' height='104'/%3E%3Crect x='700' y='120' width='18' height='134'/%3E%3Crect x='796' y='166' width='24' height='88'/%3E%3Crect x='878' y='110' width='16' height='144'/%3E%3Crect x='956' y='150' width='24' height='104'/%3E%3Crect x='1062' y='170' width='28' height='84'/%3E%3C/g%3E%3Cpath d='M552 32h576v10H552zM552 250h576v10H552zM552 32h10v228h-10zM742 32h8v228h-8zM930 32h8v228h-8zM1118 32h10v228h-10z' fill='%23223647'/%3E%3Cpath d='M560 260L420 420H1000L1118 260z' fill='%23ffe3b0' opacity='.16'/%3E%3Crect x='500' y='296' width='620' height='14' fill='%23f3bd84'/%3E%3Crect x='500' y='310' width='620' height='16' fill='url(%23d)'/%3E%3Crect x='530' y='326' width='14' height='94' fill='%235d3527'/%3E%3Crect x='1076' y='326' width='14' height='94' fill='%235d3527'/%3E%3Cg fill='%231f2f42'%3E%3Ccircle cx='800' cy='186' r='21'/%3E%3Cpath d='M764 296q-6-76 36-80 42 4 38 80z'/%3E%3C/g%3E%3Cpath d='M776 178q6-24 30-18 18 4 16 24-22-14-46-6z' fill='%236b3a2c'/%3E%3Cpath d='M806 217q34 6 32 79h-16q2-50-16-79z' fill='%23e8734e'/%3E%3Cpath d='M826 244l36 40' stroke='%231f2f42' stroke-width='14' fill='none' stroke-linecap='round'/%3E%3Cpath d='M856 296l18-58h96l-14 58z' fill='%23dfe8ec'/%3E%3Cpath d='M870 296l16-50h72l-12 50z' fill='%238fa9b5'/%3E%3Crect x='840' y='293' width='120' height='6' fill='%23dfe8ec'/%3E%3Crect x='650' y='262' width='30' height='34' fill='%23fff6e4'/%3E%3Crect x='650' y='262' width='9' height='34' fill='%23c9b9a4'/%3E%3Cpath d='M680 270q14 2 12 12t-13 8' stroke='%23fff6e4' stroke-width='5' fill='none' stroke-linecap='round'/%3E%3Cpath d='M1000 296v-10h70v10zM1006 286v-9h60v9zM998 277v-9h66v9z' fill='%23e8734e'/%3E%3Cpath d='M998 277v-9h66v9z' fill='%23f7d58c'/%3E%3Crect x='1010' y='252' width='0' height='0' fill='%23000'/%3E%3Cpath d='M600 296V200M600 204l-34-18' stroke='%23223647' stroke-width='6' fill='none' stroke-linecap='round'/%3E%3Cpath d='M548 172l34 16-16 26-34-18z' fill='%23f7d58c'/%3E%3C/svg%3E"); }
/* lesson-scenes:end */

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

/* lesson-exam-css:begin */
/* The Exam card of a skill with lesson cards, in their colours: a strip of the topic's scene with
   the title and the clock, the two panes, the bar of numbers. Dark in both Anki themes; CFG.LOOK
   "auto" (.ie-auto) keeps the shared look, light and night. Only .ie-x is touched: the blocks
   every IELTS note type shares, and older cards, stay as they are. Written in
   docs/samples/shared/lesson/exam.css: edit it there. */
.ie-x { --ie-a: #ff6a4d; --ie-sky: linear-gradient(120deg, #451a14, #a8432f 60%, #f08a5d); }
.ie-x.ie-reading { --ie-a: #7fd1a8; --ie-sky: linear-gradient(120deg, #12302a, #2c6a57 60%, #8fc7a6); }
.ie-x:not(.ie-auto) {
  --ie-bg: #0a0a0b; --ie-card: #101012; --ie-ink: #f6f3ef; --ie-ink-2: #c1bcb6; --ie-ink-3: #a29d98;
  --ie-line: #3a3941; --ie-chip: #2a2a31; --ie-soft: #1b1b1f; --ie-accent: var(--ie-a); --ie-accent-ink: #1a0803;
  --ie-ok: #62dc99; --ie-ok-bg: #14301f; --ie-bad: #ff9a9a; --ie-bad-bg: #3a1b1d; --ie-warn: #ffce6b; --ie-warn-bg: #362a10;
  --ie-mark: #ffe27a; --ie-hl: rgba(255, 226, 122, .42); --ie-skill: var(--ie-a); --ie-skill-bg: #2a2a31;
  color-scheme: dark;
}
.ie-x.ie-reading:not(.ie-auto) {
  --ie-card: #111613; --ie-ink: #f1f4ee; --ie-ink-2: #bcc7bf; --ie-ink-3: #97a49b; --ie-line: #344039; --ie-chip: #28332c;
  --ie-soft: #1a211d; --ie-accent-ink: #06180f; --ie-ok: #8be0a4; --ie-skill-bg: #28332c;
}
.card:has(.ie-x:not(.ie-auto)) { background: #0a0a0b; }
.ie.ie-x { max-width: 1120px; padding: 0; overflow: hidden; color: var(--ie-ink); font: 17px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
.ie-x * { box-sizing: border-box; }
.ie-x button { margin: 0; box-shadow: none; }
.ie-x :focus-visible { outline: 3px solid #6aa8ff; outline-offset: 2px; }
.ie-x mark.ie-ev { color: #17171a; }
.ie-strip { position: relative; isolation: isolate; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 16px; min-height: 66px; padding: 10px clamp(16px, 2.6vw, 28px); color: #fff; background: var(--ie-sky); }
.ie-strip .lc-scene { position: absolute; inset: 0; z-index: -2; background-repeat: no-repeat; background-size: cover; background-position: 74% 34%; }
.ie-strip::after { content: ""; position: absolute; inset: 0; z-index: -1; background: linear-gradient(90deg, rgba(10, 11, 12, .86) 30%, rgba(10, 11, 12, .5)); }
.ie-strip h1 { margin: 0; font-size: 21px; line-height: 1.25; font-weight: 750; letter-spacing: -.01em; }
.ie-strip span { font-size: 15px; }
.ie-row { flex-basis: 100%; }
.ie-strip .ie-situation { width: fit-content; margin: 2px 0 6px; font-size: 16px; border-radius: 4px; transition: background .3s, box-shadow .3s; }
.ie-told:not(.ie-told-read) .ie-situation { background: color-mix(in srgb, var(--ie-a) 42%, transparent); box-shadow: 0 0 0 5px color-mix(in srgb, var(--ie-a) 42%, transparent); }
.ie-told:not(.ie-told-read) .ie-pane-right { opacity: .55; }
.ie-x .ie-pane-right { transition: opacity .3s; }
.ie-x .ie-clock { padding: 0; background: none; color: #fff; font-size: 21px; font-weight: 700; letter-spacing: 0; }
.ie-x .ie-clock.ie-amber, .ie-x .ie-clock.ie-time-up { color: #ffce6b; background: none; }
.ie-x .ie-stage { margin: 0; padding: 12px clamp(16px, 2.6vw, 28px); }
.ie-x .ie-phase { font-size: 16px; color: var(--ie-ink); }
.ie-x .ie-play { min-height: 40px; padding: 4px 16px; font-size: 15px; color: var(--ie-accent-ink); background: var(--ie-a); border: 0; }
.ie-x .ie-play.ie-on { display: none; }
.ie-x .ie-play-small { min-height: 32px; padding: 2px 12px; font-size: 14px; }
.ie-once { height: 5px; background: var(--ie-line); }
.ie-once i { display: block; width: 0; height: 100%; background: var(--ie-a); transition: width .25s linear; }
.ie-x > .ie-problem { margin: 0 clamp(16px, 2.6vw, 28px) 12px; }
.ie-x .ie-tabs { margin: 0; padding: 10px 14px; }
.ie-x .ie-tab { min-height: 42px; font-size: 15px; text-align: center; }
.ie-x .ie-split { gap: 0; border-block: 1px solid var(--ie-line); }
.ie-x .ie-pane { position: relative; height: min(640px, calc(100vh - 214px)); min-height: 340px; max-height: none; padding: 20px clamp(16px, 2.6vw, 30px) 34px; scrollbar-width: thin; scrollbar-color: var(--ie-line) transparent; }
.ie-x .ie-pane-left { flex-grow: 1.15; border-right: 1px solid var(--ie-line); }
.ie-x .ie-pane-right { background: var(--ie-soft); }
.ie-x .ie-passage { font: 18px/1.72 Charter, "Bitstream Charter", "Iowan Old Style", Georgia, "Noto Serif", serif; }
.ie-x .ie-block { gap: 14px; margin-bottom: 16px; }
.ie-x .ie-letter { color: var(--ie-ink-2); font-size: 15px; line-height: 31px; }
.ie-x .ie-group { margin-bottom: 28px; }
.ie-x .ie-group-head { font-size: 18px; font-weight: 700; }
.ie-x .ie-instr { font-size: 15px; margin-bottom: 12px; }
.ie-x .ie-wordbox, .ie-x .ie-list { background: none; padding: 10px 14px; }
.ie-x .ie-qn { display: inline-flex; align-items: center; justify-content: center; margin-right: 8px; min-width: 30px; height: 30px; font-size: 14px; border-radius: 7px; background: var(--ie-card); }
.ie-x .ie-in, .ie-x .ie-sel { min-height: 42px; padding: 2px 10px; background: var(--ie-card); border-color: var(--ie-ink-3); }
.ie-x .ie-choice { min-height: 42px; border-color: var(--ie-ink-3); background: var(--ie-card); font-size: 16px; }
.ie-x .ie-key:only-child { padding: 0; background: none; color: inherit; font-size: 15px; font-weight: 650; }
.ie-x .ie-choice.ie-picked { border-color: var(--ie-a); box-shadow: inset 0 0 0 1.5px var(--ie-a); }
.ie-x .ie-choice.ie-picked .ie-key:only-child { background: none; color: var(--ie-a); }
.ie-x .ie-bar { position: static; margin: 0; padding: 12px clamp(12px, 2.6vw, 28px); flex-wrap: wrap; border-top: 0; }
.ie-x .ie-nav { gap: 7px; }
.ie-x .ie-nav-q { min-width: 42px; height: 42px; font-size: 15px; border-radius: 9px; text-align: center; color: var(--ie-ink); }
.ie-x .ie-nav-q.ie-nav-on { color: var(--ie-ink); background: var(--ie-chip); border-color: var(--ie-ink-3); }
.ie-x .ie-nav-q.ie-nav-now { border-color: var(--ie-a); box-shadow: 0 0 0 1px var(--ie-a); }
.ie-x .ie-nav-q.ie-nav-flag { background-image: linear-gradient(#ffce6b, #ffce6b); background-size: 100% 4px; background-repeat: no-repeat; }
.ie-x .ie-nav-q.ie-nav-flag::before { content: none; }
.ie-x .ie-nav-q.ie-ok { color: var(--ie-ok); border-color: var(--ie-ok); }
.ie-x .ie-nav-q.ie-bad { color: var(--ie-bad); border-color: var(--ie-bad); }
.ie-x .ie-btn { min-height: 44px; padding: 6px 18px; font-size: 16px; border-radius: 9px; color: var(--ie-ink); background: none; border: 1.5px solid var(--ie-line); }
.ie-x .ie-btn.ie-primary { font-weight: 700; color: var(--ie-accent-ink); background: var(--ie-a); border-color: var(--ie-a); }
.ie-x > .ie-result { margin: 0; padding: 0 clamp(16px, 2.6vw, 28px) 12px; }
.ie-x .ie-foot { margin: 0; padding: 10px clamp(16px, 2.6vw, 28px) 12px; flex-wrap: wrap; font-size: 14px; }
.ie-x .ie-foot .ie-chip { padding: 0; background: none; color: inherit; font-size: 14px; font-weight: 400; letter-spacing: 0; }
.ie-x .ie-foot summary { cursor: pointer; }
/* the review: the score, then the passage or the script beside each question */
.ie-x .ie-sum { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 22px; padding: 16px clamp(16px, 2.6vw, 28px); }
.ie-x .ie-sum > div { margin: 0; font-size: 15px; color: var(--ie-ink-2); }
.ie-x .ie-sum > .ie-tocheck { font-size: 17px; color: var(--ie-ink); }
.ie-x .ie-sum > .ie-verdict { padding: 0; background: none; font-size: 30px; line-height: 1.2; color: var(--ie-ink); }
.ie-x .ie-sum > .ie-verdict.ie-none { font-size: 19px; }
.ie-x .ie-bandline { flex-basis: 100%; }
.ie-x.ie-exam.ie-back .ie-pane { height: min(640px, calc(100vh - 292px)); }
.ie-x .ie-stage ~ .ie-split .ie-pane { height: min(640px, calc(100vh - 278px)); }
.ie-narrated .ie-stage ~ .ie-split .ie-pane { height: min(640px, calc(100vh - 316px)); }
.ie-told .ie-stage .ie-play { color: var(--ie-ink); background: none; border: 1.5px solid var(--ie-line); }
.ie-x .ie-results { gap: 8px; margin: 0; }
.ie-x .ie-res { position: relative; gap: 2px 10px; padding: 10px 12px; border: 1.5px solid transparent; background: none; cursor: pointer; font-size: 16px; }
.ie-x .ie-res:hover { background: var(--ie-chip); }
.ie-x .ie-res.ie-now { border-color: var(--ie-a); background: var(--ie-card); }
.ie-x .ie-res .ie-qn { order: -2; margin-right: 0; cursor: pointer; }
.ie-x .ie-res-ask { order: -1; flex: 1 0 calc(100% - 46px); font-weight: 600; color: var(--ie-ink); }
.ie-x .ie-res-mark, .ie-x .ie-off .ie-res-key { margin-left: 40px; }
.ie-x .ie-res-opt { color: var(--ie-ink-2); }
.ie-x .ie-res-why { padding-left: 40px; font-size: 15px; }
.ie-x .ie-script { gap: 6px; margin: 0; }
.ie-x .ie-sline { padding: 7px 10px; border-radius: 9px; font-size: 17px; }
.ie-x .ie-narrator { color: var(--ie-ink-2); font-size: 15px; }
.ie-x .ie-sline.ie-now { background: var(--ie-chip); box-shadow: inset 3px 0 0 var(--ie-a); }
@media (max-width: 720px) {
  .card:has(.ie-x) { padding: 0; }
  .ie.ie-x { border-radius: 0; }
  .ie-x .ie-pane, .ie-x.ie-exam.ie-back .ie-pane, .ie-x .ie-stage ~ .ie-split .ie-pane, .ie-narrated .ie-stage ~ .ie-split .ie-pane { height: auto; min-height: 0; padding-bottom: 20px; }
  .ie-x .ie-bar { position: sticky; bottom: 0; z-index: 2; background: var(--ie-card); border-top: 1px solid var(--ie-line); }
  .ie-x .ie-nav { flex-basis: 100%; flex-wrap: nowrap; overflow-x: auto; }
  .ie-x .ie-nav-q { flex: none; }
}
.mobile .ie-x.ie-exam .ie-pane, .mobile .ie-narrated .ie-stage ~ .ie-split .ie-pane, .mobile .ie-x .ie-stage ~ .ie-split .ie-pane { height: auto; min-height: 0; }
/* lesson-exam-css:end */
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
  label dropped, in the ``examiner``'s voice.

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
#: The Speaking examiner, unless the row names another voice.
EXAMINER = "en-GB-HollieNeural"
#: Who reads the situation and the task, as the test's announcer does: nobody of the cast, so none
#: of VOICES (Edge serves two British voices, and both are in it).
NARRATOR = "en-IE-EmilyNeural"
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
    examiner: str = Field(
        EXAMINER, description="labelled: the examiner's voice, one of the provider's."
    )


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
            examiner = str(params.get("examiner") or EXAMINER)
            return [(examiner, part) for part in parts if part]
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
