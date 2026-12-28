"""The settings of moving on from the answer side by voice, declared once (pure).

Each field here is assigned to its key in Voice Answer's settings model
(:class:`~omnia.plugins.reviewing.voice_answer.config.VoiceAnswerSettings`), while their words
live beside the listener they configure (:mod:`..moving_on`). Every one may differ per note type
and per card (``per_note_type=True``).

- Everything the answer side does is the "On the answer" view of the Mode row's switch
  (:data:`VIEWS`, ``view=``, under Listening; the question's rows are its "On the question"
  view): the spoken verdict (``cards.spoken_verdict``), moving on after it (TODO 48): "When
  the answer is right: move on" (:data:`MOVE_ON_WHEN_RIGHT`), and "When the answer is wrong: say it again"
  (:data:`SAY_AGAIN`) with its "Tries at most" (:data:`SAY_AGAIN_TRIES`), then saying "done"
  or any item of the fields listed (``done_*``), the fallback.
- "When the answer is wrong: say it again" carries a tick box on its own row, "while the audio
  plays" (:data:`SAY_AGAIN_OVERLAP`; the form's ``companion``, TODO 77): listen while the back's
  own audio plays, when this computer's sound goes to headphones the microphone cannot hear
  (:class:`~.overlap.OverlapLine` says why not, greying the box). Each round of "Say a word to
  move on" has its own switch for it, off by default (:data:`OVER_AUDIO`, ADR-170).
- "On the answer" is split into six sub-tabs (:data:`VIEWS`' ``subtabs``, TODO 82): "Your
  answer" (the "Answer panel" drawn on the back, :data:`ANSWER_PANEL`; the verdict, moving on
  after it, saying it again: no ``subtab=``), "Both rounds" (``subtab=BOTH_ROUNDS``: "Say a word
  to move on" and what is one setting for the two rounds, how they listen, are answered and
  speak), "Round 1" (``subtab=MOVE_ON``: its items, tries and forms), "Round 2"
  (``subtab=ROUND_2``: the same of one more round, declared in ``cards.second_round``), "Sounds"
  (``subtab=SOUNDS``: "Make missing sounds with TTS", with the Sound model row placed after
  it) and "Advanced" (``subtab=ADVANCED``: how a try's result is told and when the microphone
  opens after it, declared in ``cards.after_try``).
- Under "Say a word to move on" (:data:`ENABLED`), how it listens comes first: "Mode on the
  answer" (:data:`MODE`, two tabs, Manual | Auto) with Auto's "Start listening after"
  (:data:`LISTEN_AFTER`) under it, the rows both modes share (:data:`END_SILENCE`,
  :data:`SENSITIVITY`, :data:`IDLE_MINUTES`), the key switching voice and keyboard
  (:data:`ANSWER_BY_SHORTCUT`); then, each round its own, "Answer the items by"
  (:data:`ANSWER_BY`, two tabs, Voice | Keyboard, this computer's; TODO 78) and what moves on (:data:`ITEMS`, with "Hide" and its seconds on its row,
  :data:`HIDE_ITEMS`, :data:`HIDE_SECONDS`; its :data:`TRIES`, :data:`WORD_TOO`) and, under the items, "Speak aloud
  with the items" (TODO 58; its rows are declared beside what they configure,
  :mod:`..items_aloud.fields`). The settings model declares them in that order, which is the
  form's.

New keys (ADR-010): an older build ignores them and never listens on the answer side.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.fields import SubTab, Views
from omnia.core.intelligence.speech.listening.endpointing import (
    HIGH,
    LOW,
    MEDIUM,
    SENSITIVITIES,
)
from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards import MODE_LABELS
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING
from omnia.plugins.reviewing.voice_answer.listening.answer_side.overlap import (
    ONLY_WITH_HEADPHONES,
    OverlapLine,
    RoundOverlapLine,
)
from omnia.plugins.reviewing.voice_answer.matching.answer_source import AUTO, MODES

#: The views of the Mode row's switch: which side's listening rows are shown below it.
QUESTION = "question"
ANSWER = "answer"
#: The sub-tabs of "On the answer" (TODO 82): the first answer's result (the verdict, moving
#: on after it, saying it again; a row naming no ``subtab`` is here), moving on by a word (what
#: its two rounds share, then each round's own), the items' sounds, and what follows a try.
#: Dimmed while the switch their rows are about is off.
YOUR_ANSWER = "your_answer"
BOTH_ROUNDS = "both_rounds"
MOVE_ON = "move_on"
ROUND_2 = "round_2"
SOUNDS = "sounds"
ADVANCED = "advanced"
VIEWS = Views(
    {
        QUESTION: Text("On the question", "Ở câu hỏi"),
        ANSWER: Text("On the answer", "Ở đáp án"),
    },
    subtabs={
        ANSWER: {
            YOUR_ANSWER: SubTab(Text("Your answer", "Câu trả lời của bạn")),
            BOTH_ROUNDS: SubTab(
                Text("Both rounds", "Cả hai lượt"),
                switch="done_enabled",
            ),
            MOVE_ON: SubTab(
                Text("Round 1", "Lượt 1"),
                switch="done_enabled",
            ),
            ROUND_2: SubTab(Text("Round 2", "Lượt 2"), switch="done2_enabled"),
            SOUNDS: SubTab(
                # The items' audio, not the pronunciation check's phoneme mode ("Âm").
                Text("Sounds", "Âm thanh"),  # i18n: keep
                switch="done_aloud",
            ),
            ADVANCED: SubTab(Text("Advanced", "Nâng cao")),
        }
    },
)
#: Declared on the question's own listening rows, and on these.
ON_THE_QUESTION = f"mode={QUESTION}"
ON_THE_ANSWER = f"mode={ANSWER}"
_SECONDS = Text("s", "giây")
#: "Start listening after" acts only while "done" is listened for by itself.
_IN_AUTO = f"done_mode={AUTO}"
#: The other rows act in either mode (Manual listens the same way once pressed).
_ON = "done_enabled"
#: The ``user_files`` folder the learner's Python rules for the items are kept in.
RULES_FOLDER = "voice_answer"
_WHILE_THE_AUDIO_PLAYS = Text("while the audio plays", "khi audio đang phát")


ENABLED = Field(
    False,
    per_note_type=True,
    title=Text("Say a word to move on", "Nói một từ để qua thẻ"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
    description=Help(
        what=Text(
            "On the back of a card, saying “done”, or any item of the fields you list in "
            "Fields whose items move on, moves on exactly as Enter does.",
            "Ở mặt sau của thẻ, nói “done”, hoặc bất kỳ mục nào của các field bạn liệt kê "
            "ở Field có mục để qua thẻ, sẽ qua thẻ y như nhấn Enter.",
        ),
        why=Text(
            "Review hands-free: move on without touching the keyboard.",
            "Ôn rảnh tay: qua thẻ mà không chạm bàn phím.",
        ),
        details=(
            Text(
                "Good, unless a grade measured from your spoken answer replaces it "
                "(Grading Status › Grading order).",
                "Good, trừ khi một mức điểm đã đo từ câu trả lời nói của bạn thay thế "
                "nó (Grading Status › Thứ tự chấm).",
            ),
            Text(
                "Another word: a tooltip says what was heard, and it listens again "
                "until it hears “done” (or an item) or you move on.",
                "Từ khác: một tooltip cho biết đã nghe gì, và nó nghe tiếp tới khi "
                "nghe thấy “done” (hoặc một mục) hoặc bạn qua thẻ.",
            ),
            Text(
                "A key press works as always.",
                "Nhấn phím vẫn hoạt động như thường.",
            ),
        ),
        watch_out=(
            Text(
                "Only the word “done” and the listed items count, each judged as the "
                "card's own answer is, for the verdict (Fields whose items move on says "
                "how); nothing is graded from them.",
                "Chỉ từ “done” và các mục đã liệt kê được tính, mỗi mục được chấm như đáp "
                "án của thẻ, cho kết quả đúng/sai (Field có mục để qua thẻ nói cách làm); "
                "không có gì được chấm điểm từ chúng.",
            ),
            Text(
                "Not after a right answer while When the answer is right: move on is on; "
                "after a wrong one, once When the answer is wrong: say it again is over.",
                "Không dùng sau câu trả lời đúng khi bật Khi trả lời đúng: qua thẻ; sau câu "
                "sai, chỉ dùng khi Khi trả lời sai: nói lại đã xong.",
            ),
        ),
    ),
)
ITEMS = Field(
    default_factory=list,
    per_note_type=True,
    scoped_only=True,
    title=Text("Fields whose items move on", "Field có mục để qua thẻ"),
    renders_as="item_sources",
    companion="done_hide_items",
    rules_folder=RULES_FOLDER,
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    description=Help(
        what=Text(
            "Fields of this note type that list items: on the back, saying any item of "
            "any of them moves on, as “done” does.",
            "Các field của note type này liệt kê các mục: ở mặt sau, nói bất kỳ mục nào "
            "của chúng sẽ qua thẻ, như nói “done”.",
        ),
        why=Text(
            "Say one more answer aloud before you go on: practise the other items, not "
            "just a word that moves on.",
            "Nói thêm một đáp án trước khi qua thẻ: luyện các mục khác, không chỉ một "
            "từ để qua thẻ.",
        ),
        example=Text(
            "Synonyms and Antonyms on a word2mean card: saying “brave” or “cowardly” "
            "moves on.",
            "Synonyms và Antonyms trên thẻ word2mean: nói “brave” hoặc “cowardly” sẽ "
            "qua thẻ.",
        ),
        details=(
            Text(
                "Each field is split into items by its rules (Auto, a pattern or your "
                "own Python), as Memory Stages reads its targets; an item is heard in "
                "its own language (English or Vietnamese, else the card's answer "
                "language).",
                "Mỗi field được tách thành các mục theo quy tắc của nó (Tự động, một "
                "mẫu hoặc Python của bạn), như Memory Stages đọc các mục tiêu; một mục "
                "được nghe theo ngôn ngữ của chính nó (tiếng Anh hoặc tiếng Việt, nếu "
                "không thì theo ngôn ngữ đáp án của thẻ).",
            ),
            Text(
                "What you said is judged against every item as the card's own answer is "
                "(word for word, or by Answer match), and the closest item is checked "
                "alone: the Acoustic check, when Bias recognition uses it, weighs your audio "
                "against that item by Accept when the answer is at least (“ban” written as "
                "“Bang” becomes “ban”), then the same judgement decides: Correct moves on.",
                "Những gì bạn nói được chấm với từng mục như đáp án của thẻ (đúng từng từ, "
                "hoặc bằng Khớp đáp án), và mục gần nhất được kiểm tra riêng: Kiểm tra âm "
                "học, khi Nghiêng phần nhận dạng dùng nó, đo âm thanh của bạn với mục đó theo "
                "Chấp nhận khi đáp án có khả năng ít nhất (“ban” bị chép thành “Bang” sẽ "
                "thành “ban”), rồi cùng cách chấm đó quyết định: Correct thì qua thẻ.",
            ),
            Text(
                "Typed items have no audio: the judgement alone decides.",
                "Mục được gõ không có âm thanh: chỉ cách chấm đó quyết định.",
            ),
            Text(
                "Another word: a tooltip says what was heard, and it listens again.",
                "Từ khác: một tooltip cho biết đã nghe gì, và nó nghe tiếp.",
            ),
        ),
        watch_out=Text(
            "A blank field has no items: then only “done” moves on.",
            "Field trống thì không có mục: khi đó chỉ “done” qua thẻ.",
        ),
    ),
)
#: The tick on the items' row: their blocks on the card fold until it moves on.
HIDE_ITEMS = Field(
    False,
    per_note_type=True,
    scoped_only=True,
    title=Text("Hide", "Ẩn"),
    inline_with="done_hide_seconds",
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    # Drawn on the items' row (their ``companion``), shown while it is.
    requires="done_items",
    description=Help(
        what=Text(
            "As soon as the back asks for an item (listening starts or the typing bar opens, "
            "after the verdict, the card's audio and Say it again), each listed field's block "
            "on the card folds into a small “Show <field>” button. It opens by itself after the "
            "seconds set beside it (3 by default); click it to see the block sooner.",
            "Ngay khi mặt sau hỏi một mục (bắt đầu nghe hoặc thanh gõ mở ra, sau lời nhận "
            "xét, audio của thẻ và Hãy nói lại), khối của mỗi field đã liệt kê trên thẻ thu "
            "lại thành một nút nhỏ “Hiện <field>”. Nó tự mở ra sau số giây đặt "
            "bên cạnh (mặc định 3); bấm vào để xem sớm hơn.",
        ),
        why=Text(
            "Recall the items yourself instead of reading them off the card.",
            "Tự nhớ ra các mục thay vì đọc chúng trên thẻ.",
        ),
        details=(
            Text(
                "A right item, the answer given after Tries at most, or leaving the card shows "
                "them all again.",
                "Một mục đúng, đáp án được đưa ra sau Số lần thử tối đa, hoặc rời thẻ sẽ hiện "
                "lại tất cả.",
            ),
            Text(
                "It works on any note type: Omnia finds the field on the back of the card and "
                "marks it in the card template, which changes nothing else on the card. A field "
                "shown in several places hides in all of them, with one button.",
                "Dùng được cho mọi note type: Omnia tự tìm field ở mặt sau và đánh dấu nó trong "
                "card template, ngoài ra thẻ không thay đổi gì. Field xuất hiện ở nhiều chỗ thì "
                "ẩn ở tất cả, với một nút.",
            ),
        ),
        watch_out=Text(
            "A field the card shows only through its front side or a script cannot be hidden; "
            "a line under the list says so.",
            "Field mà thẻ chỉ hiện qua mặt trước hoặc một script thì không ẩn được; một dòng "
            "dưới danh sách cho biết điều đó.",
        ),
    ),
)
#: How long they stay folded, on the same row beside the tick.
HIDE_SECONDS = Field(
    3,
    per_note_type=True,
    scoped_only=True,
    ge=1,
    le=60,
    title=Text("Seconds to recall them", "Số giây để tự nhớ"),
    unit=Text("s to recall them", "giây để tự nhớ"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires="done_hide_items",
    description=Help(
        what=Text(
            "How long the items stay hidden once the back asks for one; then they show by "
            "themselves.",
            "Các mục được ẩn bao lâu kể từ khi mặt sau hỏi một mục; sau đó chúng tự hiện ra.",
        ),
        why=Text(
            "Long enough to try from memory, short enough not to hold up the review.",
            "Đủ lâu để thử nhớ lại, đủ ngắn để không làm chậm buổi ôn.",
        ),
    ),
)
TRIES = Field(
    3,
    per_note_type=True,
    ge=0,
    le=10,
    title=Text("Tries at most", "Số lần thử tối đa"),
    unit=Text("tries", "lần"),
    off_label=Text("No limit", "Không giới hạn"),
    on_value=3,
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    description=Help(
        what=Text(
            "How many words that name no item before the back gives the answer and moves "
            "on; 0 is no limit.",
            "Bao nhiêu từ không phải mục nào trước khi mặt sau đưa ra đáp án và qua thẻ; 0 "
            "là không giới hạn.",
        ),
        why=Text(
            "An item you cannot recall does not keep you on the card.",
            "Mục bạn không nhớ ra sẽ không giữ bạn lại mãi ở thẻ.",
        ),
        details=Text(
            "With Say the result and the item on, it says “The answer is” and the first "
            "item's sound first; typed, the first item is shown against what you typed.",
            "Khi bật Đọc kết quả và mục, nó nói “The answer is” và âm thanh của mục đầu "
            "tiên trước; khi gõ, mục đầu tiên được so với những gì bạn gõ.",
        ),
        watch_out=Text(
            "A silence, or a noise with no words, is no try.",
            "Im lặng, hoặc tiếng ồn không có lời, không tính là một lần thử.",
        ),
    ),
)
WORD_FORMS = Field(
    True,
    per_note_type=True,
    title=Text("Other forms of a word count", "Dạng khác của từ cũng tính"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    description=Help(
        what=Text(
            "Saying “disturbed” counts for the item “disturb”.",
            "Nói “disturbed” cũng được tính cho mục “disturb”.",
        ),
        why=Text(
            "Naming one more word is practice: it can be judged more loosely than the "
            "card's own answer.",
            "Nói thêm một từ là để luyện: có thể chấm thoáng hơn đáp án của thẻ.",
        ),
        details=Text(
            "Only for the items. The card's answer follows Reduce words to their stem.",
            "Chỉ áp dụng cho các mục. Đáp án của thẻ theo cài đặt Đưa về từ gốc.",
        ),
    ),
)
WORD_TOO = Field(
    True,
    per_note_type=True,
    title=Text("“done” moves on too", "“done” cũng qua thẻ"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    description=Help(
        what=Text(
            "On a card with items to say, the word “done” moves on as well.",
            "Trên thẻ có mục để nói, từ “done” cũng qua thẻ.",
        ),
        why=Text(
            "Off: you must say an item to go on, so every card ends with one more "
            "answer said aloud.",
            "Tắt: bạn phải nói một mục mới qua thẻ được, nên thẻ nào cũng kết thúc "
            "bằng thêm một đáp án nói thành tiếng.",
        ),
        details=Text(
            "A card with no items always listens for “done”; after Say it again runs "
            "out of tries, “next” always moves on.",
            "Thẻ không có mục luôn nghe “done”; sau khi Nói lại hết lượt thử, “next” "
            "luôn qua thẻ.",
        ),
    ),
)
#: Drawn as two tabs, Manual | Auto, like the view switch of the row it sits under: it has no
#: ``choice_help``, which would draw each option as a card with its line. What each one does is
#: said behind the row's ⓘ instead.
MODE = Field(
    AUTO,
    per_note_type=True,
    title=Text("Mode on the answer", "Chế độ ở đáp án"),
    choices=MODES,
    choice_labels=MODE_LABELS,
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
    requires=_ON,
    description=Help(
        what=Text(
            "How a “done” (or an item) is listened for on the back of the card.",
            "“done” (hoặc một mục) được nghe ở mặt sau của thẻ thế nào.",
        ),
        why=Text(
            "Auto lets you review hands-free; Manual listens only after you press.",
            "Tự động cho bạn ôn rảnh tay; Thủ công chỉ nghe sau khi bạn nhấn.",
        ),
        details=(
            Text(
                "Manual: on the back, press the record shortcut or the 🎤 once; then it "
                "listens until it hears “done” (or an item).",
                "Thủ công: ở mặt sau, nhấn phím ghi âm hoặc nút 🎤 một lần; sau đó nó "
                "nghe tới khi nghe thấy “done” (hoặc một mục).",
            ),
            Text(
                "Auto (hands-free): it listens once the back's audio ends and Start "
                "listening after (the row under it) has passed, until it hears “done” "
                "(or an item).",
                "Tự động (rảnh tay): nó tự nghe khi audio của mặt sau phát xong và qua "
                "Bắt đầu nghe sau (dòng ngay dưới), tới khi nghe thấy “done” (hoặc một "
                "mục).",
            ),
            Text(
                "While the Pronunciation check is open, it does not listen; closing it "
                "listens again.",
                "Khi Kiểm tra phát âm đang mở, nó không nghe; đóng lại thì nó nghe tiếp.",
            ),
        ),
        watch_out=Text(
            "Auto waits for all of the back's own audio to end; a “done” (or an item) "
            "said while it still plays does not count.",
            "Tự động chờ toàn bộ audio của mặt sau phát xong; nói “done” (hoặc một mục) "
            "khi audio còn phát thì không được tính.",
        ),
    ),
)
#: How this computer answers the items: said, or typed in a bar under the card (TODO 78).
VOICE = "voice"
KEYBOARD = "keyboard"
ANSWERED_BY = (VOICE, KEYBOARD)
#: Two tabs, Voice | Keyboard, as Mode on the answer (no ``choice_help``). This
#: computer's, like the microphone (``per_machine``): the office types, home speaks.
ANSWER_BY = Field(
    VOICE,
    per_machine=True,
    title=Text("Answer the items by", "Trả lời các mục bằng"),
    choices=ANSWERED_BY,
    choice_labels={
        VOICE: Text("Voice", "Giọng"),
        KEYBOARD: Text("Keyboard", "Bàn phím"),
    },
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    description=Help(
        what=Text(
            "Whether you say “done” (or an item) on the back of the card, or type it in a "
            "bar under the card, on this computer only.",
            "Bạn nói “done” (hoặc một mục) ở mặt sau của thẻ, hay gõ nó vào một thanh dưới "
            "thẻ, chỉ trên máy tính này.",
        ),
        why=Text(
            "Speak at home, type in the office, with the same cards. Each round has its own: "
            "type a synonym, then say an antonym.",
            "Nói khi ở nhà, gõ khi ở văn phòng, với cùng các thẻ. Mỗi lượt chọn riêng: gõ một từ "
            "đồng nghĩa, rồi nói một từ trái nghĩa.",
        ),
        details=(
            Text(
                "Keyboard: the bar appears when it would start listening, with the keys "
                "it needs; Enter checks what you typed as a spoken item would be checked, "
                "and shows it letter by letter against the closest item.",
                "Bàn phím: thanh gõ hiện ra lúc lẽ ra nó bắt đầu nghe, và nhận các phím; "
                "Enter kiểm tra những gì bạn gõ như một mục được nói, và so từng chữ với "
                "mục gần nhất.",
            ),
            Text(
                "Esc gives the keys back to Anki; click the bar to type again.",
                "Esc trả các phím lại cho Anki; bấm vào thanh để gõ tiếp.",
            ),
            Text(
                "Switch the round being asked at once with the ⌨ button in Anki's bottom bar, "
                "or its shortcut.",
                "Đổi ngay cho lượt đang hỏi bằng nút ⌨ ở thanh dưới cùng của Anki, hoặc phím "
                "tắt của nó.",
            ),
        ),
        watch_out=Text(
            "Keyboard never opens the microphone on the back; the question and When the "
            "answer is wrong: say it again still listen.",
            "Bàn phím không bao giờ mở micro ở mặt sau; câu hỏi và Khi trả lời sai: nói lại "
            "vẫn nghe như cũ.",
        ),
    ),
)
OVER_AUDIO = Field(
    False,
    per_note_type=True,
    title=Text(
        "Answer while the card's audio plays",
        "Trả lời trong lúc audio của thẻ đang phát",
    ),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    status_from=RoundOverlapLine("done_answer_by", KEYBOARD),
    description=Help(
        what=Text(
            "The round starts at once, while the back's own audio still plays.",
            "Lượt này bắt đầu ngay, trong lúc audio của mặt sau còn đang phát.",
        ),
        why=Text(
            "No wait: answer as soon as you know the word.",
            "Không phải chờ: trả lời ngay khi bạn biết từ đó.",
        ),
        details=(
            Text(
                "The audio is never stopped, and Omnia says nothing over it: what it would say "
                "passes in silence, in its usual time, and ✓ or ✗ shows.",
                "Audio không bao giờ bị dừng, và Omnia không nói gì đè lên nó: những gì nó định "
                "nói trôi qua trong im lặng, đúng thời gian thường lệ, và ✓ hoặc ✗ hiện ra.",
            ),
            Text(
                "After the last round the card moves on once its audio has ended.",
                "Sau lượt cuối, thẻ chỉ qua khi audio của nó đã phát xong.",
            ),
        ),
        watch_out=Text(
            "Said, it needs headphones the microphone cannot hear; typed, it works on speakers too.",
            "Khi nói, cần tai nghe để micro không thu tiếng thẻ; khi gõ, dùng loa ngoài cũng được.",
        ),
    ),
)
ANSWER_BY_SHORTCUT = Field(
    "Ctrl+Shift+V",
    title=Text(
        "Shortcut to switch voice / keyboard", "Phím tắt đổi giọng nói / bàn phím"
    ),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
    requires=_ON,
    renders_as="shortcut",
    description=Help(
        what=Text(
            "Switches Answer the items by between Voice and Keyboard for the round being asked "
            "(round 1 on the question), as the ⌨ button in Anki's bottom bar does (reviewer "
            "only).",
            "Đổi Trả lời các mục bằng giữa Giọng nói và Bàn phím cho lượt đang hỏi (lượt 1 khi "
            "ở câu hỏi), như nút ⌨ ở thanh dưới cùng của Anki (chỉ trong màn hình ôn).",
        ),
        why=Text(
            "One key when you move from home to the office.",
            "Một phím khi bạn chuyển từ nhà tới văn phòng.",
        ),
        watch_out=Text(
            "One that Anki or another add-on already uses is not bound; you are told why.",
            "Phím mà Anki hoặc add-on khác đã dùng sẽ không được gán; bạn sẽ được báo lý "
            "do.",
        ),
    ),
)
LISTEN_AFTER = Field(
    0.25,
    per_note_type=True,
    ge=0.0,
    le=10.0,
    step=0.25,
    title=Text("Start listening after", "Bắt đầu nghe sau"),
    unit=_SECONDS,
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
    requires=_IN_AUTO,
    description=Help(
        what=Text(
            "The wait between the end of all the back's own audio (or the back "
            "appearing, when it has none) and listening for “done” (or an item).",
            "Khoảng chờ từ khi toàn bộ audio của mặt sau phát xong (hoặc khi mặt sau "
            "hiện ra, nếu không có audio) tới khi bắt đầu nghe “done” (hoặc một mục).",
        ),
        why=Text(
            "Time to read the answer before it listens.",
            "Thời gian để đọc đáp án trước khi nó bắt đầu nghe.",
        ),
        example=Text(
            "0.25 s: it listens a quarter of a second after the back's audio ends.",
            "0,25 giây: nó bắt đầu nghe 0,25 giây sau khi audio mặt sau phát xong.",
        ),
    ),
)
END_SILENCE = Field(
    0.8,
    per_note_type=True,
    ge=0.5,
    le=3.0,
    title=Text("End after a pause of", "Kết thúc sau khi ngừng nói"),
    unit=_SECONDS,
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
    requires=_ON,
    description=Help(
        what=Text(
            "A pause this long after you speak ends the take, and it is checked for "
            "“done” (or an item).",
            "Ngừng nói lâu bằng khoảng này thì lượt nói kết thúc, và được kiểm tra "
            "xem có “done” (hoặc một mục) không.",
        ),
        why=Text(
            "Short enough to move on quickly, long enough not to cut you off.",
            "Đủ ngắn để qua thẻ nhanh, đủ dài để không cắt ngang bạn.",
        ),
        watch_out=Text(
            "A take lasts 3 s at most.",
            "Mỗi lượt dài tối đa 3 giây.",
        ),
    ),
)
SENSITIVITY = Field(
    MEDIUM,
    per_note_type=True,
    title=Text(
        "How loud “done” or an item must be", "Độ to cần để nghe “done” hoặc một mục"
    ),
    choices=SENSITIVITIES,
    choice_labels={
        LOW: Text("Low", "Thấp"),
        MEDIUM: Text("Medium", "Vừa"),
        HIGH: Text("High", "Cao"),
    },
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
    requires=_ON,
    description=Help(
        what=Text(
            "How loud you must speak for a “done” (or an item) to be heard.",
            "Bạn phải nói to tới mức nào thì “done” (hoặc một mục) mới được nghe.",
        ),
        why=Text(
            "Match it to the room, so noise is not taken for speech.",
            "Chỉnh theo phòng, để tiếng ồn không bị coi là lời nói.",
        ),
        example=Text(
            "Low: a noisy room; High: a quiet voice in a quiet room.",
            "Thấp: phòng ồn; Cao: giọng nhỏ trong phòng yên tĩnh.",
        ),
    ),
)
IDLE_MINUTES = Field(
    5,
    per_note_type=True,
    ge=1,
    le=60,
    title=Text("Turn the mic off if you’re away for", "Tắt micro nếu bạn vắng mặt quá"),
    unit=Text("min", "phút"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
    requires=_ON,
    description=Help(
        what=Text(
            "If you say nothing at all for this long (you walked away), the back stops "
            "listening and turns the microphone off.",
            "Nếu bạn không nói gì trong suốt khoảng này (bạn đã rời đi), mặt sau ngừng nghe "
            "và tắt micro.",
        ),
        why=Text(
            "The microphone does not stay open while nobody is there.",
            "Micro không mở mãi khi không có ai ở đó.",
        ),
        details=(
            Text(
                "Not the same as End after a pause of: that ends one take a moment (0.8 s "
                "by default) after you stop speaking. Until you speak, the back keeps "
                "listening quietly; this is how long it keeps doing so with nothing said.",
                "Khác với Kết thúc sau khi ngừng nói: cài đặt đó kết thúc một lần nghe ngay "
                "(mặc định 0,8 giây) sau khi bạn ngừng nói. Khi bạn chưa nói, mặt sau vẫn lặng lẽ nghe tiếp; đây là "
                "thời gian nó nghe như vậy mà không ai nói gì.",
            ),
            Text(
                "Each time you speak it starts counting again. It listens again once you "
                "press the 🎤 or the record shortcut.",
                "Mỗi lần bạn nói, nó đếm lại từ đầu. Nó nghe lại khi bạn nhấn nút 🎤 hoặc "
                "phím ghi âm.",
            ),
        ),
    ),
)
#: "Answer panel": how much of the panel drawn on the back after a spoken answer shows, first
#: on the "Your answer" sub-tab. A plain ``str`` with ``choices`` (ADR-010): an unknown value
#: draws the full panel (:class:`~...panel.view.VoiceView`).
FULL = "full"
COMPACT = "compact"
OFF = "off"
PANELS = (FULL, COMPACT, OFF)
ANSWER_PANEL = Field(
    FULL,
    per_note_type=True,
    title=Text("Answer panel", "Khung câu trả lời"),
    choices=PANELS,
    choice_labels={
        FULL: Text("Full", "Đầy đủ"),
        COMPACT: Text("Compact", "Gọn"),
        OFF: Text("Off", "Tắt"),
    },
    section=LISTENING,
    view=ON_THE_ANSWER,
    description=Help(
        what=Text(
            "How much of your spoken answer's result the back of the card shows, under the "
            "answer.",
            "Mặt sau của thẻ hiện bao nhiêu phần kết quả câu trả lời nói của bạn, bên dưới "
            "đáp án.",
        ),
        why=Text(
            "Keep the back of the card clean once you trust the check.",
            "Giữ mặt sau của thẻ gọn gàng khi bạn đã tin cách chấm.",
        ),
        example=(
            Text(
                "Full: You said, the key phrases with ✓ and ✗, the meaning line, the "
                "acoustic check's line and the AI feedback.",
                "Đầy đủ: Bạn đã nói, các cụm từ khóa với ✓ và ✗, dòng độ gần nghĩa, dòng "
                "của kiểm tra âm thanh và nhận xét của AI.",
            ),
            Text(
                "Compact: only You said: “…” and ✓ Correct, ✗ Not quite or No answer; with "
                "Ask the AI for feedback on, More opens the full panel.",
                "Gọn: chỉ Bạn đã nói: “…” và ✓ Đúng, ✗ Chưa đúng hoặc Không có câu trả lời; "
                "khi bật Nhờ AI nhận xét, Xem thêm mở khung đầy đủ.",
            ),
            Text(
                "Off: no panel, and the AI is not asked for feedback.",
                "Tắt: không có khung, và không nhờ AI nhận xét.",
            ),
        ),
        watch_out=Text(
            "Compact and Off only hide lines: the spoken verdict, the grade and moving on "
            "work as before, and a card template that draws the result itself still gets it.",
            "Gọn và Tắt chỉ ẩn bớt dòng: câu đọc kết quả, điểm và việc qua thẻ vẫn hoạt động "
            "như trước, và card template tự vẽ kết quả vẫn nhận được nó.",
        ),
    ),
)
#: "When the answer is right: move on", "When the answer is wrong: say it again" and its
#: tries: what the back does after the spoken verdict (TODO 48).
MOVE_ON_WHEN_RIGHT = Field(
    False,
    per_note_type=True,
    title=Text("When the answer is right: move on", "Khi trả lời đúng: qua thẻ"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    description=Help(
        what=Text(
            "When your spoken answer was right, the card moves on by itself once the "
            "verdict and the card's audio have played.",
            "Khi câu trả lời nói của bạn đúng, thẻ tự qua khi câu đọc kết quả và audio "
            "của thẻ đã phát xong.",
        ),
        why=Text(
            "Review hands-free: a right answer needs no key press.",
            "Ôn rảnh tay: trả lời đúng thì không cần nhấn phím.",
        ),
        example=Text(
            "You say “pounce” for pounce: “Correct”, the card's audio, then the next "
            "card.",
            "Bạn nói “pounce” cho pounce: “Correct”, audio của thẻ, rồi thẻ tiếp theo.",
        ),
        details=(
            Text(
                "Right is the spoken verdict's rule: every key phrase reached its match; "
                "a short answer said exactly as written.",
                "Đúng theo quy tắc của câu đọc kết quả: mọi cụm từ khóa đều đạt mức "
                "khớp; câu trả lời ngắn nói đúng như đáp án.",
            ),
            Text(
                "It moves on as Enter does: Good, or the grade Voice Answer measured "
                "(Grading Status › Grading order).",
                "Nó qua thẻ như nhấn Enter: Good, hoặc mức điểm Voice Answer đã đo "
                "(Grading Status › Thứ tự chấm).",
            ),
            Text(
                "Auto Flip is not paused: whichever moves on first wins.",
                "Auto Flip không bị tạm dừng: bên nào qua thẻ trước thì thắng.",
            ),
        ),
        watch_out=Text(
            "Off, the card stays after a right answer: Round 1 (“done” or an "
            "item) or a key moves it on. On, “done” is not listened for after a right "
            "answer.",
            "Khi tắt, thẻ ở lại sau câu trả lời đúng: Lượt 1 (“done” hoặc "
            "một mục) hoặc một phím sẽ qua thẻ. Khi bật, sau câu trả lời đúng sẽ không nghe "
            "“done”.",
        ),
    ),
)
SAY_AGAIN = Field(
    False,
    per_note_type=True,
    title=Text("When the answer is wrong: say it again", "Khi trả lời sai: nói lại"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    companion="say_again_overlap",
    description=Help(
        what=Text(
            "When your spoken answer was wrong, it listens for the answer again until you "
            "say it right or the tries run out.",
            "Khi câu trả lời nói của bạn sai, nó nghe lại đáp án cho tới khi bạn nói đúng "
            "hoặc hết số lần thử.",
        ),
        why=Text(
            "Practise the right answer at once, hands-free.",
            "Luyện ngay đáp án đúng, không cần tay.",
        ),
        example=Text(
            "You say “pounds” for pounce: “Not quite”; you say “pounce”: “Correct”, then "
            "the next card.",
            "Bạn nói “pounds” cho pounce: “Not quite”; bạn nói “pounce”: “Correct”, rồi "
            "thẻ tiếp theo.",
        ),
        details=(
            Text(
                "Each try is checked as your first answer was; the card keeps the grade "
                "of your first answer.",
                "Mỗi lần thử được kiểm tra như câu trả lời đầu tiên; thẻ giữ mức điểm của "
                "câu trả lời đầu tiên.",
            ),
            Text(
                "Between tries only the clip is said; the card's audio is not played "
                "again.",
                "Giữa các lần thử chỉ đọc câu ngắn; audio của thẻ không phát lại.",
            ),
            Text(
                "Said right, the card moves on by itself, whatever When the answer is right: "
                "move on says; with Stay on the card after saying it right, it stays.",
                "Nói lại đúng thì thẻ tự qua, dù Khi trả lời đúng: qua thẻ bật hay tắt; khi bật "
                "Ở lại thẻ sau khi nói lại đúng, thẻ ở lại.",
            ),
            Text(
                "Hovering the 🎤 says which try it is listening for: Try 2 of 3.",
                "Di chuột lên nút 🎤 cho biết nó đang nghe lần thử nào: Lần thử 2/3.",
            ),
            Text(
                "After the last try the card stays: Round 1, a key or Auto Flip "
                "moves it on.",
                "Sau lần thử cuối, thẻ ở lại: Lượt 1, một phím hoặc Auto Flip "
                "sẽ qua thẻ.",
            ),
        ),
        watch_out=Text(
            "“done” and the items are not listened for until it is over. If you said "
            "nothing at all, there is nothing to say again: it goes straight on.",
            "“done” và các mục không được nghe cho tới khi nó xong. Nếu bạn không nói gì thì "
            "không có gì để nói lại: nó đi thẳng tới bước sau.",
        ),
    ),
)
SAY_AGAIN_OVERLAP = Field(
    True,
    per_note_type=True,
    title=_WHILE_THE_AUDIO_PLAYS,
    section=LISTENING,
    view=ON_THE_ANSWER,
    requires="say_again_when_wrong",
    status_from=OverlapLine(),
    description=Help(
        what=Text(
            "The answer is listened for again while the back's own audio still plays, as "
            "soon as the back shows.",
            "Đáp án được nghe lại ngay khi mặt sau hiện ra, trong lúc audio của mặt sau còn "
            "đang phát.",
        ),
        why=Text(
            "No wait: say the answer again over the card's audio as soon as you know it.",
            "Không phải chờ: nói lại đáp án đè lên audio của thẻ ngay khi bạn biết.",
        ),
        details=(
            Text(
                "The card's audio is never stopped, and nothing is said over it: a wrong try "
                "shows ✗ on the 🎤 and counts toward Tries at most; a right one shows ✓.",
                "Audio của thẻ không bao giờ bị dừng, và không đọc gì đè lên nó: lần thử sai "
                "hiện ✗ trên nút 🎤 và được tính vào Số lần thử tối đa; lần đúng hiện ✓.",
            ),
            Text(
                "What comes next (Say a word to move on, or the next card) starts once the "
                "audio ends; a clip skipped meanwhile is not played later.",
                "Bước tiếp theo (Nói một từ để qua thẻ, hoặc thẻ tiếp theo) bắt đầu khi "
                "audio phát xong; câu đọc bị bỏ qua trong lúc đó không được phát lại sau.",
            ),
            Text(
                "R plays the audio again, and it keeps listening.",
                "R phát lại audio, và nó vẫn tiếp tục nghe.",
            ),
        ),
        watch_out=ONLY_WITH_HEADPHONES,
    ),
)
SAY_AGAIN_TRIES = Field(
    3,
    per_note_type=True,
    ge=0,
    le=10,
    title=Text("Tries at most", "Số lần thử tối đa"),
    unit=Text("tries", "lần"),
    off_label=Text("No limit", "Không giới hạn"),
    on_value=3,
    section=LISTENING,
    view=ON_THE_ANSWER,
    requires="say_again_when_wrong",
    description=Help(
        what=Text(
            "How many wrong tries before it stops listening; 0 is no limit.",
            "Số lần thử sai trước khi nó ngừng nghe; 0 là không giới hạn.",
        ),
        why=Text(
            "A card you cannot get right does not keep you on it.",
            "Thẻ bạn chưa nói đúng được sẽ không giữ bạn lại mãi.",
        ),
        example=Text(
            "3: after the third “Not quite” it goes on to Say a word to move on, or, with "
            "that off, the card waits for you.",
            "3: sau lần “Not quite” thứ ba, nó sang Nói một từ để qua thẻ, hoặc khi mục đó "
            "tắt, thẻ chờ bạn.",
        ),
        details=Text(
            "Saying nothing is no try: it listens again quietly.",
            "Không nói gì thì không tính là một lần thử: nó lặng lẽ nghe lại.",
        ),
    ),
)

# Its key keeps its first name, so what a learner has set is still read.
SAY_AGAIN_PRACTISE = Field(
    False,
    per_note_type=True,
    title=Text(
        "Stay on the card after saying it right", "Ở lại thẻ sau khi nói lại đúng"
    ),
    section=LISTENING,
    view=ON_THE_ANSWER,
    requires="say_again_when_wrong",
    description=Help(
        what=Text(
            "Once you say it again right, the card stays, so Say a word to move on can listen. "
            "Off, the card moves on by itself.",
            "Khi bạn đã nói lại đúng, thẻ ở lại, để Nói một từ để qua thẻ nghe tiếp. Khi tắt, "
            "thẻ tự qua.",
        ),
        why=Text(
            "Time to look at the card, or to say one of its items, before the next one.",
            "Có thời gian xem thẻ, hoặc nói một mục của nó, trước khi sang thẻ sau.",
        ),
        example=Text(
            "You say “bounce”: “Not quite”; “pounce”: “Correct”; then the 🎤 asks for an item.",
            "Bạn nói “bounce”: “Not quite”; “pounce”: “Correct”; rồi nút 🎤 mời nói một mục.",
        ),
        details=Text(
            "Said right once, the answer is never asked for again. With Say a word to move on "
            "off, the card waits for a key or Auto Flip.",
            "Nói đúng một lần là xong, nó không hỏi lại đáp án nữa. Khi tắt Nói một từ để qua "
            "thẻ, thẻ chờ một phím hoặc Auto Flip.",
        ),
    ),
)
