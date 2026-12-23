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
- "When the answer is wrong: say it again" and "Say a word to move on" each carry a tick box on their
  own row, "while the audio plays" (:data:`SAY_AGAIN_OVERLAP`, :data:`DONE_OVERLAP`; the form's
  ``companion``, TODO 77): listen while the back's own audio plays, when this computer's sound
  goes to headphones the microphone cannot hear (:class:`~.overlap.OverlapLine` says why not,
  greying the box).
- "On the answer" is split into three sub-tabs (:data:`VIEWS`' ``subtabs``, TODO 82): "Your
  answer" (the verdict, moving on after it, saying it again: no ``subtab=``), "Move on by
  voice" (``subtab=MOVE_ON``: "Say a word to move on", its rows and Speak aloud) and "Sounds"
  (``subtab=SOUNDS``: "Make missing sounds with TTS", with the Sound model row placed after
  it).
- Under "Say a word to move on" (:data:`ENABLED`), how it listens comes first: "Mode on the
  answer" (:data:`MODE`, two tabs, Manual | Auto) with Auto's "Start listening after"
  (:data:`LISTEN_AFTER`) under it, the rows both modes share (:data:`END_SILENCE`,
  :data:`SENSITIVITY`, :data:`IDLE_MINUTES`), then "Answer the items by" (:data:`ANSWER_BY`,
  two tabs, Voice | Keyboard, this computer's; TODO 78) and the key switching it
  (:data:`ANSWER_BY_SHORTCUT`); then what moves on (:data:`ITEMS`, its :data:`TRIES`, :data:`WORD_TOO`) and, under the items, "Speak aloud
  with the items" (:data:`ALOUD`, TODO 58) with "Ask for an item aloud" (:data:`ASK`, its wait
  on the same row, :data:`ASK_PAUSE`) and "Say the result and the item" (:data:`RESULT`, whose
  "Make missing sounds with TTS" is :data:`MAKE_SOUNDS`). The settings model declares them in that order, which is the form's.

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
)
from omnia.plugins.reviewing.voice_answer.matching.answer_source import AUTO, MODES

