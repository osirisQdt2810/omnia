# Interview Speaking

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "interview-speaking",
  "title": "Interview Speaking",
  "summary": "A speaking note type for job-interview practice, run by Memory Stages: an Ask card that is a multiple choice while an answer is weak, a hint with a box to answer in as it gets stronger, and the whole answer in that box, typed or said, once it is secure; then, on the same note, Order, Shadow and Run cards that open one after another. Add your own questions and answers, or import a deck.",
  "summaries": {
    "vi": "Note type luyện nói cho phỏng vấn xin việc, do Memory Stages dẫn dắt: thẻ Ask là câu trắc nghiệm khi câu trả lời còn yếu, thành gợi ý kèm một ô để trả lời khi bạn nhớ chắc hơn, và thành cả câu trả lời trong ô đó, gõ hoặc nói, khi đã vững; rồi, trên cùng note đó, các thẻ Order, Shadow và Run lần lượt mở. Hãy thêm câu hỏi và câu trả lời của riêng bạn, hoặc nhập một deck."
  },
  "version": "1.15.0",
  "quick_asks": [
    {
      "id": "interviewer_wants",
      "name": {
        "en": "What the interviewer wants",
        "vi": "Người phỏng vấn muốn gì"
      },
      "text": "An interviewer asks: “{{Prompt}}” (section: {{Section}}). The model answer: {{Answer}}. Notes on it: {{Back}}. In short bullets, tell me: in one sentence, what the interviewer is really checking with this question; which part of the model answer shows it best; what is missing or could worry them; and one mistake candidates often make here. Judge only what is written; do not invent experience for me. Keep it short.",
      "cards": [
        "Ask",
        "Run",
        "Mock"
      ]
    },
    {
      "id": "thirty_seconds",
      "name": {
        "en": "Say it in 30 seconds",
        "vi": "Nói gọn trong 30 giây"
      },
      "text": "The interview question is “{{Prompt}}”. The full answer: {{Answer}}. If that is empty, use this: {{Back}}. Give me a version I can say in about 30 seconds, 70 words at most, that keeps the point, the result and any number, in short spoken sentences. Use only facts from the full answer. Then say in one sentence what I left for a follow-up question.",
      "cards": [
        "Ask",
        "Run",
        "Shadow"
      ]
    },
    {
      "id": "more_natural",
      "name": {
        "en": "Make it sound spoken",
        "vi": "Nói cho tự nhiên hơn"
      },
      "text": "I say this answer aloud in an interview: {{Answer}}. If that is empty, use this: {{Back}}. Find the three places that sound written or stiff rather than spoken. For each, a bullet with the words as they are, what a native speaker would say instead in a professional talk, and why. Keep these key phrases as they are: {{KeyPhrases}}. End with one linking phrase that would help the answer flow.",
      "cards": [
        "Ask",
        "Run",
        "Shadow"
      ]
    },
    {
      "id": "follow_up",
      "name": {
        "en": "Ask me a follow-up",
        "vi": "Hỏi thêm tôi"
      },
      "text": "I am practising for an interview; ask me questions the way an interviewer does. The question was “{{Prompt}}” and I gave this answer: {{Answer}}. Follow-up questions you can start from: {{FollowUps}}. Ask me one follow-up question that digs into a claim or a decision, and nothing else. When I reply, say in one sentence each what convinced you, what was vague, and how to make it stronger without inventing facts; then ask the next one, a little harder.",
      "cards": [
        "Ask",
        "Run",
        "Mock"
      ],
      "remember": false
    }
  ],
  "changes": [
    {
      "version": "1.15.0",
      "en": [
        "Four quick asks for the Assistant's panel: press 💬 while reviewing to see what the interviewer wants, get a 30-second version, make an answer sound spoken, or be asked follow-up questions.",
        "They are yours to edit or delete in the Assistant, under Quick asks; an update never brings one back."
      ],
      "vi": [
        "Bốn câu hỏi nhanh cho bảng của Trợ lý: nhấn 💬 khi đang ôn để xem người phỏng vấn muốn gì, lấy bản nói gọn 30 giây, sửa câu trả lời cho giống lời nói hơn, hoặc để Trợ lý hỏi thêm bạn.",
        "Bạn sửa hay xóa chúng tùy ý trong Trợ lý, mục Câu hỏi nhanh; bản cập nhật không thêm lại câu đã xóa."
      ]
    },
    {
      "version": "1.14.1",
      "en": [
        "Internal rename; nothing to do."
      ],
      "vi": [
        "Đổi tên nội bộ; bạn không cần làm gì."
      ]
    },
    {
      "version": "1.14.0",
      "en": [
        "A note tagged bar::hire or bar::strong-hire shows a Hire bar or Strong-hire bar chip in the top right corner of every card, front and back; it works without Omnia too.",
        "A Mock card's back shows its rubric's levels as coloured rows, Strong hire, Hire and No hire, with the pitfalls under No hire; they are read from Cue (\"Strong hire: … Hire: … No hire: … Pitfalls: …\").",
        "💬 shows each step's hiring bar beside its title."
      ],
      "vi": [
        "Note có tag bar::hire hoặc bar::strong-hire hiện một chip Hire bar hoặc Strong-hire bar ở góc trên bên phải của mọi thẻ, cả mặt trước lẫn mặt sau; nó chạy được cả khi không có Omnia.",
        "Mặt sau thẻ Mock hiện các mức của rubric thành các hàng có màu, Strong hire, Hire và No hire, với các lỗi hay gặp nằm dưới No hire; chúng được đọc từ Cue (\"Strong hire: … Hire: … No hire: … Pitfalls: …\").",
        "💬 hiện mức tuyển dụng (hiring bar) của mỗi lượt cạnh tiêu đề của nó."
      ]
    },
    {
      "version": "1.13.0",
      "en": [
        "A long answer (its Parts, or over 40 words) is asked one part at a time on the Ask card: answer a part, press → or N (with Omnia, Enter or say “next”) to reveal it with its score, then the next; a choice now offers four short parts, not four whole answers.",
        "The back shows the answer as one text, part by part, with ▶ for each part, what you said and the key phrases you missed; the card is graded from its parts (① 100% · ② 80% → 90% · Good).",
        "A new Parts audio field holds one clip per part: Smart Notes makes it from Parts, the Ask card plays each part as it is revealed, and Shadow can play the parts one by one.",
        "Order tiles no longer start with First, Then or Finally, so the words do not give the order away. Update adds a field, so Anki asks for a full sync: choose Upload on the computer you updated."
      ],
      "vi": [
        "Câu trả lời dài (có Parts, hoặc dài hơn 40 từ) được hỏi từng phần một ở thẻ Ask: trả lời một phần, nhấn → hoặc N (với Omnia, nhấn Enter hoặc nói “next”) để xem phần đó kèm điểm, rồi tới phần sau; choice giờ đưa bốn phần ngắn, không còn bốn câu trả lời dài.",
        "Mặt sau hiện câu trả lời thành một đoạn liền, theo từng phần, có ▶ cho mỗi phần, những gì bạn đã nói và các cụm từ khóa bạn bỏ sót; thẻ được chấm theo các phần (① 100% · ② 80% → 90% · Good).",
        "Field mới Parts audio giữ mỗi phần một đoạn âm thanh: Smart Notes tạo nó từ Parts, thẻ Ask phát từng phần khi phần đó hiện ra, và Shadow phát được từng phần một.",
        "Các ô của thẻ Order không còn mở đầu bằng First, Then hay Finally, nên chữ không làm lộ thứ tự. Update thêm một field nên Anki sẽ đòi đồng bộ toàn bộ: hãy chọn Upload trên máy bạn đã cập nhật."
      ]
    },
    {
      "version": "1.12.0",
      "en": [
        "💬 shows the whole conversation, Q1 → A1 → Q2 → A2 …, every follow-up note in its step order, each step with how well you know it.",
        "▶ Practise the whole conversation: the interviewer asks each step, you answer aloud, and the end says which key phrases you missed and where you started slowly.",
        "On a Mock card, 💬 shows the scenario, its rubric to tick and its pushbacks.",
        "A note outside any thread whose FollowUps lists questions gets the 💬 too."
      ],
      "vi": [
        "💬 hiện cả cuộc hội thoại, Q1 → A1 → Q2 → A2 …, mọi note câu hỏi tiếp theo theo đúng thứ tự lượt, mỗi lượt kèm mức bạn nắm nó.",
        "▶ Luyện cả cuộc hội thoại: người phỏng vấn hỏi lần lượt từng lượt, bạn trả lời thành tiếng, và cuối cùng cho biết các cụm từ khóa bạn bỏ sót và chỗ bạn bắt đầu chậm.",
        "Ở thẻ Mock, 💬 hiện tình huống, rubric để đánh dấu và các câu vặn lại.",
        "Note không thuộc cuộc hội thoại nào nhưng có FollowUps liệt kê câu hỏi cũng có 💬."
      ]
    },
    {
      "version": "1.11.0",
      "en": [
        "Smart Notes can now make the Prompt audio and Answer audio: it reads the Prompt and the Answer aloud in an English voice of the speech provider you set up.",
        "A note gets its Shadow card once its Answer audio is made."
      ],
      "vi": [
        "Smart Notes giờ tạo được Prompt audio và Answer audio: nó đọc to Prompt và Answer bằng một giọng tiếng Anh của nhà cung cấp giọng nói bạn đã thiết lập.",
        "Một note có thẻ Shadow khi Answer audio của nó đã được tạo."
      ]
    },
    {
      "version": "1.10.0",
      "en": [
        "A new Mock card: a timed scenario with a rubric to tick and one follow-up. Add a note with MockCard filled (the time box in minutes), Prompt (the scenario), Back (the rubric, split by ||) and FollowUps.",
        "A note with MockCard makes only its Mock card; your other notes keep their cards.",
        "Update adds the MockCard field, so Anki asks for a full sync: choose Upload on the computer you updated."
      ],
      "vi": [
        "Thẻ Mock mới: một tình huống có giờ, một rubric để đánh dấu và một câu hỏi tiếp theo. Hãy thêm note có điền MockCard (số phút cho phép), Prompt (tình huống), Back (rubric, ngăn bằng ||) và FollowUps.",
        "Note có MockCard chỉ tạo thẻ Mock của nó; các note khác của bạn vẫn giữ thẻ của chúng.",
        "Update thêm field MockCard nên Anki sẽ đòi đồng bộ toàn bộ: hãy chọn Upload trên máy bạn đã cập nhật."
      ]
    },
    {
      "version": "1.9.1",
      "en": [
        "The Order and Run cards' timings (the turn-over after the last beat, the Run timer's amber and red marks) now sit in one Settings block at the top of the card's script.",
        "The Run card's back picks its follow-up from the card and its review count, so it stays the same on a redraw; a small ⓘ beside the heading shows each follow-up's chance and how often it was asked."
      ],
      "vi": [
        "Các mốc thời gian của thẻ Order và Run (lúc lật thẻ sau nhịp cuối, mốc vàng và đỏ của đồng hồ Run) giờ nằm chung trong một khối Settings ở đầu script của thẻ.",
        "Mặt sau thẻ Run chọn câu hỏi tiếp theo dựa trên thẻ và số lần ôn, nên vẫn giữ nguyên khi vẽ lại; một nút ⓘ nhỏ cạnh tiêu đề cho thấy khả năng của từng câu và số lần nó đã được hỏi."
      ]
    },
    {
      "version": "1.9.0",
      "en": [
        "An Ask card is answered in one box: a hint shows the box right inside it, and once you know the answer the box alone asks.",
        "Say your answer and Voice Answer types it into that box; there is no separate say-it-aloud panel any more.",
        "The hint no longer hides only the key phrases: it hints the whole answer in its style."
      ],
      "vi": [
        "Thẻ Ask được trả lời trong một ô: gợi ý hiện ô ngay bên trong nó, và khi bạn đã nhớ thì chỉ còn ô hỏi.",
        "Hãy nói câu trả lời và Voice Answer gõ nó vào ô đó; không còn bảng riêng bảo bạn nói to nữa.",
        "Gợi ý không còn chỉ che các cụm từ khóa: nó gợi ý cả câu trả lời theo kiểu của nó."
      ]
    },
    {
      "version": "1.8.0",
      "en": [
        "Voice Answer is set up for every card of this note type, with KeyPhrases as the key phrases; you can now tick only some cards in its settings.",
        "Its grading switch is now called Grade spoken answers, and it grades what you said on any card, a choice included: N of M key phrases."
      ],
      "vi": [
        "Voice Answer được thiết lập cho mọi thẻ của note type này, với KeyPhrases là cụm từ khóa; giờ bạn có thể chỉ tick một vài thẻ trong cài đặt của nó.",
        "Công tắc chấm điểm của nó giờ tên là Chấm câu trả lời nói, và nó chấm những gì bạn nói ở mọi thẻ, kể cả ở choice: N trên M cụm từ khóa."
      ]
    },
    {
      "version": "1.7.0",
      "en": [
        "A hinted Ask card no longer asks you to tick what you said: say the whole answer, and Voice Answer grades it from its key phrases (turn on its Grade speaking cards from coverage).",
        "A pick on a choice and the Order taps are graded by Answer Grading's Choice section: turn Answer Grading on.",
        "Order gives 10 seconds a beat before an answer counts as slow."
      ],
      "vi": [
        "Thẻ Ask có gợi ý không còn bắt bạn tick những gì đã nói: hãy nói cả câu trả lời, và Voice Answer chấm theo các cụm từ khóa (bật Chấm thẻ nói theo độ bao phủ của nó).",
        "Lựa chọn ở câu trắc nghiệm và các lần chạm ở thẻ Order do phần Chọn của Answer Grading chấm: hãy bật Answer Grading.",
        "Thẻ Order cho 10 giây mỗi ý trước khi câu trả lời bị tính là chậm."
      ]
    },
    {
      "version": "1.6.0",
      "en": [
        "One question is now one note: its Ask card, plus an Order card from the new Parts field, a Shadow card from Answer audio and a Run card from RunCues.",
        "Order opens once Ask is secure, Shadow once Order is, and Run once Shadow is.",
        "Notes you made before keep their one card each and work as before.",
        "Update adds the Parts field, so Anki asks for a full sync: choose Upload on the computer you updated."
      ],
      "vi": [
        "Một câu hỏi giờ là một note: thẻ Ask, cùng thẻ Order từ field mới Parts, thẻ Shadow từ Answer audio và thẻ Run từ RunCues.",
        "Order mở khi Ask đã vững, Shadow khi Order đã vững, và Run khi Shadow đã vững.",
        "Các note bạn tạo trước đây vẫn giữ mỗi note một thẻ và hoạt động như cũ.",
        "Update thêm field Parts nên Anki sẽ đòi đồng bộ toàn bộ: hãy chọn Upload trên máy bạn đã cập nhật."
      ]
    },
    {
      "version": "1.5.0",
      "en": [
        "The Ask card always says \"Say it out loud, then flip\"; the panel below it shows how this review asks.",
        "A wrong pick is now marked wrong, and a hint is drawn in the style Memory Stages chose."
      ],
      "vi": [
        "Thẻ Ask luôn ghi \"Say it out loud, then flip\"; khung bên dưới cho biết lượt ôn này hỏi thế nào.",
        "Chọn sai giờ được tính là sai, và gợi ý được hiện theo kiểu Memory Stages đã chọn."
      ]
    },
    {
      "version": "1.4.0",
      "en": [
        "The Order card letters its parts A, B, C until you tap them, so you can say the order aloud.",
        "The guide shows how to answer aloud."
      ],
      "vi": [
        "Thẻ Order đánh chữ A, B, C cho các phần cho tới khi bạn chạm vào, nên bạn có thể nói thứ tự thành lời.",
        "Hướng dẫn chỉ cách trả lời bằng giọng nói."
      ]
    },
    {
      "version": "1.3.0",
      "en": [
        "Voice Answer is set up for you: it knows which fields hold the answer and its key phrases. A field you already chose is kept."
      ],
      "vi": [
        "Voice Answer được thiết lập sẵn: nó biết field nào chứa câu trả lời và các cụm từ chính. Field bạn đã chọn được giữ nguyên."
      ]
    },
    {
      "version": "1.2.0",
      "en": [
        "A new Figure field: a diagram you put there shows on the back of every card, under the answer; click it to enlarge."
      ],
      "vi": [
        "Field mới Figure: sơ đồ bạn đặt vào đó hiện ở mặt sau của mọi thẻ, dưới câu trả lời; bấm vào để phóng to."
      ]
    },
    {
      "version": "1.1.0",
      "en": [
        "Every card keeps a place at the top right for Conversation View's 💬 button."
      ],
      "vi": [
        "Mọi thẻ chừa một chỗ ở góc trên bên phải cho nút 💬 của Conversation View."
      ]
    },
    {
      "version": "1.0.0",
      "en": [
        "First version you can install: Ask, Order, Shadow and Run cards."
      ],
      "vi": [
        "Phiên bản đầu tiên cài được: các thẻ Ask, Order, Shadow và Run."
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
  "memory_stage": {
    "templates": {
      "Ask": {
        "answer_field": "Answer",
        "choices_field": "Options",
        "group_field": "Section",
        "distinct_field": "Topic"
      },
      "Order": {
        "unlocks_after": "Ask"
      },
      "Shadow": {
        "unlocks_after": "Order"
      },
      "Run": {
        "unlocks_after": "Shadow"
      }
    }
  },
  "recommended": [
    {
      "card": "Ask, Order",
      "feature": "Memory Stages",
      "setting": "On (set up by Install)",
      "why": "It asks each Ask card by memory strength and opens the next card; it grades nothing itself."
    },
    {
      "card": "Ask (choice), Order",
      "feature": "Answer Grading",
      "setting": "On",
      "why": "Its Choice section grades a pick on the choice and the Order taps."
    },
    {
      "card": "Ask (hint, say)",
      "feature": "Voice Answer",
      "setting": "Grade spoken answers on",
      "why": "It grades what you said from the answer's key phrases."
    },
    {
      "card": "All cards",
      "feature": "Auto Flip",
      "setting": "Semi-auto",
      "why": "You flip the question yourself, so a choice waits for your click; the answer side is still graded for you."
    },
    {
      "card": "Shadow, Run, say",
      "feature": "Overdue Guard",
      "setting": "On",
      "why": "After a long break it lowers a grade, unless it came from a trusted answer (typed or spoken, by default)."
    },
    {
      "card": "All cards",
      "feature": "Deck options",
      "setting": "FSRS on, desired retention 0.90",
      "why": "The Ask card's format follows FSRS stability and current recall."
    }
  ],
  "settings": {
    "voice_answer": {
      "cards": {
        "*": {
          "answer_fields": "Back, Say",
          "key_phrases_field": "KeyPhrases"
        }
      }
    }
  },
  "features": {
    "thread_view": {
      "default_on": true,
      "note_type": {
        "question_field": "Prompt",
        "answer_field": "Answer",
        "fallback_field": "Back"
      }
    },
    "step_through": {
      "default_on": true,
      "note_type": {
        "parts_field": "Parts",
        "answer_field": "Answer",
        "key_phrases_field": "KeyPhrases"
      }
    }
  }
}
```

## Note type

```json note-type
{
  "name": "Interview Speaking",
  "fields": [
    "ID",
    "Format",
    "Section",
    "Topic",
    "Stage",
    "Prompt",
    "Cue",
    "Back",
    "Say",
    "Options",
    "AnswerKey",
    "ViCue",
    "KeyPhrases",
    "FollowUps",
    "StoryID",
    "Beat",
    "RunCues",
    "Source",
    "Grading",
    "Prompt audio",
    "Answer audio",
    "Answer",
    "AskCard",
    "OrderCard",
    "ShadowCard",
    "RunCard",
    "Figure",
    "Parts",
    "MockCard",
    "Parts audio"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Ask

```html front
<!-- Which notes get this card: an old one-card note marked AskCard (first copy), or a note with no
     marker that has a Prompt and an Answer (second copy). Keep the two copies the same. -->
{{#AskCard}}<template>{{AskCard}}</template>
<div class="iv">
  <div class="iv-top">
    <span class="chip">{{Section}}</span><span class="chip fmt" id="iv-fmt" data-fmt="{{Format}}">{{Format}}</span>{{#Stage}}<span class="chip stage">stage {{Stage}}</span>{{/Stage}}
    {{#Beat}}<span class="chip beat">beat {{Beat}}{{#StoryID}} · {{StoryID}}{{/StoryID}}</span>{{/Beat}}
    <span class="iv-spacer"></span><span id="iv-verify" class="chip verify hidden">verify</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span>
  </div>

  {{#Beat}}<div class="iv-seq hidden" id="iv-seq" data-beat="{{Beat}}"></div>{{/Beat}}

  <div class="focus" id="iv-prompt">{{Prompt}}</div>
  {{#Prompt audio}}<div class="audio-row">{{Prompt audio}}<span>interviewer</span></div>{{/Prompt audio}}

  {{#ViCue}}<div class="label">The idea, in Vietnamese</div><div class="focus vi">{{ViCue}}</div>{{/ViCue}}

  {{#Cue}}
  <div class="row"><button class="btn" id="iv-cue-btn" type="button">cue</button><span id="iv-cue" class="cue">{{Cue}}</span></div>
  {{/Cue}}

  <div class="ivs hidden" id="iv-step" data-omnia-step="1"></div>

  <div class="foot"><span id="iv-how">Say it out loud, then flip.</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-tags" class="hidden">{{Tags}}</div>
{{#Parts}}<div id="iv-raw-parts" class="hidden">{{Parts}}</div>{{/Parts}}{{#Parts audio}}<div id="iv-parts-audio" class="hidden">{{Parts audio}}</div>{{/Parts audio}}
{{/AskCard}}{{^AskCard}}{{^OrderCard}}{{^ShadowCard}}{{^RunCard}}{{^MockCard}}{{#Prompt}}{{#Answer}}
<div class="iv">
  <div class="iv-top">
    <span class="chip">{{Section}}</span><span class="chip fmt" id="iv-fmt" data-fmt="{{Format}}">{{Format}}</span>{{#Stage}}<span class="chip stage">stage {{Stage}}</span>{{/Stage}}
    {{#Beat}}<span class="chip beat">beat {{Beat}}{{#StoryID}} · {{StoryID}}{{/StoryID}}</span>{{/Beat}}
    <span class="iv-spacer"></span><span id="iv-verify" class="chip verify hidden">verify</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span>
  </div>

  {{#Beat}}<div class="iv-seq hidden" id="iv-seq" data-beat="{{Beat}}"></div>{{/Beat}}

  <div class="focus" id="iv-prompt">{{Prompt}}</div>
  {{#Prompt audio}}<div class="audio-row">{{Prompt audio}}<span>interviewer</span></div>{{/Prompt audio}}

  {{#ViCue}}<div class="label">The idea, in Vietnamese</div><div class="focus vi">{{ViCue}}</div>{{/ViCue}}

  {{#Cue}}
  <div class="row"><button class="btn" id="iv-cue-btn" type="button">cue</button><span id="iv-cue" class="cue">{{Cue}}</span></div>
  {{/Cue}}

  <div class="ivs hidden" id="iv-step" data-omnia-step="1"></div>

  <div class="foot"><span id="iv-how">Say it out loud, then flip.</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-tags" class="hidden">{{Tags}}</div>
{{#Parts}}<div id="iv-raw-parts" class="hidden">{{Parts}}</div>{{/Parts}}{{#Parts audio}}<div id="iv-parts-audio" class="hidden">{{Parts audio}}</div>{{/Parts audio}}
{{/Answer}}{{/Prompt}}{{/MockCard}}{{/RunCard}}{{/ShadowCard}}{{/OrderCard}}{{/AskCard}}
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){
  var NAMES={speak:'speak',beat:'one part',chain:'drill-down',finish:'finish it',followup:'follow-up',pressure:'pressure',len:'length',upgrade:'upgrade',number:'number',redflag:'red flag',vi_en:'VI → EN',steps:'steps',cloze:'key phrase',think:'think aloud',pron:'pronunciation',pick:'pick the better',mc:'concept check',rqpick:'your question',typed:'fill the gap'};
  var f=document.getElementById('iv-fmt'),fmt=f.getAttribute('data-fmt');if(NAMES[fmt])f.textContent=NAMES[fmt];
  var p=document.getElementById('iv-prompt');p.innerHTML=p.innerHTML.replace(/_{3,}|\{\{c\d+::[^}]*\}\}/g,'<span class="blank">&nbsp;</span>');   // a few prompts hold an Anki cloze (c1::…) as the gap
  var b=document.getElementById('iv-cue-btn'),c=document.getElementById('iv-cue');if(b&&c)IV.toggle(b,c,'showCue','cue: on','cue: off');
  if(/\bverify\b/.test(document.getElementById('iv-tags').textContent))document.getElementById('iv-verify').classList.remove('hidden');
  // what to do (Memory Stages' panel below says how this showing asks)
  (function(){var el=document.getElementById('iv-how'),f=document.getElementById('iv-fmt');if(!el||!f)return;
    el.textContent=f.getAttribute('data-fmt')==='pron'?'Say the term, then a sentence that uses it. Then flip.':'Say it out loud, then flip.';})();
})();
(function(){var s=document.getElementById('iv-seq');if(!s)return;var m=/^\s*(\d+)\s*\/\s*(\d+)\s*$/.exec(s.getAttribute('data-beat')||'');if(!m)return;var n=+m[1],t=+m[2];if(t<2||n<1||n>t)return;
  for(var i=1;i<=t;i++){var d=document.createElement('span');d.className='dot'+(i<n?' done':i===n?' now':'');s.appendChild(d);}
  var l=document.createElement('span');l.className=n<t?'more':'end';l.textContent=n<t?'part '+n+' of '+t+' · more follows ▸':'part '+n+' of '+t+' · last part ■';s.appendChild(l);s.classList.remove('hidden');})();
</script>
<script>
/* Step-through: a long answer asked one part at a time, on this front. It applies to a note
   whose Parts holds two parts or more (with Omnia, also an Answer over 40 words, in groups of
   sentences), unless its Format asks a gap or a pick.
   Without Omnia: say a part aloud, then → / N / Next part › reveals it (and plays its clip from
   Parts audio) and asks the next; the dots show where you are, Show all reveals every part, and
   Enter turns the card over as always.
   With Omnia (it hands this page window.omniaStep and an "omnia-step" event): each part is asked
   as Memory Stages asks the card (pick it, a cue, a box), Voice Answer hears it ("next" or "done"
   ends it), each part is scored as it is revealed, Enter asks the next part, and after the last
   one the card's score shows; then Enter turns the card over. */
(function () {
  var box = document.getElementById("iv-step");
  if (!box) return;
  var WHOLE = ["cloze", "number", "typed", "pick", "mc", "rqpick", "pron"];
  var live = typeof pycmd === "function";
  function raw(id) { var n = document.getElementById(id); return n ? n.textContent : ""; }
  function plain(s) { return String(s || "").replace(/\s+/g, " ").trim(); }
  var fmtNode = document.getElementById("iv-fmt");
  var fmt = String(fmtNode && fmtNode.getAttribute("data-fmt") || "").trim().toLowerCase();
  if (WHOLE.indexOf(fmt) >= 0) return;
  /* The front never holds the answer itself: its parts come from Parts, or from Omnia (which
     also cuts an Answer over 40 words into groups of sentences). */
  var texts = raw("iv-raw-parts").split("||").map(plain).filter(Boolean);

  var clipBox = document.getElementById("iv-parts-audio");
  var clips = clipBox ? clipBox.querySelectorAll("audio") : [];
  var reduced = false;
  try { reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); } catch (e) {}
  /* English without Omnia; Omnia hands its own words (in its language). */
  var W = {
    part_of: "Part {n} of {total}", next: "Next part ›", show_all: "Show all",
    flip: "Show the whole answer", say: "Say part {n} aloud, then press → or N.",
    how: "Answer each part, then press → or N for the next.",
    say_voice: "", type: "", type_here: "", pick: "", cue: "Cue", heard: "",
    scoring: "", done: "Every part is revealed. Flip the card to see the whole answer."
  };
  function word(key, n) {
    return String(W[key] || "").replace("{n}", n).replace("{total}", S.parts.length);
  }
  var S = {
    parts: texts.map(function (t) { return {text: t, form: "say"}; }),
    k: 0, done: [], heard: [], took: [], typed: [], data: null, finished: false,
    started: Date.now(), lastEnter: 0
  };

  function el(parent, tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
  }
  function badge(k) { return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")"; }

  /* ---- drawing -------------------------------------------------------------------------- */
  var head, dots, countNode, list, actions, nextBtn, allBtn, finalNode, rows = [];
  function build() {
    S.built = true;
    box.textContent = "";
    rows = [];
    head = el(box, "div", "ivs-head");
    dots = el(head, "div", "ivs-dots");
    S.parts.forEach(function () { el(dots, "span", "ivs-dot"); });
    countNode = el(head, "span", "ivs-count");
    allBtn = el(head, "button", "btn ivs-all", W.show_all);
    allBtn.type = "button";
    allBtn.addEventListener("click", function () { showAll(); });
    list = el(box, "ol", "ivs-list");
    S.parts.forEach(function (p, k) {
      var row = el(list, "li", "ivs-part is-todo");
      row.setAttribute("data-k", String(k));
      el(row, "span", "ivs-badge", String(k + 1));
      var body = el(row, "div", "ivs-body");
      var ask = el(body, "div", "ivs-ask");
      var model = el(body, "div", "ivs-model");
      rows.push({row: row, body: body, ask: ask, model: model});
    });
    actions = el(box, "div", "ivs-actions");
    nextBtn = el(actions, "button", "btn primary ivs-next", W.next);
    nextBtn.type = "button";
    nextBtn.addEventListener("click", function () { next(); });
    el(actions, "span", "muted ivs-keys", "→ / N");
    finalNode = el(box, "div", "ivs-final hidden");
    box.classList.remove("hidden");
    var how = document.getElementById("iv-how");
    if (how) how.textContent = W.how;
    paint();
  }

  function paint() {
    var n = S.parts.length;
    for (var k = 0; k < n; k++) {
      var r = rows[k], state = S.done[k] ? "is-done" : k === S.k && !S.finished ? "is-now" : "is-todo";
      r.row.className = "ivs-part " + state;
      dots.children[k].className = "ivs-dot" + (S.done[k] ? " done" : k === S.k && !S.finished ? " now" : "");
    }
    countNode.textContent = S.finished ? "" : word("part_of", S.k + 1);
    allBtn.classList.toggle("hidden", S.finished);
    nextBtn.textContent = S.finished ? W.flip : W.next;
    nextBtn.classList.toggle("hidden", S.finished && !live);
    if (!S.finished) askPart(S.k);
    else if (S.data) expect(-1, {kind: "text", until: S.data.until || []});
  }

  /* What part k asks: said (and heard), picked, cued, or typed. */
  function askPart(k) {
    var r = rows[k], p = S.parts[k], o = S.data;
    if (r.asked) return;
    r.asked = true;
    r.ask.textContent = "";
    S.started = Date.now();
    if (!o) { el(r.ask, "div", "ivs-hint", word("say", k + 1)); return; }
    if (p.form === "choice" && p.options) {
      el(r.ask, "div", "ivs-hint", word("pick", k + 1));
      var opts = el(r.ask, "div", "ivs-opts");
      p.options.forEach(function (text, i) {
        var b = el(opts, "button", "ivs-opt");
        b.type = "button";
        el(b, "span", "ivs-letter", String.fromCharCode(65 + i));
        el(b, "span", "ivs-opt-text", text);
        b.addEventListener("click", function () { pick(k, i); });
      });
      expect(k, {kind: "choice", options: p.options});
      return;
    }
    if (p.form === "cue" && p.cue) {
      var cue = el(r.ask, "div", "ivs-cue");
      el(cue, "span", "ivs-cue-label", W.cue);
      el(cue, "span", "ivs-cue-text", p.cue);
    }
    if (p.form === "cue" || p.form === "type") {
      el(r.ask, "div", "ivs-hint", word("type", k + 1));
      var input = el(r.ask, "textarea", "ivs-input");
      input.setAttribute("rows", "3");
      input.setAttribute("placeholder", W.type_here || "");
      input.addEventListener("keydown", function (e) {
        if (e.key === "Enter" && !e.shiftKey) { if (e.preventDefault) e.preventDefault(); enter(); }
        if (e.stopPropagation) e.stopPropagation();
      });
      input.addEventListener("input", function () { S.typed[k] = true; });
      r.input = input;
      if (input.focus) { try { input.focus(); } catch (e) {} }
    } else {
      el(r.ask, "div", "ivs-hint", word(o.voice ? "say_voice" : "say", k + 1));
    }
    r.heard = el(r.ask, "div", "ivs-heard hidden");
    expect(k, {kind: "text", until: o.until || []});
  }

  /* Omnia's Voice Answer: what this part expects to be answered with (one at a time). */
  function expect(k, data) {
    var o = S.data;
    if (!o || !o.voice || !live) return;
    data.card_id = o.card_id;
    try { pycmd("omnia:" + JSON.stringify({plugin: "voice_input", op: "expect", data: data})); } catch (e) {}
  }

  /* ---- answering ----------------------------------------------------------------------- */
  function pick(k, i) {
    if (k !== S.k || S.done[k]) return;
    var r = rows[k], p = S.parts[k];
    r.ask.querySelectorAll(".ivs-opt").forEach(function (b, at) {
      b.disabled = true;
      if (at === i) b.classList.add("picked");
    });
    settle(k, {kind: "choice", option: i}, p.options[i]);
  }
  function heard(k, text, latency) {
    var r = rows[k];
    S.heard[k] = plain((S.heard[k] || "") + " " + text);
    if (S.took[k] === undefined && latency !== undefined) S.took[k] = latency;
    if (r.input && !S.typed[k]) r.input.value = S.heard[k];
    if (r.heard && S.heard[k]) {
      r.heard.textContent = (W.heard ? W.heard + " " : "") + "“" + S.heard[k] + "”";
      r.heard.classList.remove("hidden");
    }
  }
  /* What part k was given, as Omnia scores it. */
  function given(k) {
    var p = S.parts[k], r = rows[k], said = plain(S.heard[k]);
    if (p.form === "choice") return {kind: "skipped"};
    var typed = r.input ? plain(r.input.value) : "";
    if (typed && (S.typed[k] || !said)) return {kind: "typed", text: typed};
    if (said) return {kind: "said", text: said, latency_s: S.took[k]};
    if (r.input) return {kind: "skipped"};
    return {kind: "self"};  /* said without the microphone: the learner's own, not scored */
  }
  function next() {
    if (S.finished) { flip(); return; }
    var g = given(S.k);
    settle(S.k, g, g.text);
  }
  function enter() {
    if (!S.built) return;
    var now = Date.now();
    if (now - S.lastEnter < 350) return;  /* Enter can arrive twice: the page's, and Omnia's */
    S.lastEnter = now;
    next();
  }
  function flip() {
    if (live) { try { pycmd("ans"); } catch (e) {} }
  }

  /* Reveal part k with its clip, report it, and ask the next one. */
  function settle(k, report, label) {
    if (S.done[k] || S.finished) return;
    S.done[k] = true;
    var r = rows[k], p = S.parts[k];
    r.ask.textContent = "";
    r.model.textContent = "";
    var line = el(r.model, "div", "ivs-line");
    r.mark = el(line, "span", "ivs-mark");
    el(line, "span", "ivs-text", p.text);
    if (clips[k]) {
      var play = el(line, "button", "ivs-play", "▶");
      play.type = "button";
      play.setAttribute("aria-label", "play part " + (k + 1));
      play.addEventListener("click", function () { playClip(k); });
    }
    if (label) el(r.model, "div", "ivs-said", "“" + label + "”");
    if (S.data && S.data.graded) r.score = el(line, "span", "ivs-score pending", W.scoring || "…");
    r.row.classList.add("is-in");
    playClip(k);
    S.k = k + 1;
    S.finished = S.k >= S.parts.length;
    paint();
    if (S.finished) finishedLine();
    if (S.data) send(k, report);
  }
  function showAll() {
    if (S.finished) return;
    var from = S.k;
    for (var k = from; k < S.parts.length; k++) {
      S.done[k] = true;
      rows[k].ask.textContent = "";
      el(rows[k].model, "div", "ivs-line").appendChild(document.createTextNode(S.parts[k].text));
    }
    S.finished = true;
    paint();
    finishedLine();
    if (S.data && live) {
      try { pycmd("omnia:" + JSON.stringify({plugin: "step_through", op: "finish", data: {}}), apply); } catch (e) {}
    }
  }
  function finishedLine() {
    finalNode.textContent = W.done;
    finalNode.classList.remove("hidden");
  }

  var playing = null;
  function playClip(k) {
    var clip = clips[k];
    if (!clip || !clip.play) return;
    try {
      if (playing && playing !== clip && playing.pause) playing.pause();
      playing = clip;
      clip.currentTime = 0;
      var started = clip.play();
      if (started && started.catch) started.catch(function () {});
    } catch (e) {}
  }

  /* ---- Omnia: scores ------------------------------------------------------------------- */
  function send(k, report) {
    if (!live) return;
    report.card_id = S.data.card_id;
    report.k = k;
    try { pycmd("omnia:" + JSON.stringify({plugin: "step_through", op: "part", data: report}), apply); } catch (e) {}
  }
  function apply(reply) {
    if (!reply || !reply.ok || !box.isConnected) return;
    var part = reply.part;
    if (part && rows[part.k]) {
      var r = rows[part.k];
      if (r.mark) { r.mark.textContent = part.symbol || ""; r.mark.className = "ivs-mark " + (part.mark || ""); }
      if (r.score) { r.score.className = "ivs-score " + (part.mark || ""); countUp(r.score, part.score, part.percent); }
    }
    if (reply.final) {
      finalNode.textContent = reply.final.words;
      finalNode.className = "ivs-final scored";
    }
  }
  function countUp(node, score, percent) {
    if (score === null || score === undefined || reduced || !window.requestAnimationFrame) {
      node.textContent = percent;
      return;
    }
    var t0 = Date.now(), end = Math.round(score * 100);
    (function tick() {
      var share = Math.min(1, (Date.now() - t0) / 150);
      node.textContent = Math.round(end * share) + "%";
      if (share < 1) window.requestAnimationFrame(tick); else node.textContent = percent;
    })();
  }

  /* ---- Omnia hands this page its parts ------------------------------------------------- */
  function take(o) {
    if (!o || o.side !== "question" || !box.isConnected) return;
    var card = window.omniaCard && window.omniaCard.card_id;
    if (card !== undefined && card !== null && String(o.card_id) !== String(card)) return;
    if (S.k > 0 || S.done.length) return;  /* already walking: keep what is on screen */
    var parts = (o.parts || []).filter(function (p) { return p && p.text; });
    if (parts.length < 2) return;
    S.data = o;
    Object.keys(o.labels || {}).forEach(function (key) { if (o.labels[key]) W[key] = o.labels[key]; });
    S.parts = parts;
    build();
  }

  window.ivStep = {
    enter: enter,
    next: next,
    key: function (e) {
      if (!S.built || !box.isConnected || e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target && e.target.tagName;
      if (t === "INPUT" || t === "TEXTAREA") return;
      if (e.key === "ArrowRight" || e.key === "n" || e.key === "N") {
        if (e.preventDefault) e.preventDefault();
        next();
      }
    },
    omnia: take,
    voice: function (d) {
      if (!S.built || !box.isConnected || !S.data) return;
      if (d.card_id !== undefined && String(d.card_id) !== String(S.data.card_id)) return;
      if (S.finished) { if (d.understood) flip(); return; }  /* "next" once more: the back */
      var k = S.k, p = S.parts[k];
      if (p.form === "choice") {
        if (d.understood && d.index !== null && d.index !== undefined) pick(k, d.index);
        else if (d.dont_know) settle(k, {kind: "skipped"});
        return;
      }
      if (d.partial) { if (d.answer) heard(k, d.answer, d.latency_s); return; }
      if (!d.understood) return;
      if (d.dont_know && !plain(S.heard[k])) { settle(k, {kind: "skipped"}); return; }
      if (d.answer && !d.dont_know) heard(k, d.answer, d.latency_s);
      var g = given(k);
      settle(k, g, g.text);
    }
  };
  if (!window.ivStepListening) {
    window.ivStepListening = true;
    document.addEventListener("keydown", function (e) { if (window.ivStep) window.ivStep.key(e); });
    document.addEventListener("omnia-step", function (ev) { if (window.ivStep) window.ivStep.omnia(ev.detail || {}); });
  }
  window.ivVoice = function (d) { if (window.ivStep) window.ivStep.voice(d); };
  if (!window.ivVoiceListening) {
    window.ivVoiceListening = true;
    document.addEventListener("omnia-voice", function (ev) { if (window.ivVoice) window.ivVoice(ev.detail || {}); });
  }
  if (texts.length >= 2) build();
  if (window.omniaStep && window.omniaCard) take(window.omniaStep);
})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>

```

```html back
<div class="iv">
  <div class="iv-top">
    <span class="chip">{{Section}}</span><span class="chip fmt" id="iv-fmt" data-fmt="{{Format}}">{{Format}}</span>
    {{#Beat}}<span class="chip beat">beat {{Beat}}{{#StoryID}} · {{StoryID}}{{/StoryID}}</span>{{/Beat}}
    <span class="iv-spacer"></span><span id="iv-verify" class="chip verify hidden">verify</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span>
  </div>

  {{#Beat}}<div class="iv-seq hidden" id="iv-seq" data-beat="{{Beat}}"></div>{{/Beat}}

  <div class="sec"><b>Q</b> · <span id="iv-prompt">{{Prompt}}</span></div>
  {{#ViCue}}<div class="sec" style="color:var(--iv-vi)">{{ViCue}}</div>{{/ViCue}}

  {{#Answer}}<div class="label" id="iv-say-label">Say</div><div class="focus answer" id="iv-answer">{{Answer}}</div>{{/Answer}}
  <div class="ivs-back hidden" id="iv-step-back" data-omnia-step="1"><div class="ivs-label hidden" id="ivs-label"></div><div class="focus answer ivs-flow" id="ivs-flow"></div></div>
  {{#Figure}}<div class="iv-figure" onclick="this.classList.toggle('zoom')">{{Figure}}</div>{{/Figure}}
  {{#Back}}<div id="iv-notes-box"><div class="label" id="iv-notes-label">Why / notes</div><div class="why" id="iv-notes">{{Back}}</div></div>{{/Back}}
  {{#Answer audio}}<div class="audio-row">{{Answer audio}}<span>model answer · shadow it once</span></div>{{/Answer audio}}
  <details class="ivs-said-box hidden" id="ivs-said"><summary>What you said</summary><ol class="ivs-said-list"></ol></details>

  {{#KeyPhrases}}<div class="label" id="iv-keys-label">Key phrases</div><div class="keys" id="iv-keys"></div>{{/KeyPhrases}}

  {{#FollowUps}}
  <div class="row"><button class="btn" id="iv-fu-btn" type="button">follow-ups</button></div>
  <ul class="fu" id="iv-fu"></ul>
  {{/FollowUps}}
  {{#Source}}<details class="ivs-source hidden" id="ivs-source"><summary>Source</summary><div class="ivs-source-text">{{Source}}</div></details>{{/Source}}

  <div class="foot"><span>{{Topic}}</span><span class="src">{{Source}} · {{ID}}</span></div>
</div>
<div id="iv-tags" class="hidden">{{Tags}}</div>
<div id="iv-raw-answer" class="hidden">{{Answer}}</div><div id="iv-raw-keys" class="hidden">{{KeyPhrases}}</div><div id="iv-raw-fu" class="hidden">{{FollowUps}}</div>
{{#Parts}}<div id="iv-raw-parts" class="hidden">{{Parts}}</div>{{/Parts}}{{#Parts audio}}<div id="iv-parts-audio" class="hidden">{{Parts audio}}</div>{{/Parts audio}}
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){
  var NAMES={speak:'speak',beat:'one part',chain:'drill-down',finish:'finish it',followup:'follow-up',pressure:'pressure',len:'length',upgrade:'upgrade',number:'number',redflag:'red flag',vi_en:'VI → EN',steps:'steps',cloze:'key phrase',think:'think aloud',pron:'pronunciation',pick:'pick the better',mc:'concept check',rqpick:'your question',typed:'fill the gap'};
  var f=document.getElementById('iv-fmt'),fmt=f.getAttribute('data-fmt');if(NAMES[fmt])f.textContent=NAMES[fmt];
  var norm=function(s){return (s||'').replace(/\s+/g,' ').trim();};
  var ans=norm(document.getElementById('iv-raw-answer').textContent);
  // the blank, filled with the missing phrase (key phrase / number / fill the gap); else a plain blank
  var p=document.getElementById('iv-prompt'),gap=/^(cloze|number|typed)$/.test(fmt)&&ans;
  p.innerHTML=p.innerHTML.replace(/_{3,}|\{\{c\d+::[^}]*\}\}/g,gap?'<b>'+ans.replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</b>':'<span class="blank">&nbsp;</span>');
  // Back says the same as Answer on most cards: show it once
  var box=document.getElementById('iv-notes-box'),notes=document.getElementById('iv-notes');
  var bt=norm(notes&&notes.textContent);   // also when Back only adds a short leading label ("Say it in English: …")
  if(box){if(ans&&(bt===ans||bt.replace(/^[^:]{1,30}:\s*/,'')===ans))box.classList.add('hidden');
    else document.getElementById('iv-notes-label').textContent=!ans?'Model answer':/^(pick|mc|rqpick)$/.test(fmt)?'Why':/^(cloze|number|typed)$/.test(fmt)?'The whole sentence':'Notes';}
  var k=document.getElementById('iv-keys');if(k){IV.split(document.getElementById('iv-raw-keys').textContent).forEach(function(x){var s=document.createElement('span');s.className='key';s.textContent=x;k.appendChild(s);});}
  var fu=document.getElementById('iv-fu'),fb=document.getElementById('iv-fu-btn');
  if(fu){IV.split(document.getElementById('iv-raw-fu').textContent).forEach(function(x){var li=document.createElement('li');li.textContent=x;fu.appendChild(li);});IV.toggle(fb,fu,'showFu','follow-ups: shown','follow-ups: hidden');}
  if(/\bverify\b/.test(document.getElementById('iv-tags').textContent))document.getElementById('iv-verify').classList.remove('hidden');
})();
(function(){var s=document.getElementById('iv-seq');if(!s)return;var m=/^\s*(\d+)\s*\/\s*(\d+)\s*$/.exec(s.getAttribute('data-beat')||'');if(!m)return;var n=+m[1],t=+m[2];if(t<2||n<1||n>t)return;
  for(var i=1;i<=t;i++){var d=document.createElement('span');d.className='dot'+(i<n?' done':i===n?' now':'');s.appendChild(d);}
  var l=document.createElement('span');l.className=n<t?'more':'end';l.textContent=n<t?'part '+n+' of '+t+' · more follows ▸':'part '+n+' of '+t+' · last part ■';s.appendChild(l);s.classList.remove('hidden');})();
</script>
<script>
/* Step-through, the back of a long answer: the model answer as one flowing text with its
   connectors, part by part (①, and ▶ for each part's clip from Parts audio), its key phrases
   softly marked; then what they check, the follow-ups and the source. With Omnia (it hands this
   page window.omniaStep and an "omnia-step" event) each part gets its mark (✓ ◐ ✗) and its key
   phrases said or missed, the card's score shows on top, and "What you said" lists each part. */
(function () {
  var box = document.getElementById("iv-step-back");
  if (!box) return;
  var WHOLE = ["cloze", "number", "typed", "pick", "mc", "rqpick", "pron"];
  function raw(id) { var n = document.getElementById(id); return n ? n.textContent : ""; }
  function plain(s) { return String(s || "").replace(/\s+/g, " ").trim(); }
  function words(s) { return s.split(/\s+/).filter(Boolean).length; }
  function count(group) { return group.reduce(function (n, s) { return n + words(s); }, 0); }
  function sentences(text) {
    var out = [], stop = /[.!?]+["'”’)\]]*(?=\s|$)/g, m, at = 0;
    while ((m = stop.exec(text))) { out.push(text.slice(at, m.index + m[0].length).trim()); at = m.index + m[0].length; }
    out.push(text.slice(at).trim());
    return out.filter(Boolean);
  }
  function chunks(answer) {
    if (words(answer) <= 40) return [];
    var groups = [[]];
    sentences(answer).forEach(function (s) {
      if (count(groups[groups.length - 1]) >= 25) groups.push([]);
      groups[groups.length - 1].push(s);
    });
    if (groups.length > 1 && count(groups[groups.length - 1]) < 10) {
      var last = groups.pop();
      groups[groups.length - 1] = groups[groups.length - 1].concat(last);
    }
    return groups.filter(function (g) { return g.length; }).map(function (g) { return g.join(" "); });
  }
  var fmtNode = document.getElementById("iv-fmt");
  var fmt = String(fmtNode && fmtNode.getAttribute("data-fmt") || "").trim().toLowerCase();
  if (WHOLE.indexOf(fmt) >= 0) return;
  var texts = raw("iv-raw-parts").split("||").map(plain).filter(Boolean);
  if (texts.length < 2) texts = chunks(plain(raw("iv-raw-answer")));
  if (texts.length < 2) return;
  var keys = raw("iv-raw-keys").split("||").map(plain).filter(Boolean);
  var clipBox = document.getElementById("iv-parts-audio");
  var clips = clipBox ? clipBox.querySelectorAll("audio") : [];

  function el(parent, tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
  }
  function hide(id) { var n = document.getElementById(id); if (n) n.classList.add("hidden"); }
  function badge(k) { return k < 20 ? String.fromCharCode(0x2460 + k) : "(" + (k + 1) + ")"; }
  /* ``text`` with each phrase marked where it first appears in it (case aside). */
  function marked(parent, text, phrases) {
    var rest = text;
    while (rest) {
      var lower = rest.toLowerCase(), at = -1, hit = null;
      phrases.forEach(function (p) {
        var i = p.phrase ? lower.indexOf(p.phrase.toLowerCase()) : -1;
        if (i >= 0 && (at < 0 || i < at)) { at = i; hit = p; }
      });
      if (!hit) { parent.appendChild(document.createTextNode(rest)); return; }
      if (at > 0) parent.appendChild(document.createTextNode(rest.slice(0, at)));
      var m = el(parent, "mark", "ivs-key" + (hit.cls ? " " + hit.cls : ""), rest.slice(at, at + hit.phrase.length));
      if (hit.title) m.setAttribute("title", hit.title);
      rest = rest.slice(at + hit.phrase.length);
    }
  }
  var playing = null;
  function playClip(k) {
    var clip = clips[k];
    if (!clip || !clip.play) return;
    try {
      if (playing && playing !== clip && playing.pause) playing.pause();
      playing = clip;
      clip.currentTime = 0;
      var started = clip.play();
      if (started && started.catch) started.catch(function () {});
    } catch (e) {}
  }

  var flow = document.getElementById("ivs-flow"), label = document.getElementById("ivs-label");
  function draw(parts) {
    flow.textContent = "";
    parts.forEach(function (p, k) {
      var seg = el(flow, "span", "ivs-seg" + (p.mark ? " " + p.mark : ""));
      seg.setAttribute("data-k", String(k));
      el(seg, "span", "ivs-num", badge(k));
      if (p.symbol) el(seg, "span", "ivs-mark " + p.mark, p.symbol);
      var phrases = p.phrases ? p.phrases.map(function (x) {
        return {phrase: x.phrase, cls: x.said ? "said" : "missed", title: x.said ? W.said_phrase : W.missed_phrase};
      }) : keys.map(function (x) { return {phrase: x, cls: ""}; });
      marked(el(seg, "span", "ivs-seg-text"), p.text, phrases);
      if (clips[k]) {
        var play = el(seg, "button", "ivs-play", "▶");
        play.type = "button";
        play.setAttribute("aria-label", "play part " + (k + 1));
        play.addEventListener("click", function () { playClip(k); });
      }
      flow.appendChild(document.createTextNode(" "));
    });
  }
  var W = {said_phrase: "said", missed_phrase: "missed", you_said: "What you said",
           skipped: "(skipped)", not_scored: "(not scored)", checking: "They're checking…"};

  hide("iv-say-label");
  hide("iv-answer");
  box.classList.remove("hidden");
  draw(texts.map(function (t) { return {text: t}; }));
  var keyLabel = document.getElementById("iv-keys-label");
  if (keyLabel) keyLabel.textContent = W.checking;
  var source = document.getElementById("ivs-source");
  if (source) source.classList.remove("hidden");
  /* Follow-ups: how many, and each opens the conversation (Omnia's 💬) when it is on the card. */
  var fuBtn = document.getElementById("iv-fu-btn"), fu = document.getElementById("iv-fu");
  if (fuBtn && fu) {
    var n = fu.children.length;
    fuBtn.setAttribute("data-count", String(n));
    fu.children.forEach ? fu.children.forEach(link) : Array.prototype.forEach.call(fu.children, link);
  }
  function link(li) {
    li.classList.add("ivs-fu");
    li.addEventListener("click", function () {
      var open = document.querySelector(".omnia-tv__button");
      if (open && open.click) open.click();
    });
  }

  /* Omnia: how each part scored, what was said, and the card's score. */
  function take(o) {
    if (!o || o.side !== "answer" || !box.isConnected) return;
    var card = window.omniaCard && window.omniaCard.card_id;
    if (card !== undefined && card !== null && String(o.card_id) !== String(card)) return;
    var parts = (o.parts || []).filter(function (p) { return p && p.text; });
    if (parts.length < 2) return;
    Object.keys(o.labels || {}).forEach(function (key) { if (o.labels[key]) W[key] = o.labels[key]; });
    draw(parts);
    if (keyLabel) keyLabel.textContent = W.checking;
    if (o.final && o.final.words) {
      label.textContent = o.final.words;
      label.classList.remove("hidden");
    }
    var said = document.getElementById("ivs-said");
    if (said && o.graded) {
      said.querySelector("summary").textContent = W.you_said;
      var list = said.querySelector("ol");
      list.textContent = "";
      parts.forEach(function (p, k) {
        var li = el(list, "li", "ivs-said-item " + (p.mark || ""));
        el(li, "span", "ivs-num", badge(k));
        var what = p.heard ? "“" + p.heard + "”" : p.score === null ? W.not_scored : W.skipped;
        el(li, "span", p.heard ? "ivs-said-text" : "ivs-said-text muted", what);
        if (p.percent && p.score !== null) el(li, "span", "ivs-score " + (p.mark || ""), p.percent);
      });
      said.classList.remove("hidden");
    }
  }
  window.ivStepBack = {omnia: take};
  if (!window.ivStepBackListening) {
    window.ivStepBackListening = true;
    document.addEventListener("omnia-step", function (ev) { if (window.ivStepBack) window.ivStepBack.omnia(ev.detail || {}); });
  }
  if (window.omniaStep && window.omniaStep.side === "answer") take(window.omniaStep);
})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>

```

### Order

```html front
<!-- Which notes get this card: an old one-card note marked OrderCard (first copy), or a note with no
     marker that has a Prompt and Parts (second copy). Keep the two copies the same. -->
{{#OrderCard}}<template>{{OrderCard}}</template>
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">order the beats</span><span class="chip stage">stage 1</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="focus">{{Prompt}}</div>
  <div class="audio-row">{{#Prompt audio}}{{Prompt audio}}{{/Prompt audio}}<span>tap the beats in the order you would say them · or say their letters in order</span></div>
  <div class="opts" id="iv-opts"></div>
  <div class="row"><button class="btn" id="iv-reset" type="button">reset</button><span class="muted" id="iv-msg"></span></div>
  <div class="foot"><span>Then tell the answer once from the ordered beats.</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-raw-opts" class="hidden">{{#OrderCard}}{{Options}}{{/OrderCard}}{{^OrderCard}}{{#Parts}}{{Parts}}{{/Parts}}{{/OrderCard}}</div>
{{/OrderCard}}{{^AskCard}}{{^OrderCard}}{{^ShadowCard}}{{^RunCard}}{{^MockCard}}{{#Prompt}}{{#Parts}}
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">order the beats</span><span class="chip stage">stage 1</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="focus">{{Prompt}}</div>
  <div class="audio-row">{{#Prompt audio}}{{Prompt audio}}{{/Prompt audio}}<span>tap the beats in the order you would say them · or say their letters in order</span></div>
  <div class="opts" id="iv-opts"></div>
  <div class="row"><button class="btn" id="iv-reset" type="button">reset</button><span class="muted" id="iv-msg"></span></div>
  <div class="foot"><span>Then tell the answer once from the ordered beats.</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-raw-opts" class="hidden">{{#OrderCard}}{{Options}}{{/OrderCard}}{{^OrderCard}}{{#Parts}}{{Parts}}{{/Parts}}{{/OrderCard}}</div>
{{/Parts}}{{/Prompt}}{{/MockCard}}{{/RunCard}}{{/ShadowCard}}{{/OrderCard}}{{/AskCard}}
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        FLIP_AFTER_ORDER_MS: 1000   // the card turns over this long after the last beat (or "I don't know")
    };
    /* ===== end of settings ===== */
</script>
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){
  var beats=IV.split(document.getElementById('iv-raw-opts').textContent);          // stored in correct order
  // A beat that opens with a word saying where it goes ("First,", "Finally,") would give the order
  // away: its tile shows it without that word. A connector that says why ("Without it,") stays.
  var SEQ=/^(?:first(?:ly)?|second(?:ly)?|third(?:ly)?|next|then|also|in addition|moreover|finally|lastly)\s*,\s*/i;
  function bare(t){var s=t.replace(SEQ,'');return !s||s===t?t:s.charAt(0).toUpperCase()+s.slice(1);}
  var shown=beats.map(bare);
  var order=beats.map(function(_,i){return i;});IV.shuffle(order);
  var box=document.getElementById('iv-opts'),msg=document.getElementById('iv-msg'),seq=[],done=false,gaveUp=false,t0=Date.now();
  // Omnia grades the card from the taps (its answer events; Answer Grading's Choice section):
  // beats in place / beats, and how long it took
  function report(inPlace,total){try{if(typeof pycmd!=='function')return;var m=window.omniaCard,c='omnia:answer:quiz:'+inPlace+':'+total+':'+(Date.now()-t0);
    if(m&&m.card_id)c+=':'+m.card_id;pycmd(c);}catch(e){}}
  // A beat not tapped yet shows its letter (what is said aloud); a tapped one, its place; after
  // "I don't know", every beat its right place.
  function render(){box.innerHTML='';order.forEach(function(idx,pos){var b=document.createElement('button');b.type='button';b.className='opt';var p=seq.indexOf(idx);
    var mark=gaveUp?idx+1:p>=0?p+1:String.fromCharCode(65+pos);
    b.innerHTML='<span class="n">'+mark+'</span><span></span>';b.lastChild.textContent=shown[idx];
    if(!gaveUp&&p>=0)b.classList.add(p===idx?'ok':'bad');
    b.onclick=function(){tap(idx);};
    box.appendChild(b);});}
  function tap(idx){if(done||seq.indexOf(idx)>=0)return;seq.push(idx);render();if(seq.length===beats.length){done=true;var inPlace=seq.filter(function(v,i){return v===i;}).length;msg.textContent=inPlace===beats.length?'perfect order':'see the right order on the back';window.__ivSeq=seq;report(inPlace,beats.length);setTimeout(IV.showAnswer,CFG.FLIP_AFTER_ORDER_MS);}}
  document.getElementById('iv-reset').onclick=function(){if(done)return;seq=[];msg.textContent='';render();};render();
  // Said aloud (Omnia's Voice Answer): the letters in order ("B, A, C") tap the beats, as taps
  // would; "I don't know" shows the right order. One listener per page, aimed at this card.
  if(typeof pycmd==='function'){var mv=window.omniaCard,card=mv&&mv.card_id,decl={kind:'order',options:order.map(function(i){return shown[i];})};if(card)decl.card_id=card;
    try{pycmd('omnia:'+JSON.stringify({plugin:'voice_input',op:'expect',data:decl}));}catch(e){}
    window.ivVoice=function(d){if(done||!box.isConnected||!d.understood)return;
      if(card&&d.card_id!==undefined&&String(d.card_id)!==String(card))return;  // another card's answer
      if(d.dont_know){done=true;gaveUp=true;render();msg.textContent='see the right order on the back';report(0,beats.length);setTimeout(IV.showAnswer,CFG.FLIP_AFTER_ORDER_MS);return;}
      seq=[];d.sequence.forEach(function(pos){tap(order[pos]);});};
    if(!window.ivVoiceListening){window.ivVoiceListening=true;document.addEventListener('omnia-voice',function(ev){if(window.ivVoice)window.ivVoice(ev.detail||{});});}}
})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>

```

```html back
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">order the beats</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Q</b> · {{Prompt}}</div>
  <div class="label">Correct order</div>
  <ol class="cues" id="iv-cues"></ol>
  {{#Figure}}<div class="iv-figure" onclick="this.classList.toggle('zoom')">{{Figure}}</div>{{/Figure}}
  {{#Back}}<div class="why">{{Back}}</div>{{/Back}}
  <div class="audio-row">{{#Answer audio}}{{Answer audio}}{{/Answer audio}}<span>hear the beats in order, then say the answer once</span></div>
  <div class="foot"><span>Again = wrong order · Good = right order · Easy = right, and you told it fluently</span><span class="src">{{Source}} · {{ID}}</span></div>
</div>
<div id="iv-raw-opts" class="hidden">{{#OrderCard}}{{Options}}{{/OrderCard}}{{^OrderCard}}{{#Parts}}{{Parts}}{{/Parts}}{{/OrderCard}}</div>
<script>
(function(){var ol=document.getElementById('iv-cues');document.getElementById('iv-raw-opts').textContent.split('||').map(function(x){return x.trim();}).filter(Boolean).forEach(function(x){var li=document.createElement('li');li.textContent=x;ol.appendChild(li);});window.__ivSeq=null;})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>

```

### Shadow

```html front
<!-- Which notes get this card: an old one-card note marked ShadowCard (first copy), or a note with no
     marker that has a Prompt and Answer audio (second copy). Keep the two copies the same. -->
{{#ShadowCard}}<template>{{ShadowCard}}</template>
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">shadow</span><span class="chip stage">stage 1</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Context</b> · {{Prompt}}</div>

  <div class="label">Listen, then repeat with the same rhythm</div>
  <div class="focus answer"><span id="iv-mask" class="shadow-mask">{{#ShadowCard}}{{Back}}{{/ShadowCard}}{{^ShadowCard}}{{Answer}}{{/ShadowCard}}</span></div>
  <div class="audio-row">{{#Answer audio}}{{Answer audio}}{{/Answer audio}}<span>plays automatically · tap to replay</span></div>
  <div class="ivs-shadow hidden" id="iv-shadow-parts"></div>

  <div class="row"><button class="btn" id="iv-text-btn" type="button">text</button><span class="muted">keep the text hidden until you can repeat it from sound alone</span></div>
  <div class="foot"><span>Flip when you have said it twice.</span><span class="src">{{ID}}</span></div>
</div>
{{#Parts audio}}<div id="iv-parts-audio" class="hidden">{{Parts audio}}</div>{{/Parts audio}}
{{/ShadowCard}}{{^AskCard}}{{^OrderCard}}{{^ShadowCard}}{{^RunCard}}{{^MockCard}}{{#Prompt}}{{#Answer audio}}
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">shadow</span><span class="chip stage">stage 1</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Context</b> · {{Prompt}}</div>

  <div class="label">Listen, then repeat with the same rhythm</div>
  <div class="focus answer"><span id="iv-mask" class="shadow-mask">{{#ShadowCard}}{{Back}}{{/ShadowCard}}{{^ShadowCard}}{{Answer}}{{/ShadowCard}}</span></div>
  <div class="audio-row">{{#Answer audio}}{{Answer audio}}{{/Answer audio}}<span>plays automatically · tap to replay</span></div>
  <div class="ivs-shadow hidden" id="iv-shadow-parts"></div>

  <div class="row"><button class="btn" id="iv-text-btn" type="button">text</button><span class="muted">keep the text hidden until you can repeat it from sound alone</span></div>
  <div class="foot"><span>Flip when you have said it twice.</span><span class="src">{{ID}}</span></div>
</div>
{{#Parts audio}}<div id="iv-parts-audio" class="hidden">{{Parts audio}}</div>{{/Parts audio}}
{{/Answer audio}}{{/Prompt}}{{/MockCard}}{{/RunCard}}{{/ShadowCard}}{{/OrderCard}}{{/AskCard}}
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){var m=document.getElementById('iv-mask'),b=document.getElementById('iv-text-btn');var on=IV.get('shadowText',false);
function paint(){m.classList.toggle('reveal',on);b.classList.toggle('on',on);b.textContent=on?'text: shown':'text: hidden';}
b.onclick=function(){on=!on;IV.set('shadowText',on);paint();};paint();})();
/* Part by part: with Parts audio (one clip per part), a ▶ for each part, to shadow one at a time
   (Answer audio still plays the whole answer first). → or N plays the next part. */
(function(){
  var row=document.getElementById('iv-shadow-parts'),box=document.getElementById('iv-parts-audio');if(!row||!box)return;
  var clips=box.querySelectorAll('audio');if(clips.length<2)return;
  var at=-1,playing=null,chips=[];
  function play(k){var clip=clips[k];if(!clip||!clip.play)return;at=k;
    chips.forEach(function(c,i){c.classList.toggle('on',i===k);});
    try{if(playing&&playing!==clip&&playing.pause)playing.pause();playing=clip;clip.currentTime=0;var p=clip.play();if(p&&p.catch)p.catch(function(){});}catch(e){}}
  var label=document.createElement('span');label.className='ivs-shadow-label';label.textContent='part by part';row.appendChild(label);
  for(var k=0;k<clips.length;k++){(function(k){var c=document.createElement('button');c.type='button';c.className='ivs-chip';
    c.textContent=(k<20?String.fromCharCode(0x2460+k):'('+(k+1)+')')+' ▶';c.setAttribute('aria-label','play part '+(k+1));
    c.addEventListener('click',function(){play(k);});row.appendChild(c);chips.push(c);})(k);}
  row.classList.remove('hidden');
  window.ivShadowNext=function(e){if(!row.isConnected||e.ctrlKey||e.metaKey||e.altKey)return;
    if(e.key==='ArrowRight'||e.key==='n'||e.key==='N'){if(e.preventDefault)e.preventDefault();play((at+1)%clips.length);}};
  if(!window.ivShadowListening){window.ivShadowListening=true;document.addEventListener('keydown',function(e){if(window.ivShadowNext)window.ivShadowNext(e);});}
})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>

```

```html back
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">shadow</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Context</b> · {{Prompt}}</div>
  <div class="label">Text</div>
  <div class="focus answer">{{#ShadowCard}}{{Back}}{{/ShadowCard}}{{^ShadowCard}}{{Answer}}{{/ShadowCard}}</div>
  <div class="audio-row">{{#Answer audio}}{{Answer audio}}{{/Answer audio}}<span>once more, slightly faster: match the stress</span></div>
  {{#KeyPhrases}}<div class="keys" id="iv-keys"></div>{{/KeyPhrases}}
  {{#Figure}}<div class="iv-figure" onclick="this.classList.toggle('zoom')">{{Figure}}</div>{{/Figure}}
  <div class="foot"><span>Again = could not repeat · Good = repeated with the right stress · Easy = from sound alone</span><span class="src">{{Source}} · {{ID}}</span></div>
</div>
<div id="iv-raw-keys" class="hidden">{{KeyPhrases}}</div>
<script>
(function(){var k=document.getElementById('iv-keys');if(k){document.getElementById('iv-raw-keys').textContent.split('||').map(function(x){return x.trim();}).filter(Boolean).forEach(function(x){var s=document.createElement('span');s.className='key';s.textContent=x;k.appendChild(s);});}})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>

```

### Run

```html front
<!-- Which notes get this card: an old one-card note marked RunCard (first copy), or a note with no
     marker that has a Prompt and RunCues (second copy). Keep the two copies the same. -->
{{#RunCard}}<template>{{RunCard}}</template>
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">full run</span><span class="chip stage">stage 3</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="iv-spacer"></span><span class="timer" id="iv-timer">0:00</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>

  <div class="focus">{{Prompt}}</div>
  <div class="audio-row">{{#Prompt audio}}{{Prompt audio}}{{/Prompt audio}}<span>interviewer</span></div>

  <div class="label">Beat cues only — tell the whole answer</div>
  <ol class="cues" id="iv-cues"></ol>

  <div class="row"><button class="btn" id="iv-cues-btn" type="button">cues</button><span class="muted">aim 60–120 s · amber at 90 s</span></div>
  <div class="foot"><span>{{Cue}}</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-raw-cues" class="hidden">{{RunCues}}</div>
{{/RunCard}}{{^AskCard}}{{^OrderCard}}{{^ShadowCard}}{{^RunCard}}{{^MockCard}}{{#Prompt}}{{#RunCues}}
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">full run</span><span class="chip stage">stage 3</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="iv-spacer"></span><span class="timer" id="iv-timer">0:00</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>

  <div class="focus">{{Prompt}}</div>
  <div class="audio-row">{{#Prompt audio}}{{Prompt audio}}{{/Prompt audio}}<span>interviewer</span></div>

  <div class="label">Beat cues only — tell the whole answer</div>
  <ol class="cues" id="iv-cues"></ol>

  <div class="row"><button class="btn" id="iv-cues-btn" type="button">cues</button><span class="muted">aim 60–120 s · amber at 90 s</span></div>
  <div class="foot"><span>{{Cue}}</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-raw-cues" class="hidden">{{RunCues}}</div>
{{/RunCues}}{{/Prompt}}{{/MockCard}}{{/RunCard}}{{/ShadowCard}}{{/OrderCard}}{{/AskCard}}
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        AMBER_AT_SECONDS: 90,  // the timer turns amber at this many seconds
        RED_AT_SECONDS: 120,   // ... and red at this many
        TIMER_TICK_MS: 500     // how often the timer redraws
    };
    /* ===== end of settings ===== */
</script>
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){
  var ol=document.getElementById('iv-cues');IV.split(document.getElementById('iv-raw-cues').textContent).forEach(function(x){var li=document.createElement('li');li.textContent=x;ol.appendChild(li);});
  IV.toggle(document.getElementById('iv-cues-btn'),ol,'showRunCues','cues: shown','cues: hidden (harder)');
  var t0=Date.now(),el=document.getElementById('iv-timer'),amber=CFG.AMBER_AT_SECONDS,red=CFG.RED_AT_SECONDS;
  if(window.__ivTimer)clearInterval(window.__ivTimer);
  window.__ivTimer=setInterval(function(){var s=Math.floor((Date.now()-t0)/1000);el.textContent=Math.floor(s/60)+':'+('0'+s%60).slice(-2);el.className='timer'+(s>=red?' red':s>=amber?' amber':'');},CFG.TIMER_TICK_MS);
})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>

```

```html back
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">full run</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="iv-spacer"></span><span class="timer" id="iv-timer">done</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Q</b> · {{Prompt}}</div>

  <div class="label">Did you hit every beat?</div>
  <ol class="cues" id="iv-cues"></ol>

  {{#KeyPhrases}}<div class="label">Numbers you must have said</div><div class="keys" id="iv-keys"></div>{{/KeyPhrases}}
  {{#Figure}}<div class="iv-figure" onclick="this.classList.toggle('zoom')">{{Figure}}</div>{{/Figure}}
  {{#FollowUps}}<div class="label" id="iv-fu-label">Now answer one follow-up aloud</div><ul class="fu" id="iv-fu"></ul>{{/FollowUps}}

  <div class="foot"><span>Grade: Again = missed a beat · Hard = all beats, over 2 min · Good = all beats in time · Easy = fluent and under 90 s</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-raw-cues" class="hidden">{{RunCues}}</div><div id="iv-raw-keys" class="hidden">{{KeyPhrases}}</div><div id="iv-raw-fu" class="hidden">{{FollowUps}}</div>
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){
  if(window.__ivTimer)clearInterval(window.__ivTimer);
  var ol=document.getElementById('iv-cues');IV.split(document.getElementById('iv-raw-cues').textContent).forEach(function(x){var li=document.createElement('li');li.textContent=x;ol.appendChild(li);});
  var k=document.getElementById('iv-keys');if(k)IV.split(document.getElementById('iv-raw-keys').textContent).forEach(function(x){var s=document.createElement('span');s.className='key';s.textContent=x;k.appendChild(s);});
  var fu=document.getElementById('iv-fu');if(fu){var arr=IV.split(document.getElementById('iv-raw-fu').textContent);if(arr.length){var pick=followUp(arr);var li=document.createElement('li');li.textContent=arr[pick.at];fu.appendChild(li);oddsTip(document.getElementById('iv-fu-label'),pick.odds);}}
  // One follow-up per review, each as likely as the others, drawn from the card and its review
  // count, so a redraw agrees and the earlier reviews' picks can be counted (as AnkiVocabulary's chip).
  function followUp(arr){var m=window.omniaCard||{},reps=typeof m.reps==='number'?m.reps:Math.floor(Date.now()/864e5)%50;
    var seed=String(m.card_id||(document.querySelector('.src')||{}).textContent||'')+'|fu',shown=arr.map(function(){return 0;}),at=0;
    function hash(t){var h=2166136261>>>0;for(var i=0;i<t.length;i++){h^=t.charCodeAt(i);h=Math.imul(h,16777619)>>>0;}return h;}
    function rng(a){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;}
    for(var r=0;r<=reps;r++){at=Math.floor(rng(hash(seed+'|'+r))*arr.length);if(r<reps)shown[at]++;}
    return {at:at,odds:arr.map(function(x,i){return {word:x,p:1/arr.length,shown:shown[i],drawn:i===at};})};}
  // A small ⓘ after the heading: hover, or tap, lists every follow-up with its chance this review,
  // how many earlier reviews asked it, and ▸ on this one.
  function oddsTip(host,odds){if(!host)return;var b=document.createElement('span'),tip=document.createElement('span');
    function cell(p,c,t){var e=document.createElement('span');e.className=c;e.textContent=t;p.appendChild(e);}
    b.className='oddsI';b.setAttribute('role','button');b.setAttribute('tabindex','0');b.setAttribute('aria-label','chance of each follow-up');cell(b,'oddsMark','ⓘ');
    tip.className='oddsTip';cell(tip,'oddsHead','chance of each follow-up (this review)');
    odds.forEach(function(o,n){var d=o.drawn?' drawn':'';cell(tip,'oddsN'+d,(o.drawn?'▸ ':'')+(n+1)+'.');cell(tip,'oddsW'+d,o.word);cell(tip,'oddsP'+d,Math.round(o.p*100)+'%');cell(tip,'oddsS'+d,'· shown '+o.shown+'×');});
    b.appendChild(tip);b.addEventListener('click',function(e){if(e&&e.stopPropagation)e.stopPropagation();b.classList.toggle('open');});host.appendChild(b);}
})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>

```

### Mock

```html front
<!-- Which notes get this card: a note that fills MockCard (the time box in minutes; anything
     that is not a number means the default below). Such a note makes this card only. -->
{{#MockCard}}<template>{{MockCard}}</template>
<div class="iv mock">
  <div class="iv-top"><span class="chip mock-chip">mock</span><span class="chip">{{Section}}</span><span class="iv-spacer"></span><span class="mock-clock" id="mock-clock"><svg class="mock-ring" viewBox="0 0 36 36" aria-hidden="true"><circle class="mock-ring-track" cx="18" cy="18" r="15.5"></circle><circle class="mock-ring-value" id="mock-ring" cx="18" cy="18" r="15.5"></circle></svg><span class="mock-time" id="mock-time">0:00</span></span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>

  <div class="label">The scenario</div>
  <div class="focus" id="mock-brief">{{Prompt}}</div>
  {{#Prompt audio}}<div class="audio-row">{{Prompt audio}}<span>interviewer</span></div>{{/Prompt audio}}

  <div class="foot"><span>Talk it through, then flip.</span><span class="src">{{ID}}</span></div>
</div>
<div id="mock-minutes" class="hidden">{{MockCard}}</div>
{{/MockCard}}
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        DEFAULT_MINUTES: 5,   // the time box when MockCard is not a number
        AMBER_AT: 0.8,        // the clock turns amber at this share of the time box (red at the end)
        TICK_MS: 500          // how often the clock redraws
    };
    /* ===== end of settings ===== */
</script>
<script>
(function(){
  var box=document.getElementById('mock-minutes');if(!box)return;
  var minutes=parseFloat((box.textContent||'').replace(',','.'));
  var total=Math.round((minutes>0&&minutes<=180?minutes:CFG.DEFAULT_MINUTES)*60);
  var ring=document.getElementById('mock-ring'),time=document.getElementById('mock-time'),clock=document.getElementById('mock-clock');
  var length=2*Math.PI*15.5,t0=Date.now();
  ring.style.strokeDasharray=length.toFixed(2);
  function mmss(s){return Math.floor(s/60)+':'+('0'+s%60).slice(-2);}
  function draw(){var s=Math.floor((Date.now()-t0)/1000),share=Math.min(1,s/total);
    time.textContent=s<=total?mmss(total-s):'+'+mmss(s-total);
    ring.style.strokeDashoffset=(length*share).toFixed(2);
    clock.className='mock-clock'+(share>=1?' red':share>=CFG.AMBER_AT?' amber':'');}
  if(window.__mockTimer)clearInterval(window.__mockTimer);
  draw();window.__mockTimer=setInterval(draw,CFG.TICK_MS);
})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>


```

```html back
{{#MockCard}}
<div class="iv mock">
  <div class="iv-top"><span class="chip mock-chip">mock</span><span class="chip">{{Section}}</span><span class="iv-spacer"></span><span class="mock-clock done">done</span><span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Scenario</b> · {{Prompt}}</div>

  {{#Back}}<div class="label" id="mock-rubric-label">Rubric · <span id="mock-score"></span></div><ul class="mock-rubric" id="mock-rubric"></ul>{{/Back}}
  <div class="mock-levels hidden" id="mock-levels"><div class="label">Hiring bar</div></div>
  {{#Figure}}<div class="iv-figure" onclick="this.classList.toggle('zoom')">{{Figure}}</div>{{/Figure}}
  {{#FollowUps}}<div class="label">Now answer one follow-up aloud</div><ul class="fu" id="mock-fu"></ul>
  <div class="row"><button class="btn" id="mock-more-btn" type="button">more follow-ups</button></div><ul class="fu hidden" id="mock-more"></ul>{{/FollowUps}}

  <div class="foot"><span>Again = most of the rubric missed · Hard = about half · Good = most, in time · Easy = all, in time</span><span class="src">{{ID}}</span></div>
</div>
<div id="mock-raw-rubric" class="hidden">{{Back}}</div><div id="mock-raw-fu" class="hidden">{{FollowUps}}</div><div id="mock-raw-cue" class="hidden">{{Cue}}</div>
{{/MockCard}}
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){
  if(window.__mockTimer)clearInterval(window.__mockTimer);
  // The rubric's hiring levels as coloured rows: Strong hire, Hire, No hire (its pitfalls under
  // it). They are written as one text, "… Strong hire: … Hire: … No hire: … Pitfalls: a; b", in
  // Cue, else in a Figure without a picture, else as rubric items that start so. What comes before
  // the first level, and after the last level's first sentence, is shown as a note.
  var LEVEL=/\b(strong[\s-]hire|no[\s-]hire|hire|pitfalls?)\s*:/gi,ROWS=['strong','hire','no'];
  var NAMES={strong:'Strong hire',hire:'Hire',no:'No hire'};
  function norm(t){return (t||'').replace(/\s+/g,' ').trim();}
  function kind(w){w=w.toLowerCase().replace(/[\s-]+/,' ');return w==='strong hire'?'strong':w==='no hire'?'no':w==='hire'?'hire':'pitfalls';}
  function levels(text){text=norm(text);var marks=[],m,kinds={};LEVEL.lastIndex=0;
    while((m=LEVEL.exec(text))){marks.push({kind:kind(m[1]),at:m.index,end:m.index+m[0].length});}
    marks.forEach(function(k){if(k.kind!=='pitfalls')kinds[k.kind]=1;});
    if(Object.keys(kinds).length<2)return null;
    var bar={before:text.slice(0,marks[0].at).trim(),rows:[],pitfalls:[],after:''};
    marks.forEach(function(k,i){var seg=text.slice(k.end,i+1<marks.length?marks[i+1].at:text.length).trim();
      if(k.kind==='pitfalls'){seg=seg.replace(/[\s.;,]+$/,'');bar.pitfalls=bar.pitfalls.concat(seg.split(seg.indexOf(';')>=0?/\s*;\s*/:/\s*,\s*/).filter(Boolean));}
      else if(seg)bar.rows.push({kind:k.kind,text:seg});});
    if(!bar.rows.length)return null;
    var last=bar.rows[bar.rows.length-1],s=/^(.*?[.!?])\s+([A-Z].*)$/.exec(last.text);   // a closing tip after the last level
    if(s){last.text=s[1];bar.after=s[2];}
    bar.rows.sort(function(a,b){return ROWS.indexOf(a.kind)-ROWS.indexOf(b.kind);});
    return bar;}
  function isLevel(item){LEVEL.lastIndex=0;var m=LEVEL.exec(item);return !!m&&m.index===0;}
  var items=IV.split((document.getElementById('mock-raw-rubric')||{}).textContent),fig=document.querySelector('.iv-figure');
  var figText=fig&&!fig.querySelector('img')?norm(fig.textContent):'';
  var fromBack=levels(items.filter(isLevel).join(' '));
  if(fromBack)items=items.filter(function(x){return !isLevel(x);});
  var bar=levels((document.getElementById('mock-raw-cue')||{}).textContent)||levels(figText)||fromBack;
  var host=document.getElementById('mock-levels');
  function add(parent,tag,cls,text){var n=document.createElement(tag);n.className=cls;if(text)n.textContent=text;parent.appendChild(n);return n;}
  if(bar&&host){
    if(bar.before)add(host,'div','mock-note',bar.before);
    var rows=add(host,'div','mock-level-list',''),home=null;
    bar.rows.forEach(function(r,n){var row=add(rows,'div','mock-level '+r.kind,'');row.style.animationDelay=(n*70)+'ms';
      add(row,'span','mock-level-name',NAMES[r.kind]);add(row,'span','mock-level-text',r.text);if(r.kind==='no'||!home)home=row;});
    if(bar.pitfalls.length){var pit=add(home,'div','mock-pitfalls','');add(pit,'span','mock-pitfalls-name','Pitfalls');
      var ul=add(pit,'ul','mock-pitfall-list','');bar.pitfalls.forEach(function(x){add(ul,'li','',x);});}
    if(bar.after)add(host,'div','mock-note',bar.after);
    host.classList.remove('hidden');
    // a Figure that only repeated these words (no picture) is not shown twice
    if(figText&&bar.rows.length&&figText.indexOf(bar.rows[0].text)>=0)fig.classList.add('hidden');}
  // The rubric: tap what you covered; the count is for you (nothing is graded from it).
  var list=document.getElementById('mock-rubric');
  if(list&&!items.length){list.classList.add('hidden');document.getElementById('mock-rubric-label').classList.add('hidden');list=null;}
  if(list){var hit=0,score=document.getElementById('mock-score');
    function say(){score.textContent=hit+' of '+items.length+' hit';}
    items.forEach(function(text){var li=document.createElement('li');li.className='mock-item';li.setAttribute('role','checkbox');li.setAttribute('aria-checked','false');li.tabIndex=0;li.textContent=text;
      function flip(){var on=!li.classList.contains('on');li.classList.toggle('on',on);li.setAttribute('aria-checked',on?'true':'false');hit+=on?1:-1;say();}
      li.onclick=flip;li.onkeydown=function(e){if(e&&(e.key===' '||e.key==='Enter')){if(e.preventDefault)e.preventDefault();flip();}};list.appendChild(li);});
    say();}
  // One follow-up per review, drawn from the card and its review count (a redraw agrees); the
  // others behind "more follow-ups".
  var fu=document.getElementById('mock-fu');if(!fu)return;
  var arr=IV.split(document.getElementById('mock-raw-fu').textContent);if(!arr.length)return;
  var m=window.omniaCard||{},reps=typeof m.reps==='number'?m.reps:Math.floor(Date.now()/864e5)%50;
  var seed=String(m.card_id||(document.querySelector('.src')||{}).textContent||'')+'|mock|'+reps,h=2166136261>>>0;
  for(var i=0;i<seed.length;i++){h^=seed.charCodeAt(i);h=Math.imul(h,16777619)>>>0;}
  var at=h%arr.length,first=document.createElement('li');first.textContent=arr[at];fu.appendChild(first);
  var more=document.getElementById('mock-more'),btn=document.getElementById('mock-more-btn'),open=false;
  arr.forEach(function(text,n){if(n!==at){var li=document.createElement('li');li.textContent=text;more.appendChild(li);}});
  if(arr.length<2){btn.classList.add('hidden');return;}
  btn.onclick=function(){open=!open;more.classList.toggle('hidden',!open);btn.classList.toggle('on',open);btn.textContent=open?'fewer follow-ups':'more follow-ups';};
})();
</script>
<script>
/* Hiring bar: the note's bar::hire or bar::strong-hire tag as a chip in the top row (the
   stronger when it has both; none, no chip). It reads the note's tags, so it works in any Anki. */
(function(){var ORDER=['hire','strong-hire'],LABEL={'hire':'Hire bar','strong-hire':'Strong-hire bar'};
  var chips=document.querySelectorAll('[data-iv-bar]');
  for(var i=0;i<chips.length;i++){var c=chips[i],best=-1;c.removeAttribute('data-iv-bar');
    (c.textContent||'').split(/\s+/).forEach(function(t){var m=/^bar::(strong-hire|hire)(?:::|$)/i.exec(t);if(m)best=Math.max(best,ORDER.indexOf(m[1].toLowerCase()));});
    c.textContent='';if(best<0)continue;
    c.textContent=LABEL[ORDER[best]];c.className='chip bar bar-'+ORDER[best];}})();
</script>


```

## Styling

```css
/* Interview Speak deck — shared styling (paste into the Styling box of every IV note type).
   Light/dark via Anki's .night_mode / .nightMode; mobile-first widths. */
:root, .card {
  --iv-bg: #f3f4f7; --iv-card: #ffffff; --iv-ink: #1c1f26; --iv-ink-2: #5b6170; --iv-ink-3: #8a90a0;
  --iv-line: #e3e6ee; --iv-accent: #2f6fed; --iv-accent-ink: #ffffff; --iv-focus-bg: #f7f9ff; --iv-chip: #eef1f7;
  --iv-ok: #1f9d55; --iv-ok-bg: #e8f7ee; --iv-bad: #d64545; --iv-bad-bg: #fdecec; --iv-warn: #c98a00; --iv-warn-bg: #fff6e0;
  --iv-vi: #7a4bd6; --iv-vi-bg: #f4efff; --iv-shadow: 0 10px 30px rgba(20, 30, 60, .10), 0 1px 3px rgba(20, 30, 60, .06);
  --iv-radius: 18px; --iv-font: -apple-system, "SF Pro Text", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  /* text on the meaning colours' tints (AA), the glass surface, the focus ring, the motion */
  --iv-ok-ink: #17703f; --iv-warn-ink: #8a5300; --iv-bad-ink: #b3261e;
  --iv-glass: rgba(255, 255, 255, .76); --iv-glass-line: rgba(255, 255, 255, .7); --iv-ring: rgba(47, 111, 237, .16);
  --iv-dur: 140ms; --iv-ease: cubic-bezier(.2, .7, .3, 1);
  /* the hiring bars (bar:: tags, the Mock card's levels): text on its tint, AA in both modes */
  --iv-bar-hire: #0b5e8a; --iv-bar-hire-bg: #e1f1fb; --iv-bar-strong: #6b2bb8; --iv-bar-strong-bg: #f1e9fe;
}
.card.night_mode, .card.nightMode, .night_mode .card, .nightMode .card {
  --iv-bg: #121419; --iv-card: #1b1e26; --iv-ink: #eceff5; --iv-ink-2: #aab0bf; --iv-ink-3: #7c8291;
  --iv-line: #2a2f3b; --iv-accent: #6f9bff; --iv-accent-ink: #0f1420; --iv-focus-bg: #202534; --iv-chip: #262b37;
  --iv-ok: #4ccb84; --iv-ok-bg: #163322; --iv-bad: #ff7b7b; --iv-bad-bg: #3a1d1d; --iv-warn: #f2b84b; --iv-warn-bg: #3a2e12;
  --iv-vi: #b79bff; --iv-vi-bg: #2a2440; --iv-shadow: 0 10px 30px rgba(0, 0, 0, .45), 0 1px 3px rgba(0, 0, 0, .4);
  --iv-ok-ink: #5ad893; --iv-warn-ink: #f5c060; --iv-bad-ink: #ff9a9a;
  --iv-glass: rgba(27, 30, 38, .74); --iv-glass-line: rgba(255, 255, 255, .07); --iv-ring: rgba(111, 155, 255, .22);
  --iv-bar-hire: #8fd0f5; --iv-bar-hire-bg: #15303f; --iv-bar-strong: #d2b8ff; --iv-bar-strong-bg: #2f2350;
}
.card { font-family: var(--iv-font); font-size: 18px; line-height: 1.45; color: var(--iv-ink); background: var(--iv-bg); margin: 0; padding: 14px 10px; text-align: left; }
.iv { max-width: 680px; margin: 0 auto; background: var(--iv-card); border-radius: var(--iv-radius); box-shadow: var(--iv-shadow); padding: 20px 20px 16px; }
.mobile .iv { padding: 16px 14px 12px; }
.iv-top { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 12px; }
.chip { font-size: 12px; font-weight: 600; letter-spacing: .02em; text-transform: uppercase; color: var(--iv-ink-2); background: var(--iv-chip); border-radius: 999px; padding: 3px 10px; }
.chip.fmt { color: var(--iv-accent); }
.chip.stage { color: var(--iv-ink-3); }
.chip.beat { color: var(--iv-warn); background: var(--iv-warn-bg); }
.chip.verify { color: var(--iv-bad); background: var(--iv-bad-bg); }
.iv-spacer { flex: 1; }
/* Omnia keeps Conversation View's button here, at the right end of the top row */
.iv-top .omnia-slot { margin-left: auto; }
.focus { background: var(--iv-focus-bg); border: 1px solid var(--iv-line); border-left: 4px solid var(--iv-accent); border-radius: 12px; padding: 14px 16px; font-size: 21px; font-weight: 500; line-height: 1.4; margin: 6px 0 12px; }
.mobile .focus { font-size: 19px; }
.focus.answer { border-left-color: var(--iv-ok); }
.focus.vi { border-left-color: var(--iv-vi); background: var(--iv-vi-bg); }
.focus.weak { border-left-color: var(--iv-bad); }
.sec { color: var(--iv-ink-2); font-size: 15.5px; margin: 8px 0; }
.sec b { color: var(--iv-ink); font-weight: 600; }
.label { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: var(--iv-ink-3); margin: 10px 0 4px; }
.cue { display: inline-block; font-size: 15px; color: var(--iv-ink-2); background: var(--iv-chip); border-radius: 10px; padding: 6px 10px; }
.hidden { display: none !important; }
.row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-top: 10px; }
.btn { font: inherit; font-size: 14px; font-weight: 600; color: var(--iv-ink-2); background: var(--iv-chip); border: 1px solid var(--iv-line); border-radius: 999px; padding: 6px 12px; cursor: pointer; }
.btn.on { color: var(--iv-accent); border-color: var(--iv-accent); }
.btn.primary { color: var(--iv-accent-ink); background: var(--iv-accent); border-color: var(--iv-accent); }
/* round audio buttons: Anki renders TTS / [sound] as .replay-button */
.replay-button, .soundLink { display: inline-flex !important; width: 34px; height: 34px; border-radius: 50%; background: var(--iv-accent); align-items: center; justify-content: center; vertical-align: middle; margin: 0 4px; box-shadow: 0 2px 6px rgba(0,0,0,.15); }
.replay-button svg { width: 18px; height: 18px; }
.replay-button svg circle { fill: transparent; }
.replay-button svg path { fill: var(--iv-accent-ink); }
.audio-row { display: flex; align-items: center; gap: 8px; margin: 2px 0 10px; color: var(--iv-ink-3); font-size: 13px; }
/* options (choice / order) */
.opts { display: flex; flex-direction: column; gap: 8px; margin: 8px 0; }
.opt { position: relative; display: flex; gap: 10px; align-items: flex-start; font-size: 17px; text-align: left; background: var(--iv-card); border: 1.5px solid var(--iv-line); border-radius: 12px; padding: 10px 12px; cursor: pointer; color: var(--iv-ink); font-family: inherit; }
.opt .n { flex: none; width: 26px; height: 26px; border-radius: 50%; background: var(--iv-chip); color: var(--iv-ink-2); font-size: 13px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; margin-top: 1px; }
.opt.ok { border-color: var(--iv-ok); background: var(--iv-ok-bg); }
.opt.ok .n { background: var(--iv-ok); color: #fff; }
.opt.bad { border-color: var(--iv-bad); background: var(--iv-bad-bg); }
.opt.bad .n { background: var(--iv-bad); color: #fff; }
.opt.picked .n { outline: 2px solid var(--iv-accent); }
.opt[disabled] { cursor: default; }
.why { margin-top: 8px; padding: 10px 12px; border-radius: 10px; background: var(--iv-focus-bg); border: 1px solid var(--iv-line); font-size: 16px; }
/* run cues */
.cues { counter-reset: c; margin: 6px 0; padding: 0; list-style: none; }
.cues li { counter-increment: c; display: flex; gap: 10px; padding: 8px 0; border-bottom: 1px dashed var(--iv-line); font-size: 18px; }
.cues li::before { content: counter(c); flex: none; width: 24px; height: 24px; border-radius: 50%; background: var(--iv-accent); color: var(--iv-accent-ink); font-size: 13px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; margin-top: 2px; }
.timer { font-variant-numeric: tabular-nums; font-size: 28px; font-weight: 700; color: var(--iv-ink-2); }
.timer.amber { color: var(--iv-warn); } .timer.red { color: var(--iv-bad); }
.keys { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0; }
.key { font-size: 14px; background: var(--iv-chip); border-radius: 8px; padding: 4px 8px; color: var(--iv-ink-2); }
.fu { margin: 4px 0 0 0; padding-left: 18px; color: var(--iv-ink-2); font-size: 15px; }
/* the ⓘ after the follow-up heading: each follow-up's chance this review, on hover or tap */
.oddsI { position: relative; display: inline-block; margin-left: 4px; font-size: .9em; color: var(--iv-ink-3); cursor: help; text-transform: none; letter-spacing: 0; }
.oddsTip { display: none; position: absolute; left: 0; top: 1.6em; z-index: 50; grid-template-columns: auto minmax(0, 28em) auto auto; column-gap: 10px; row-gap: 2px; padding: 8px 12px; border-radius: 8px; background: var(--iv-card); color: var(--iv-ink); border: 1px solid var(--iv-line); box-shadow: 0 4px 14px rgba(0,0,0,.18); font-size: 13px; font-weight: 400; text-align: left; }
.oddsTip .oddsHead { grid-column: 1 / -1; font-weight: 700; margin-bottom: 3px; }
.oddsTip .oddsW { white-space: normal; }
.oddsTip .oddsN, .oddsTip .oddsP, .oddsTip .oddsS { white-space: nowrap; }
.oddsTip .drawn { font-weight: 700; color: var(--iv-accent); }
.oddsI.open .oddsTip { display: grid; }
@media (hover: hover) { .oddsI:hover .oddsTip { display: grid; } }
.foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 14px; padding-top: 8px; border-top: 1px solid var(--iv-line); font-size: 12px; color: var(--iv-ink-3); }
.foot .src { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
/* typed */
input#typeans { font: inherit; font-size: 18px; width: 100%; box-sizing: border-box; padding: 10px 12px; border: 1.5px solid var(--iv-line); border-radius: 10px; background: var(--iv-focus-bg); color: var(--iv-ink); }
code#typeans { font-size: 18px; display: block; padding: 10px 12px; border-radius: 10px; background: var(--iv-focus-bg); }
.typeGood { background: var(--iv-ok-bg); color: var(--iv-ok); } .typeBad { background: var(--iv-bad-bg); color: var(--iv-bad); } .typeMissed { background: var(--iv-warn-bg); color: var(--iv-warn); }
.blank { display: inline-block; min-width: 80px; border-bottom: 2px solid var(--iv-accent); }
.shadow-mask { filter: blur(7px); user-select: none; transition: filter .25s; }
.shadow-mask.reveal { filter: none; }
.muted { color: var(--iv-ink-3); font-size: 13px; }

/* place inside a multi-part answer: dots + "more follows" / "last part" */
.iv-seq { display: flex; align-items: center; gap: 6px; margin: 2px 0 12px; font-size: 13px; }
.iv-seq .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--iv-chip); }
.iv-seq .dot.done { background: var(--iv-warn); opacity: .55; }
.iv-seq .dot.now { background: var(--iv-warn); box-shadow: 0 0 0 3px var(--iv-warn-bg); }
.iv-seq .more { margin-left: 6px; color: var(--iv-warn); font-weight: 700; }
.iv-seq .end { margin-left: 6px; color: var(--iv-ink-3); font-weight: 600; }

/* optional Figure, back only: a diagram up to 640px wide that shrinks with the card. White
   behind it so a transparent diagram drawn in dark lines stays readable in night mode. A click
   opens it larger over a dimmed card; another click closes it. */
.iv-figure { max-width: 640px; margin: 10px auto 12px; text-align: center; cursor: zoom-in; }
.iv-figure img { display: block; max-width: 100%; height: auto; margin: 0 auto; border: 1px solid var(--iv-line); border-radius: 12px; background: #fff; }
.iv-figure.zoom { position: fixed; top: 0; right: 0; bottom: 0; left: 0; z-index: 1000; max-width: none; margin: 0; display: flex; align-items: center; justify-content: center; background: rgba(0, 0, 0, .82); cursor: zoom-out; }
.iv-figure.zoom img { max-width: 96vw; max-height: 94vh; }

/* the Mock card: a timed scenario, a rubric to tick, one follow-up (self-graded) */
.chip.mock-chip { color: var(--iv-accent-ink); background: var(--iv-accent); }
.iv.mock .focus { border-left-color: var(--iv-warn); }
.mock-clock { display: inline-flex; align-items: center; gap: 6px; font-variant-numeric: tabular-nums; font-size: 22px; font-weight: 700; color: var(--iv-ink-2); }
.mock-clock.done { font-size: 13px; color: var(--iv-ink-3); }
.mock-ring { width: 30px; height: 30px; transform: rotate(-90deg); }
.mock-ring-track { fill: none; stroke: var(--iv-chip); stroke-width: 4; }
.mock-ring-value { fill: none; stroke: var(--iv-accent); stroke-width: 4; stroke-linecap: round; transition: stroke-dashoffset .4s linear; }
.mock-clock.amber { color: var(--iv-warn); } .mock-clock.amber .mock-ring-value { stroke: var(--iv-warn); }
.mock-clock.red { color: var(--iv-bad); } .mock-clock.red .mock-ring-value { stroke: var(--iv-bad); }
.mock-rubric { margin: 6px 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 6px; }
.mock-item { position: relative; padding: 8px 12px 8px 38px; border: 1.5px solid var(--iv-line); border-radius: 12px; background: var(--iv-card); font-size: 16px; cursor: pointer; }
.mock-item::before { content: ""; position: absolute; left: 12px; top: 50%; width: 16px; height: 16px; margin-top: -8px; border: 2px solid var(--iv-line); border-radius: 5px; box-sizing: border-box; }
.mock-item.on { border-color: var(--iv-ok); background: var(--iv-ok-bg); }
.mock-item.on::before { border-color: var(--iv-ok); background: var(--iv-ok); box-shadow: inset 0 0 0 2px var(--iv-ok-bg); }
@media (prefers-reduced-motion: reduce) { .mock-ring-value { transition: none; } }

/* the hiring bar: a chip in the top row from the note's bar:: tag, beside the section chips */
.chip.bar { display: inline-flex; align-items: center; gap: 6px; color: var(--iv-bar-hire); background: var(--iv-bar-hire-bg); animation: iv-bar-in 220ms var(--iv-ease) both; }
.chip.bar::before { content: ""; flex: none; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.chip.bar.bar-strong-hire { color: var(--iv-bar-strong); background: var(--iv-bar-strong-bg); }
.chip.bar.bar-strong-hire::before { box-shadow: 0 0 0 2px var(--iv-bar-strong-bg), 0 0 0 3px currentColor; }
/* in the top right corner, just before Conversation View's 💬 */
.iv-top .chip.bar { margin-left: auto; }
.iv-top .chip.bar:not(.hidden) ~ .omnia-slot { margin-left: 0; }
@keyframes iv-bar-in { from { opacity: 0; transform: scale(.85); } to { opacity: 1; transform: none; } }
/* the Mock card's levels: Strong hire, Hire, No hire as coloured rows, the pitfalls under No hire */
.mock-levels { margin: 4px 0 8px; }
.mock-level-list { display: flex; flex-direction: column; gap: 6px; margin: 6px 0; }
.mock-level { display: grid; grid-template-columns: 96px minmax(0, 1fr); gap: 4px 12px; align-items: baseline; padding: 9px 12px; border-radius: 12px; border: 1px solid var(--iv-line); border-left: 4px solid var(--iv-ink-3); background: var(--iv-card); font-size: 15.5px; line-height: 1.45; animation: ivs-in var(--iv-dur) var(--iv-ease) both; }
.mock-level-name { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; }
.mock-level.strong { border-left-color: var(--iv-bar-strong); background: var(--iv-bar-strong-bg); }
.mock-level.strong .mock-level-name { color: var(--iv-bar-strong); }
.mock-level.hire { border-left-color: var(--iv-bar-hire); background: var(--iv-bar-hire-bg); }
.mock-level.hire .mock-level-name { color: var(--iv-bar-hire); }
.mock-level.no { border-left-color: var(--iv-bad); background: var(--iv-bad-bg); }
.mock-level.no .mock-level-name, .mock-pitfalls-name { color: var(--iv-bad-ink); }
.mock-pitfalls { grid-column: 2; margin-top: 4px; }
.mock-pitfalls-name { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; }
.mock-pitfall-list { margin: 2px 0 0; padding-left: 18px; font-size: 14.5px; color: var(--iv-ink-2); }
.mock-note { font-size: 14px; color: var(--iv-ink-2); margin: 4px 0; }
@media (max-width: 480px) { .mock-level { grid-template-columns: minmax(0, 1fr); } .mock-pitfalls { grid-column: 1; } }
@media (prefers-reduced-motion: reduce) { .chip.bar, .mock-level { animation: none; } }

/* ---- a richer surface: the card as frosted glass where the webview can blur (a solid card
   elsewhere: AnkiDroid's older webviews, AnkiWeb) ---- */
@supports ((-webkit-backdrop-filter: blur(1px)) or (backdrop-filter: blur(1px))) {
  .iv { background: var(--iv-glass); -webkit-backdrop-filter: blur(16px) saturate(1.15); backdrop-filter: blur(16px) saturate(1.15); border: 1px solid var(--iv-glass-line); }
}
/* options and Order tiles answer the hand: a lift on hover, a press, a settle when marked */
.opt { transition: transform var(--iv-dur) var(--iv-ease), border-color var(--iv-dur), background-color var(--iv-dur); }
.opt:not([disabled]):hover { transform: translateY(-1px); border-color: var(--iv-accent); }
.opt:not([disabled]):active { transform: scale(.985); }
.opt.ok, .opt.bad { animation: ivs-settle var(--iv-dur) var(--iv-ease); }

/* ---- step-through: a long answer, one part at a time (front), then as one text (back) ---- */
.ivs { margin: 8px 0 4px; }
.ivs-head { display: flex; align-items: center; gap: 10px; margin: 2px 0 10px; }
.ivs-dots { display: flex; gap: 6px; }
.ivs-dot { width: 9px; height: 9px; border-radius: 50%; background: var(--iv-chip); box-shadow: inset 0 0 0 1px var(--iv-line); transition: transform var(--iv-dur) var(--iv-ease); }
.ivs-dot.done { background: var(--iv-accent); box-shadow: none; animation: ivs-fill var(--iv-dur) var(--iv-ease); }
.ivs-dot.now { background: var(--iv-card); box-shadow: 0 0 0 2px var(--iv-accent); transform: scale(1.15); }
.ivs-count { font-size: 13px; font-weight: 600; color: var(--iv-ink-2); font-variant-numeric: tabular-nums; }
.ivs-head .ivs-all { margin-left: auto; font-size: 13px; padding: 4px 10px; }
.ivs-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.ivs-part { display: flex; gap: 12px; align-items: flex-start; padding: 12px 14px; border-radius: 14px; background: var(--iv-card); border: 1px solid var(--iv-line); box-shadow: 0 1px 2px rgba(20, 30, 60, .05); }
.ivs-badge { flex: none; width: 26px; height: 26px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 700; background: var(--iv-chip); color: var(--iv-ink-2); }
.ivs-body { flex: 1; min-width: 0; }
.ivs-part.is-todo { padding: 7px 14px; opacity: .6; box-shadow: none; }
.ivs-part.is-todo .ivs-body::after { content: "· · ·"; color: var(--iv-ink-3); letter-spacing: .25em; }
.ivs-part.is-todo .ivs-ask, .ivs-part.is-todo .ivs-model, .ivs-part.is-now .ivs-model, .ivs-part.is-done .ivs-ask { display: none; }
.ivs-part.is-now { border-color: var(--iv-accent); box-shadow: 0 0 0 3px var(--iv-ring); }
.ivs-part.is-now .ivs-badge { background: var(--iv-accent); color: var(--iv-accent-ink); }
.ivs-hint { font-size: 15px; color: var(--iv-ink-2); }
.ivs-heard { margin-top: 6px; font-size: 15px; color: var(--iv-ink-2); font-style: italic; }
.ivs-cue { display: flex; gap: 8px; align-items: baseline; margin-bottom: 6px; font-size: 16px; }
.ivs-cue-label { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: var(--iv-ink-3); }
.ivs-input { display: block; width: 100%; box-sizing: border-box; margin-top: 6px; font: inherit; font-size: 16px; padding: 10px 12px; border-radius: 10px; border: 1.5px solid var(--iv-line); background: var(--iv-focus-bg); color: var(--iv-ink); resize: vertical; }
.ivs-input:focus { outline: none; border-color: var(--iv-accent); box-shadow: 0 0 0 3px var(--iv-ring); }
.ivs-opts { display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }
.ivs-opt { display: flex; gap: 10px; align-items: flex-start; width: 100%; margin: 0; text-align: left; font: inherit; font-size: 16px; padding: 9px 12px; border-radius: 10px; border: 1.5px solid var(--iv-line); background: var(--iv-card); color: var(--iv-ink); box-shadow: none; cursor: pointer; transition: transform var(--iv-dur) var(--iv-ease), border-color var(--iv-dur), box-shadow var(--iv-dur); }
.ivs-opt:not([disabled]):hover { border-color: var(--iv-accent); transform: translateY(-1px); box-shadow: 0 3px 10px rgba(20, 30, 60, .08); }
.ivs-opt:not([disabled]):active { transform: scale(.985); }
.ivs-opt.picked { border-color: var(--iv-accent); }
.ivs-letter { flex: none; width: 22px; height: 22px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; background: var(--iv-chip); color: var(--iv-ink-2); }
.ivs-line { display: flex; gap: 8px; align-items: baseline; flex-wrap: wrap; font-size: 17px; line-height: 1.5; }
.ivs-text { flex: 1 1 240px; }
.ivs-mark { font-weight: 800; }
.ivs-mark.ok { color: var(--iv-ok-ink); } .ivs-mark.half { color: var(--iv-warn-ink); } .ivs-mark.miss { color: var(--iv-bad-ink); }
.ivs-mark.ok, .ivs-mark.half, .ivs-mark.miss { display: inline-block; animation: ivs-pop var(--iv-dur) var(--iv-ease) both; }
/* ◐ is missing from many fonts: the half mark is drawn (its character stays for screen readers) */
.ivs-mark.half { font-size: 0; width: 13px; height: 13px; box-sizing: border-box; border: 2px solid currentColor; border-radius: 50%; background: linear-gradient(90deg, currentColor 50%, transparent 50%); vertical-align: -1px; }
.ivs-score { flex: none; font-size: 13px; font-weight: 700; font-variant-numeric: tabular-nums; padding: 2px 9px; border-radius: 999px; background: var(--iv-chip); color: var(--iv-ink-2); }
.ivs-score.ok { background: var(--iv-ok-bg); color: var(--iv-ok-ink); } .ivs-score.half { background: var(--iv-warn-bg); color: var(--iv-warn-ink); } .ivs-score.miss { background: var(--iv-bad-bg); color: var(--iv-bad-ink); }
.ivs-score.pending { opacity: .7; }
.ivs-play { flex: none; width: 26px; height: 26px; padding: 0; border-radius: 50%; border: 0; background: var(--iv-accent); color: var(--iv-accent-ink); font-size: 11px; line-height: 26px; cursor: pointer; }
.ivs-said { margin-top: 4px; font-size: 14px; color: var(--iv-ink-3); font-style: italic; }
.ivs-actions { display: flex; align-items: center; gap: 10px; margin-top: 12px; }
.ivs-keys { font-size: 12px; }
.ivs-final { margin-top: 12px; padding: 10px 14px; border-radius: 12px; background: var(--iv-focus-bg); border: 1px dashed var(--iv-line); font-size: 15px; color: var(--iv-ink-2); }
.ivs-final.scored { border-style: solid; border-color: var(--iv-accent); font-weight: 650; color: var(--iv-ink); font-variant-numeric: tabular-nums; animation: ivs-in var(--iv-dur) var(--iv-ease) both; }
.ivs-part.is-in .ivs-model { animation: ivs-in var(--iv-dur) var(--iv-ease) both; }
/* the back: the score, the answer flowing part by part, what you said, the source */
.ivs-label { margin: 4px 0 8px; padding: 8px 12px; border-radius: 10px; background: var(--iv-focus-bg); border: 1px solid var(--iv-line); font-size: 15px; font-weight: 650; font-variant-numeric: tabular-nums; }
.ivs-flow { font-size: 18px; line-height: 1.7; font-weight: 450; }
.ivs-seg .ivs-num { display: inline-flex; align-items: center; justify-content: center; width: 19px; height: 19px; margin-right: 4px; border-radius: 50%; background: var(--iv-chip); color: var(--iv-ink-2); font-size: 12px; font-weight: 700; vertical-align: 2px; }
.ivs-seg .ivs-mark { margin-right: 3px; }
.ivs-seg .ivs-play { width: 20px; height: 20px; line-height: 20px; font-size: 9px; vertical-align: 2px; margin-left: 4px; }
.ivs-key { background: var(--iv-chip); color: inherit; border-radius: 4px; padding: 0 2px; }
.ivs-key.said { background: var(--iv-ok-bg); box-shadow: inset 0 -2px 0 var(--iv-ok); }
.ivs-key.missed { background: var(--iv-bad-bg); box-shadow: inset 0 -2px 0 var(--iv-bad); }
.ivs-said-box, .ivs-source { margin: 8px 0; padding: 4px 12px; border-radius: 10px; border: 1px solid var(--iv-line); background: var(--iv-focus-bg); }
.ivs-said-box summary, .ivs-source summary { cursor: pointer; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: var(--iv-ink-3); padding: 6px 0; }
.ivs-said-list { list-style: none; margin: 2px 0 8px; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.ivs-said-item { display: flex; gap: 8px; align-items: baseline; font-size: 15px; }
.ivs-said-item .ivs-num { flex: none; color: var(--iv-ink-3); }
.ivs-said-text { flex: 1; }
.ivs-source-text { font-size: 14px; color: var(--iv-ink-2); padding: 0 0 8px; }
.ivs-fu { cursor: pointer; }
.ivs-fu:hover { color: var(--iv-accent); text-decoration: underline; }
#iv-fu-btn[data-count]::after { content: " (" attr(data-count) ")"; }
/* Shadow, part by part */
.ivs-shadow { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 0 0 10px; }
.ivs-shadow-label { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: var(--iv-ink-3); margin-right: 2px; }
.ivs-chip { font: inherit; font-size: 13px; font-weight: 600; padding: 4px 10px; border-radius: 999px; border: 1px solid var(--iv-line); background: var(--iv-chip); color: var(--iv-ink-2); cursor: pointer; transition: transform var(--iv-dur) var(--iv-ease); }
.ivs-chip.on { border-color: var(--iv-accent); color: var(--iv-accent); }
.ivs-chip:active { transform: scale(.96); }
@keyframes ivs-in { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@keyframes ivs-pop { 0% { opacity: 0; transform: scale(.6); } 70% { opacity: 1; transform: scale(1.12); } 100% { transform: scale(1); } }
@keyframes ivs-fill { from { transform: scale(.5); } to { transform: scale(1); } }
@keyframes ivs-settle { from { transform: scale(.97); } to { transform: none; } }
@media (max-width: 480px) {
  .ivs-part { padding: 10px 12px; gap: 10px; } .ivs-part.is-todo { padding: 6px 12px; }
  .ivs-line { font-size: 16px; } .ivs-flow { font-size: 17px; line-height: 1.6; } .ivs-head { flex-wrap: wrap; }
}
.mobile .ivs-part { padding: 10px 12px; gap: 10px; }
@media (prefers-reduced-motion: reduce) {
  .ivs-model, .ivs-mark, .ivs-dot, .ivs-final, .ivs-opt, .ivs-chip, .opt { animation: none !important; transition: none !important; }
}


```
