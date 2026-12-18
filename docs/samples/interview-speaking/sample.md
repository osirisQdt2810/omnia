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
  "version": "1.12.0",
  "changes": [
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
  "word_mastery": {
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
  "voice_answer": {
    "cards": {
      "*": {
        "answer_fields": "Back, Say",
        "key_phrases_field": "KeyPhrases"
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
    "MockCard"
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
    <span class="iv-spacer"></span><span id="iv-verify" class="chip verify hidden">verify</span><span class="omnia-slot" data-omnia="thread_view"></span>
  </div>

  {{#Beat}}<div class="iv-seq hidden" id="iv-seq" data-beat="{{Beat}}"></div>{{/Beat}}

  <div class="focus" id="iv-prompt">{{Prompt}}</div>
  {{#Prompt audio}}<div class="audio-row">{{Prompt audio}}<span>interviewer</span></div>{{/Prompt audio}}

  {{#ViCue}}<div class="label">The idea, in Vietnamese</div><div class="focus vi">{{ViCue}}</div>{{/ViCue}}

  {{#Cue}}
  <div class="row"><button class="btn" id="iv-cue-btn" type="button">cue</button><span id="iv-cue" class="cue">{{Cue}}</span></div>
  {{/Cue}}

  <div class="foot"><span id="iv-how">Say it out loud, then flip.</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-tags" class="hidden">{{Tags}}</div>
{{/AskCard}}{{^AskCard}}{{^OrderCard}}{{^ShadowCard}}{{^RunCard}}{{^MockCard}}{{#Prompt}}{{#Answer}}
<div class="iv">
  <div class="iv-top">
    <span class="chip">{{Section}}</span><span class="chip fmt" id="iv-fmt" data-fmt="{{Format}}">{{Format}}</span>{{#Stage}}<span class="chip stage">stage {{Stage}}</span>{{/Stage}}
    {{#Beat}}<span class="chip beat">beat {{Beat}}{{#StoryID}} · {{StoryID}}{{/StoryID}}</span>{{/Beat}}
    <span class="iv-spacer"></span><span id="iv-verify" class="chip verify hidden">verify</span><span class="omnia-slot" data-omnia="thread_view"></span>
  </div>

  {{#Beat}}<div class="iv-seq hidden" id="iv-seq" data-beat="{{Beat}}"></div>{{/Beat}}

  <div class="focus" id="iv-prompt">{{Prompt}}</div>
  {{#Prompt audio}}<div class="audio-row">{{Prompt audio}}<span>interviewer</span></div>{{/Prompt audio}}

  {{#ViCue}}<div class="label">The idea, in Vietnamese</div><div class="focus vi">{{ViCue}}</div>{{/ViCue}}

  {{#Cue}}
  <div class="row"><button class="btn" id="iv-cue-btn" type="button">cue</button><span id="iv-cue" class="cue">{{Cue}}</span></div>
  {{/Cue}}

  <div class="foot"><span id="iv-how">Say it out loud, then flip.</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-tags" class="hidden">{{Tags}}</div>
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

```

```html back
<div class="iv">
  <div class="iv-top">
    <span class="chip">{{Section}}</span><span class="chip fmt" id="iv-fmt" data-fmt="{{Format}}">{{Format}}</span>
    {{#Beat}}<span class="chip beat">beat {{Beat}}{{#StoryID}} · {{StoryID}}{{/StoryID}}</span>{{/Beat}}
    <span class="iv-spacer"></span><span id="iv-verify" class="chip verify hidden">verify</span><span class="omnia-slot" data-omnia="thread_view"></span>
  </div>

  {{#Beat}}<div class="iv-seq hidden" id="iv-seq" data-beat="{{Beat}}"></div>{{/Beat}}

  <div class="sec"><b>Q</b> · <span id="iv-prompt">{{Prompt}}</span></div>
  {{#ViCue}}<div class="sec" style="color:var(--iv-vi)">{{ViCue}}</div>{{/ViCue}}

  {{#Answer}}<div class="label">Say</div><div class="focus answer" id="iv-answer">{{Answer}}</div>{{/Answer}}
  {{#Figure}}<div class="iv-figure" onclick="this.classList.toggle('zoom')">{{Figure}}</div>{{/Figure}}
  {{#Back}}<div id="iv-notes-box"><div class="label" id="iv-notes-label">Why / notes</div><div class="why" id="iv-notes">{{Back}}</div></div>{{/Back}}
  {{#Answer audio}}<div class="audio-row">{{Answer audio}}<span>model answer · shadow it once</span></div>{{/Answer audio}}

  {{#KeyPhrases}}<div class="label">Key phrases</div><div class="keys" id="iv-keys"></div>{{/KeyPhrases}}

  {{#FollowUps}}
  <div class="row"><button class="btn" id="iv-fu-btn" type="button">follow-ups</button></div>
  <ul class="fu" id="iv-fu"></ul>
  {{/FollowUps}}

  <div class="foot"><span>{{Topic}}</span><span class="src">{{Source}} · {{ID}}</span></div>
</div>
<div id="iv-tags" class="hidden">{{Tags}}</div>
<div id="iv-raw-answer" class="hidden">{{Answer}}</div><div id="iv-raw-keys" class="hidden">{{KeyPhrases}}</div><div id="iv-raw-fu" class="hidden">{{FollowUps}}</div>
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

```

### Order

```html front
<!-- Which notes get this card: an old one-card note marked OrderCard (first copy), or a note with no
     marker that has a Prompt and Parts (second copy). Keep the two copies the same. -->
{{#OrderCard}}<template>{{OrderCard}}</template>
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">order the beats</span><span class="chip stage">stage 1</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="focus">{{Prompt}}</div>
  <div class="audio-row">{{#Prompt audio}}{{Prompt audio}}{{/Prompt audio}}<span>tap the beats in the order you would say them · or say their letters in order</span></div>
  <div class="opts" id="iv-opts"></div>
  <div class="row"><button class="btn" id="iv-reset" type="button">reset</button><span class="muted" id="iv-msg"></span></div>
  <div class="foot"><span>Then tell the answer once from the ordered beats.</span><span class="src">{{ID}}</span></div>
</div>
<div id="iv-raw-opts" class="hidden">{{#OrderCard}}{{Options}}{{/OrderCard}}{{^OrderCard}}{{#Parts}}{{Parts}}{{/Parts}}{{/OrderCard}}</div>
{{/OrderCard}}{{^AskCard}}{{^OrderCard}}{{^ShadowCard}}{{^RunCard}}{{^MockCard}}{{#Prompt}}{{#Parts}}
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">order the beats</span><span class="chip stage">stage 1</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="omnia-slot" data-omnia="thread_view"></span></div>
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
    b.innerHTML='<span class="n">'+mark+'</span><span></span>';b.lastChild.textContent=beats[idx];
    if(!gaveUp&&p>=0)b.classList.add(p===idx?'ok':'bad');
    b.onclick=function(){tap(idx);};
    box.appendChild(b);});}
  function tap(idx){if(done||seq.indexOf(idx)>=0)return;seq.push(idx);render();if(seq.length===beats.length){done=true;var inPlace=seq.filter(function(v,i){return v===i;}).length;msg.textContent=inPlace===beats.length?'perfect order':'see the right order on the back';window.__ivSeq=seq;report(inPlace,beats.length);setTimeout(IV.showAnswer,CFG.FLIP_AFTER_ORDER_MS);}}
  document.getElementById('iv-reset').onclick=function(){if(done)return;seq=[];msg.textContent='';render();};render();
  // Said aloud (Omnia's Voice Answer): the letters in order ("B, A, C") tap the beats, as taps
  // would; "I don't know" shows the right order. One listener per page, aimed at this card.
  if(typeof pycmd==='function'){var mv=window.omniaCard,card=mv&&mv.card_id,decl={kind:'order',options:order.map(function(i){return beats[i];})};if(card)decl.card_id=card;
    try{pycmd('omnia:'+JSON.stringify({plugin:'voice_input',op:'expect',data:decl}));}catch(e){}
    window.ivVoice=function(d){if(done||!box.isConnected||!d.understood)return;
      if(card&&d.card_id!==undefined&&String(d.card_id)!==String(card))return;  // another card's answer
      if(d.dont_know){done=true;gaveUp=true;render();msg.textContent='see the right order on the back';report(0,beats.length);setTimeout(IV.showAnswer,CFG.FLIP_AFTER_ORDER_MS);return;}
      seq=[];d.sequence.forEach(function(pos){tap(order[pos]);});};
    if(!window.ivVoiceListening){window.ivVoiceListening=true;document.addEventListener('omnia-voice',function(ev){if(window.ivVoice)window.ivVoice(ev.detail||{});});}}
})();
</script>

```

```html back
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">order the beats</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="omnia-slot" data-omnia="thread_view"></span></div>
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

```

### Shadow

```html front
<!-- Which notes get this card: an old one-card note marked ShadowCard (first copy), or a note with no
     marker that has a Prompt and Answer audio (second copy). Keep the two copies the same. -->
{{#ShadowCard}}<template>{{ShadowCard}}</template>
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">shadow</span><span class="chip stage">stage 1</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Context</b> · {{Prompt}}</div>

  <div class="label">Listen, then repeat with the same rhythm</div>
  <div class="focus answer"><span id="iv-mask" class="shadow-mask">{{#ShadowCard}}{{Back}}{{/ShadowCard}}{{^ShadowCard}}{{Answer}}{{/ShadowCard}}</span></div>
  <div class="audio-row">{{#Answer audio}}{{Answer audio}}{{/Answer audio}}<span>plays automatically · tap to replay</span></div>

  <div class="row"><button class="btn" id="iv-text-btn" type="button">text</button><span class="muted">keep the text hidden until you can repeat it from sound alone</span></div>
  <div class="foot"><span>Flip when you have said it twice.</span><span class="src">{{ID}}</span></div>
</div>
{{/ShadowCard}}{{^AskCard}}{{^OrderCard}}{{^ShadowCard}}{{^RunCard}}{{^MockCard}}{{#Prompt}}{{#Answer audio}}
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">shadow</span><span class="chip stage">stage 1</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Context</b> · {{Prompt}}</div>

  <div class="label">Listen, then repeat with the same rhythm</div>
  <div class="focus answer"><span id="iv-mask" class="shadow-mask">{{#ShadowCard}}{{Back}}{{/ShadowCard}}{{^ShadowCard}}{{Answer}}{{/ShadowCard}}</span></div>
  <div class="audio-row">{{#Answer audio}}{{Answer audio}}{{/Answer audio}}<span>plays automatically · tap to replay</span></div>

  <div class="row"><button class="btn" id="iv-text-btn" type="button">text</button><span class="muted">keep the text hidden until you can repeat it from sound alone</span></div>
  <div class="foot"><span>Flip when you have said it twice.</span><span class="src">{{ID}}</span></div>
</div>
{{/Answer audio}}{{/Prompt}}{{/MockCard}}{{/RunCard}}{{/ShadowCard}}{{/OrderCard}}{{/AskCard}}
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){var m=document.getElementById('iv-mask'),b=document.getElementById('iv-text-btn');var on=IV.get('shadowText',false);
function paint(){m.classList.toggle('reveal',on);b.classList.toggle('on',on);b.textContent=on?'text: shown':'text: hidden';}
b.onclick=function(){on=!on;IV.set('shadowText',on);paint();};paint();})();
</script>

```

```html back
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">shadow</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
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

```

### Run

```html front
<!-- Which notes get this card: an old one-card note marked RunCard (first copy), or a note with no
     marker that has a Prompt and RunCues (second copy). Keep the two copies the same. -->
{{#RunCard}}<template>{{RunCard}}</template>
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">full run</span><span class="chip stage">stage 3</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="iv-spacer"></span><span class="timer" id="iv-timer">0:00</span><span class="omnia-slot" data-omnia="thread_view"></span></div>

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
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">full run</span><span class="chip stage">stage 3</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="iv-spacer"></span><span class="timer" id="iv-timer">0:00</span><span class="omnia-slot" data-omnia="thread_view"></span></div>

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

```

```html back
<div class="iv">
  <div class="iv-top"><span class="chip">{{Section}}</span><span class="chip fmt">full run</span>{{#StoryID}}<span class="chip beat">{{StoryID}}</span>{{/StoryID}}<span class="iv-spacer"></span><span class="timer" id="iv-timer">done</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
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

```

### Mock

```html front
<!-- Which notes get this card: a note that fills MockCard (the time box in minutes; anything
     that is not a number means the default below). Such a note makes this card only. -->
{{#MockCard}}<template>{{MockCard}}</template>
<div class="iv mock">
  <div class="iv-top"><span class="chip mock-chip">mock</span><span class="chip">{{Section}}</span><span class="iv-spacer"></span><span class="mock-clock" id="mock-clock"><svg class="mock-ring" viewBox="0 0 36 36" aria-hidden="true"><circle class="mock-ring-track" cx="18" cy="18" r="15.5"></circle><circle class="mock-ring-value" id="mock-ring" cx="18" cy="18" r="15.5"></circle></svg><span class="mock-time" id="mock-time">0:00</span></span><span class="omnia-slot" data-omnia="thread_view"></span></div>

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


```

```html back
{{#MockCard}}
<div class="iv mock">
  <div class="iv-top"><span class="chip mock-chip">mock</span><span class="chip">{{Section}}</span><span class="iv-spacer"></span><span class="mock-clock done">done</span><span class="omnia-slot" data-omnia="thread_view"></span></div>
  <div class="sec"><b>Scenario</b> · {{Prompt}}</div>

  {{#Back}}<div class="label">Rubric · <span id="mock-score"></span></div><ul class="mock-rubric" id="mock-rubric"></ul>{{/Back}}
  {{#Figure}}<div class="iv-figure" onclick="this.classList.toggle('zoom')">{{Figure}}</div>{{/Figure}}
  {{#FollowUps}}<div class="label">Now answer one follow-up aloud</div><ul class="fu" id="mock-fu"></ul>
  <div class="row"><button class="btn" id="mock-more-btn" type="button">more follow-ups</button></div><ul class="fu hidden" id="mock-more"></ul>{{/FollowUps}}

  <div class="foot"><span>Again = most of the rubric missed · Hard = about half · Good = most, in time · Easy = all, in time</span><span class="src">{{ID}}</span></div>
</div>
<div id="mock-raw-rubric" class="hidden">{{Back}}</div><div id="mock-raw-fu" class="hidden">{{FollowUps}}</div>
{{/MockCard}}
<script>
window.IV=window.IV||(function(){var mem={};function get(k,d){try{var v=sessionStorage.getItem('iv.'+k);return v===null?(k in mem?mem[k]:d):v==='1';}catch(e){return k in mem?mem[k]:d;}}function set(k,v){mem[k]=v;try{sessionStorage.setItem('iv.'+k,v?'1':'0');}catch(e){}}function split(s){return (s||'').split('||').map(function(x){return x.trim();}).filter(Boolean);}function toggle(btn,target,key,on1,off1){var on=get(key,true);function paint(){target.classList.toggle('hidden',!on);btn.classList.toggle('on',on);btn.textContent=on?on1:off1;}btn.onclick=function(){on=!on;set(key,on);paint();};paint();}function showAnswer(){try{if(typeof pycmd==='function')pycmd('ans');}catch(e){}}function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}return{get:get,set:set,split:split,toggle:toggle,showAnswer:showAnswer,shuffle:shuffle};})();
(function(){
  if(window.__mockTimer)clearInterval(window.__mockTimer);
  // The rubric: tap what you covered; the count is for you (nothing is graded from it).
  var list=document.getElementById('mock-rubric');
  if(list){var items=IV.split(document.getElementById('mock-raw-rubric').textContent),hit=0,score=document.getElementById('mock-score');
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
}
.card.night_mode, .card.nightMode, .night_mode .card, .nightMode .card {
  --iv-bg: #121419; --iv-card: #1b1e26; --iv-ink: #eceff5; --iv-ink-2: #aab0bf; --iv-ink-3: #7c8291;
  --iv-line: #2a2f3b; --iv-accent: #6f9bff; --iv-accent-ink: #0f1420; --iv-focus-bg: #202534; --iv-chip: #262b37;
  --iv-ok: #4ccb84; --iv-ok-bg: #163322; --iv-bad: #ff7b7b; --iv-bad-bg: #3a1d1d; --iv-warn: #f2b84b; --iv-warn-bg: #3a2e12;
  --iv-vi: #b79bff; --iv-vi-bg: #2a2440; --iv-shadow: 0 10px 30px rgba(0, 0, 0, .45), 0 1px 3px rgba(0, 0, 0, .4);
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


```