#: The views of the Mode row's switch: which side's listening rows are shown below it.
QUESTION = "question"
ANSWER = "answer"
#: The sub-tabs of "On the answer" (TODO 82): the first answer's result (the verdict, moving
#: on after it, saying it again; a row naming no ``subtab`` is here), moving on by a word, and
#: the items' sounds. Dimmed while the switch their rows are about is off.
YOUR_ANSWER = "your_answer"
MOVE_ON = "move_on"
SOUNDS = "sounds"
VIEWS = Views(
    {
        QUESTION: Text("On the question", "Ở câu hỏi"),
        ANSWER: Text("On the answer", "Ở đáp án"),
    },
    subtabs={
        ANSWER: {
            YOUR_ANSWER: SubTab(Text("Your answer", "Câu trả lời của bạn")),
            MOVE_ON: SubTab(
                Text("Move on by voice", "Qua thẻ bằng giọng nói"),
                switch="done_enabled",
            ),
            SOUNDS: SubTab(
                # The items' audio, not the pronunciation check's phoneme mode ("Âm").
                Text("Sounds", "Âm thanh"),  # i18n: keep
                switch="done_aloud",
            ),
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
    subtab=MOVE_ON,
    companion="done_overlap",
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
                "Only the word “done” and the listed items count, each matched like a short "
                "answer by Answer match (its strategy and Word match); nothing is graded "
                "from them.",
                "Chỉ từ “done” và các mục đã liệt kê được tính, mỗi mục được so như một "
                "đáp án ngắn bằng So khớp đáp án (cách so và Khớp từ); không có gì được "
                "chấm từ chúng.",
            ),
            Text(
                "Not after a right answer while When the answer is right: move on is on, "
                "nor after a wrong one while When the answer is wrong: say it again is on.",
                "Không dùng sau câu trả lời đúng khi bật Khi trả lời đúng: qua thẻ, cũng "
                "không dùng sau câu sai khi bật Khi trả lời sai: nói lại.",
            ),
        ),
    ),
)
DONE_OVERLAP = Field(
    False,
    per_note_type=True,
    title=_WHILE_THE_AUDIO_PLAYS,
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    status_from=OverlapLine(),
    description=Help(
        what=Text(
            "“done” or an item is listened for while the back's own audio still plays.",
            "“done” hoặc một mục được nghe ngay khi audio của mặt sau còn đang phát.",
        ),
        why=Text(
            "Move on without waiting for the card's audio to end.",
            "Qua thẻ mà không phải chờ audio của thẻ phát xong.",
        ),
        details=(
            Text(
                "Nothing is said over the card's audio: another word shows ✗ on the 🎤; the "
                "question asking for an item, and “Correct” with the item's sound, come once "
                "the audio ends.",
                "Không đọc gì đè lên audio của thẻ: từ khác hiện ✗ trên nút 🎤; câu hỏi một "
                "mục, và “Correct” cùng âm thanh của mục, đến khi audio phát xong.",
            ),
            Text(
                "R plays the audio again, and it keeps listening.",
                "R phát lại audio, và nó vẫn tiếp tục nghe.",
            ),
        ),
        watch_out=ONLY_WITH_HEADPHONES,
    ),
)
ITEMS = Field(
    default_factory=list,
    per_note_type=True,
    scoped_only=True,
    title=Text("Fields whose items move on", "Field có mục để qua thẻ"),
    renders_as="item_sources",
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
                "language) and matched as a short answer is.",
                "Mỗi field được tách thành các mục theo quy tắc của nó (Tự động, một "
                "mẫu hoặc Python của bạn), như Memory Stages đọc các mục tiêu; một mục "
                "được nghe theo ngôn ngữ của chính nó (tiếng Anh hoặc tiếng Việt, nếu "
                "không thì theo ngôn ngữ đáp án của thẻ) và so khớp như một câu trả lời "
                "ngắn.",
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
#: "Speak aloud with the items", under the items (TODO 58): what the back says about them
#: (``listening.items_aloud``), its two children hidden while it is off.
_ALOUD = "done_aloud"
ALOUD = Field(
    False,
    per_note_type=True,
    title=Text("Speak aloud with the items", "Đọc thành tiếng cùng các mục"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    description=Help(
        what=Text(
            "On the back of a card with items to say, a voice speaks too: it asks for an "
            "item, and says whether yours was right.",
            "Ở mặt sau của thẻ có mục để nói, một giọng đọc cũng lên tiếng: nó hỏi một mục, "
            "và cho biết mục bạn nói có đúng không.",
        ),
        why=Text(
            "Review without looking: you hear what to say, and hear the word said back.",
            "Ôn mà không cần nhìn: bạn nghe điều cần nói, và nghe lại từ vừa nói.",
        ),
        details=Text(
            "Pick what it says below: Ask for an item aloud, Say the result and the item, "
            "or both.",
            "Chọn những gì nó nói ở bên dưới: Hỏi một mục thành tiếng, Đọc kết quả và mục, "
            "hoặc cả hai.",
        ),
        watch_out=Text(
            "Only on a card whose note has items in Fields whose items move on.",
            "Chỉ trên thẻ mà note có mục trong Field có mục để qua thẻ.",
        ),
    ),
)
ASK = Field(
    False,
    per_note_type=True,
    title=Text("Ask for an item aloud", "Hỏi một mục thành tiếng"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ALOUD,
    inline_with="done_aloud_ask_pause_seconds",
    inline_joiner=Text("then wait", "rồi chờ"),
    description=Help(
        what=Text(
            "Before it listens for an item, a voice asks for one by its fields' names: “Say "
            "a synonym, or an antonym, or done, to move on”.",
            "Trước khi nghe một mục, một giọng đọc hỏi mục đó theo tên các field: “Say a "
            "synonym, or an antonym, or done, to move on”.",
        ),
        why=Text(
            "You know what to say without looking at the screen.",
            "Bạn biết cần nói gì mà không phải nhìn màn hình.",
        ),
        details=(
            Text(
                "Half a second after the card's audio, the question, then the wait on this "
                "row (0.3 s by default), then it listens.",
                "Nửa giây sau audio của thẻ, câu hỏi, rồi khoảng chờ trên dòng này (mặc định "
                "0,3 giây), rồi nó nghe.",
            ),
            Text(
                "It asks once on each back: after a word it heard, it listens again without "
                "asking (half a second after a clip such as “Incorrect”).",
                "Nó chỉ hỏi một lần ở mỗi mặt sau: sau một từ nó đã nghe thấy, nó nghe lại mà "
                "không hỏi (nửa giây sau một câu đọc như “Incorrect”).",
            ),
            Text(
                "A field is named only when the note has items in it, and “or done” only "
                "while “done” moves on.",
                "Một field chỉ được nêu khi note có mục trong đó, và “or done” chỉ khi “done” "
                "còn qua thẻ.",
            ),
            Text(
                "Each wording is spoken once by Voice Answer's Sound model (the first row under "
                "Speak aloud with the items), a little faster than normal, and kept on this "
                "computer.",
                "Mỗi câu hỏi được đọc một lần bằng Model âm thanh của Voice Answer (dòng đầu "
                "dưới Đọc thành tiếng cùng các mục), nhanh hơn bình thường một chút, và được "
                "giữ trên máy tính này.",
            ),
        ),
        watch_out=Text(
            "It replaces Start listening after: the wait is the half second, the question "
            "and the wait on this row.",
            "Nó thay cho Bắt đầu nghe sau: khoảng chờ là nửa giây, câu hỏi và khoảng chờ "
            "trên dòng này.",
        ),
    ),
)
ASK_PAUSE = Field(
    0.3,
    per_note_type=True,
    ge=0.0,
    le=5.0,
    step=0.1,
    title=Text("Wait after asking", "Chờ sau khi hỏi"),
    unit=_SECONDS,
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires="done_aloud_ask",
    description=Help(
        what=Text(
            "The wait between the end of the question and listening.",
            "Khoảng chờ từ khi câu hỏi đọc xong tới khi bắt đầu nghe.",
        ),
        why=Text(
            "Time to think of an item before it listens.",
            "Thời gian để nghĩ ra một mục trước khi nó nghe.",
        ),
    ),
)
RESULT = Field(
    False,
    per_note_type=True,
    title=Text("Say the result and the item", "Đọc kết quả và mục"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ALOUD,
    description=Help(
        what=Text(
            "After you say an item: “Correct”, then that item's own sound, then the next "
            "card. After another word: “Incorrect”, and it listens again.",
            "Sau khi bạn nói một mục: “Correct”, rồi âm thanh của chính mục đó, rồi thẻ "
            "tiếp theo. Sau một từ khác: “Incorrect”, và nó nghe lại.",
        ),
        why=Text(
            "Hear the word said right once more before you go on.",
            "Nghe từ đó được đọc đúng thêm một lần trước khi qua thẻ.",
        ),
        example=Text(
            "On brave you say “courageous”: “Correct”, “courageous”, the next card.",
            "Ở brave bạn nói “courageous”: “Correct”, “courageous”, thẻ tiếp theo.",
        ),
        details=(
            Text(
                "An item's sound is the media file _omnia_tts_<item>.mp3: the item in "
                "lowercase, its spaces as _, and characters a file name cannot hold left "
                "out; letters with accents stay (“Dũng cảm” is _omnia_tts_dũng_cảm.mp3).",
                "Âm thanh của một mục là file media _omnia_tts_<mục>.mp3: mục viết thường, "
                "dấu cách thành _, bỏ các ký tự mà tên file không chứa được; chữ có dấu "
                "được giữ (“Dũng cảm” là _omnia_tts_dũng_cảm.mp3).",
            ),
            Text(
                "One name for all of Omnia, whatever the note type: every note with that word "
                "plays the same file, kept in the collection's media folder, so it syncs.",
                "Một tên chung cho cả Omnia, dù là note type nào: mọi note có từ đó phát cùng "
                "một file, nằm trong thư mục media của bộ sưu tập, nên được đồng bộ.",
            ),
            Text(
                "There is a short pause before and after the item's sound; the card moves on "
                "only once it has played.",
                "Có một khoảng dừng ngắn trước và sau âm thanh của mục; thẻ chỉ qua khi nó đã "
                "phát xong.",
            ),
        ),
        watch_out=Text(
            "No such file, and Make missing sounds with TTS off: no sound, and the card "
            "still moves on.",
            "Không có file đó, và Tạo âm thanh còn thiếu bằng TTS đang tắt: không có âm "
            "thanh, và thẻ vẫn qua.",
        ),
    ),
)
MAKE_SOUNDS = Field(
    False,
    per_note_type=True,
    title=Text("Make missing sounds with TTS", "Tạo âm thanh còn thiếu bằng TTS"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=SOUNDS,
    requires="done_aloud_result",
    description=Help(
        what=Text(
            "An item with no sound yet is spoken by the Sound model (the first row under Speak "
            "aloud with the items), saved as "
            "_omnia_tts_<item>.mp3 in the media folder, then played.",
            "Mục chưa có âm thanh được đọc bằng Model âm thanh (dòng đầu dưới Đọc thành tiếng "
            "cùng các mục), lưu thành "
            "_omnia_tts_<mục>.mp3 trong thư mục media, rồi được phát.",
        ),
        why=Text(
            "Every item gets its own sound, made once.",
            "Mục nào cũng có âm thanh riêng, chỉ tạo một lần.",
        ),
        details=Text(
            "Spoken in the item's own language: English or Vietnamese, else the card's "
            "answer language.",
            "Được đọc theo ngôn ngữ của chính mục đó: tiếng Anh hoặc tiếng Việt, nếu không "
            "thì theo ngôn ngữ đáp án của thẻ.",
        ),
        watch_out=Text(
            "A new sound takes a moment and one request to the Sound model; if it fails, "
            "the card moves on without it.",
            "Một âm thanh mới mất một lúc và một request tới Model âm thanh; nếu không tạo "
            "được, thẻ vẫn qua mà không có nó.",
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
    subtab=MOVE_ON,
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
            "Speak at home, type in the office, with the same cards.",
            "Nói khi ở nhà, gõ khi ở văn phòng, với cùng các thẻ.",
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
                "Switch at once with the ⌨ button in Anki's bottom bar, or its shortcut.",
                "Đổi ngay bằng nút ⌨ ở thanh dưới cùng của Anki, hoặc phím tắt của nó.",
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
ANSWER_BY_SHORTCUT = Field(
    "Ctrl+Shift+V",
    title=Text(
        "Shortcut to switch voice / keyboard", "Phím tắt đổi giọng nói / bàn phím"
    ),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=_ON,
    renders_as="shortcut",
    description=Help(
        what=Text(
            "Switches Answer the items by between Voice and Keyboard, as the ⌨ button in "
            "Anki's bottom bar does (reviewer only).",
            "Đổi Trả lời các mục bằng giữa Giọng nói và Bàn phím, như nút ⌨ ở thanh dưới "
            "cùng của Anki (chỉ trong màn hình ôn).",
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
    subtab=MOVE_ON,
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
    subtab=MOVE_ON,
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
    subtab=MOVE_ON,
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
    subtab=MOVE_ON,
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
            "Off, the card stays after a right answer: Move on by voice (“done” or an "
            "item) or a key moves it on. On, “done” is not listened for after a right "
            "answer.",
            "Khi tắt, thẻ ở lại sau câu trả lời đúng: Qua thẻ bằng giọng nói (“done” hoặc "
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
            "When your spoken answer was wrong, or nothing was heard, it listens for the "
            "answer again until you say it right.",
            "Khi câu trả lời nói của bạn sai, hoặc không nghe thấy gì, nó nghe lại đáp án "
            "cho tới khi bạn nói đúng.",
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
                "move on says; Keep practising after saying it right keeps it instead.",
                "Nói lại đúng thì thẻ tự qua, dù Khi trả lời đúng: qua thẻ bật hay tắt; Tiếp "
                "tục luyện sau khi nói lại đúng thì giữ thẻ lại.",
            ),
            Text(
                "After the last try the card stays: Move on by voice, a key or Auto Flip "
                "moves it on.",
                "Sau lần thử cuối, thẻ ở lại: Qua thẻ bằng giọng nói, một phím hoặc Auto Flip "
                "sẽ qua thẻ.",
            ),
        ),
        watch_out=Text(
            "While it is on, “done” is not listened for after a wrong answer.",
            "Khi bật, sau câu trả lời sai sẽ không nghe “done”.",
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
            "3: after the third “Not quite” the card waits for you.",
            "3: sau lần “Not quite” thứ ba, thẻ chờ bạn.",
        ),
        details=Text(
            "Saying nothing is no try: it listens again quietly.",
            "Không nói gì thì không tính là một lần thử: nó lặng lẽ nghe lại.",
        ),
    ),
)

SAY_AGAIN_PRACTISE = Field(
    False,
    per_note_type=True,
    title=Text(
        "Keep practising after saying it right", "Tiếp tục luyện sau khi nói lại đúng"
    ),
    section=LISTENING,
    view=ON_THE_ANSWER,
    requires="say_again_when_wrong",
    description=Help(
        what=Text(
            "Once you say it again right, the card does not move on: say the answer again "
            "to practise its pronunciation, or say “done” (or an item) to move on. Off, "
            "the card moves on by itself once you say it right.",
            "Khi bạn đã nói lại đúng, thẻ không tự qua: hãy nói lại đáp án để luyện phát âm, "
            "hoặc nói “done” (hoặc một mục) để qua thẻ. Khi tắt, thẻ tự qua khi bạn nói lại "
            "đúng.",
        ),
        why=Text(
            "Repeat a word you just got wrong until it sounds right, then go on when you "
            "are ready.",
            "Lặp lại từ vừa nói sai cho tới khi phát âm chuẩn, rồi qua thẻ khi bạn sẵn sàng.",
        ),
        example=Text(
            "You say “pounds” for pounce: “Not quite”; “pounce”: “Correct”; “pounce” "
            "again: “Correct”; “done”: the next card.",
            "Bạn nói “pounds” cho pounce: “Not quite”; “pounce”: “Correct”; lại “pounce”: "
            "“Correct”; “done”: thẻ tiếp theo.",
        ),
        details=Text(
            "It does not depend on When the answer is right: move on. Tries at most counts "
            "only the misses before the first right one; Auto Flip waits while you practise.",
            "Nó không phụ thuộc Khi trả lời đúng: qua thẻ. Số lần thử tối đa chỉ tính các "
            "lần sai trước lần đúng đầu tiên; Auto Flip chờ trong lúc bạn luyện.",
        ),
    ),
)
