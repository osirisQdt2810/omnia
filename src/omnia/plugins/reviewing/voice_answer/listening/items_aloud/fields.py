"""The settings of "Speak aloud with the items", declared once (TODO 58, pure).

Under the items of "Say a word to move on" (:mod:`..answer_side.fields`): "Speak aloud with the
items" (:data:`ALOUD`) with "Ask for an item aloud" (:data:`ASK`, its wait on the same row,
:data:`ASK_PAUSE`) and "Say the result and the item" (:data:`RESULT`, whose "Make missing sounds
with TTS" is :data:`MAKE_SOUNDS`, on the "Sounds" sub-tab). Each is assigned to its key in Voice
Answer's settings model, and may differ per note type and per card.

New keys (ADR-010): an older build ignores them and says nothing of the items.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    BOTH_ROUNDS,
    ON_THE_ANSWER,
    SOUNDS,
)

#: Its rows show while "Say a word to move on" is on.
_ON = "done_enabled"
_SECONDS = Text("s", "giây")
#: "Speak aloud with the items", under the items (TODO 58): what the back says about them
#: (``listening.items_aloud``), its two children hidden while it is off.
_ALOUD = "done_aloud"
ALOUD = Field(
    False,
    per_note_type=True,
    title=Text("Speak aloud with the items", "Đọc thành tiếng cùng các mục"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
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
#: This note type's or card's own Sound model and voice, in place of Voice Answer's row.
OWN_SOUND_MODEL = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    stands_in_for="ai_presets.tts",
    title=Text("Sound model", "Model âm thanh"),
    renders_as="model_source",
    model_kind="tts",
    provider_key="own_sound_provider",
    mode_key="own_sound_mode",
    voice_key="own_sound_voice",
    offers_default=True,
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=SOUNDS,
    requires=_ALOUD,
    description=Help(
        what=Text(
            "The model, and its voice, that speaks the items of this note type (or card).",
            "Model, và giọng của nó, đọc các mục của note type (hoặc thẻ) này.",
        ),
        why=Text(
            "Give each note type the voice it needs: an American one for films, a British one "
            "for an exam.",
            "Cho mỗi note type giọng nó cần: giọng Mỹ cho phim, giọng Anh cho kỳ thi.",
        ),
        example=Text(
            "Edge TTS ▸ its model ▸ “English (UK) · Hollie · Female”.",
            "Edge TTS ▸ model của nó ▸ “English (UK) · Hollie · Female”.",
        ),
        details=(
            Text(
                "“Same as every note type” uses Voice Answer's Sound model.",
                "“Như mọi note type” dùng Model âm thanh của Voice Answer.",
            ),
            Text(
                "A voice picked here has sounds of its own, "
                "_omnia_tts_<item>@<voice>…: each item is spoken once more in it, the "
                "first time it is needed.",
                "Giọng chọn ở đây có âm thanh riêng, _omnia_tts_<mục>@<giọng>…: mỗi mục "
                "được đọc lại một lần bằng giọng đó, ở lần đầu cần tới.",
            ),
        ),
        watch_out=Text(
            "With Make missing sounds with TTS off, only sounds already made in that voice "
            "are heard.",
            "Khi Tạo âm thanh còn thiếu bằng TTS đang tắt, chỉ nghe được âm thanh đã tạo "
            "bằng giọng đó.",
        ),
    ),
)
#: The other halves of the choice above.
OWN_SOUND_PROVIDER = Field("", per_note_type=True, scoped_only=True)
OWN_SOUND_MODE = Field("", per_note_type=True, scoped_only=True)
OWN_SOUND_VOICE = Field("", per_note_type=True, scoped_only=True)
ASK = Field(
    False,
    per_note_type=True,
    title=Text("Ask for an item aloud", "Hỏi một mục thành tiếng"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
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
                "About a second after the card's audio, the question, then the wait on this "
                "row (0.3 s by default), then it listens.",
                "Khoảng một giây sau audio của thẻ, câu hỏi, rồi khoảng chờ trên dòng này "
                "(mặc định 0,3 giây), rồi nó nghe.",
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
            "It replaces Start listening after: the wait is that second, the question "
            "and the wait on this row.",
            "Nó thay cho Bắt đầu nghe sau: khoảng chờ là một giây đó, câu hỏi và khoảng chờ "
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
    subtab=BOTH_ROUNDS,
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
    subtab=BOTH_ROUNDS,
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
READ_BACK = Field(
    True,
    per_note_type=True,
    title=Text("Read the item back", "Đọc lại mục"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=BOTH_ROUNDS,
    requires="done_aloud_result",
    description=Help(
        what=Text(
            "After a right item, its own sound is played before the next card. Off: the result "
            "alone, then the next card.",
            "Sau một mục đúng, âm thanh của chính mục đó được phát trước khi qua thẻ. Tắt: chỉ "
            "báo kết quả, rồi qua thẻ.",
        ),
        why=Text(
            "Off is quicker when the card already says the word.",
            "Tắt thì nhanh hơn khi thẻ đã tự đọc từ đó.",
        ),
        example=Text(
            "Off, with a short tone: you say “courageous”, a high tone, the next card.",
            "Tắt, với tiếng báo ngắn: bạn nói “courageous”, một tiếng cao, thẻ tiếp theo.",
        ),
        details=Text(
            "Once Tries at most runs out, the answer is still read: you have not said it yet.",
            "Khi hết Số lần thử tối đa, đáp án vẫn được đọc: bạn chưa nói đúng nó.",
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
