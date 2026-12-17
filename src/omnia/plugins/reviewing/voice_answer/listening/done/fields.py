"""The settings of saying "done" on the answer side (under Listening & recognition), declared
once (pure).

Each field here is assigned to its key in Voice Answer's settings model
(:class:`~omnia.plugins.reviewing.voice_answer.config.VoiceAnswerSettings`), right after the
question's own listening rows, so the form draws them in that order while their words live
beside the listener they configure (:mod:`.listener`). Every one may differ per note type and
per card (``per_note_type=True``). On the form they are the "On the answer" view of the Mode
row's switch (:data:`VIEWS`, ``view=``); the question's rows are its "On the question" view.

New keys (ADR-010): an older build ignores them and never listens on the answer side.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.fields import Views
from omnia.core.intelligence.speech.listening.endpointing import (
    HIGH,
    LOW,
    MEDIUM,
    SENSITIVITIES,
)
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards import MODE_LABELS
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    MANUAL,
    MODES,
)

#: The views of the Mode row's switch: which side's listening rows are shown below it.
QUESTION = "question"
ANSWER = "answer"
VIEWS = Views(
    {
        QUESTION: Text("On the question", "Ở câu hỏi"),
        ANSWER: Text("On the answer", "Ở đáp án"),
    }
)
#: Declared on the question's own listening rows, and on these.
ON_THE_QUESTION = f"mode={QUESTION}"
_ON_THE_ANSWER = f"mode={ANSWER}"
_SECONDS = Text("s", "giây")
#: "Start listening after" acts only while "done" is listened for by itself.
_IN_AUTO = f"done_mode={AUTO}"
#: The other rows act in either mode (Manual listens the same way once pressed).
_ON = "done_enabled"

ENABLED = Field(
    False,
    per_note_type=True,
    title=Text("Say “done” to move on", "Nói “done” để qua thẻ"),
    section=LISTENING,
    view=_ON_THE_ANSWER,
    description=Text(
        "On the back of a card, saying “done” moves on exactly as Enter does: Good, unless a "
        "grade measured from your spoken answer replaces it (Grading Status › Grading order).\n"
        "• Only the word “done” counts, and nothing is graded from it.\n"
        "• Another word: a tooltip says what was heard, and it listens again until it hears "
        "“done” or you move on.\n"
        "• A key press works as always.",
        "Ở mặt sau của thẻ, nói “done” sẽ qua thẻ y như nhấn Enter: Good, trừ khi một mức "
        "điểm đã đo từ câu trả lời nói của bạn thay thế nó (Grading Status › Thứ tự chấm).\n"
        "• Chỉ từ “done” được tính, và không có gì được chấm từ nó.\n"
        "• Từ khác: một tooltip cho biết đã nghe gì, và nó nghe tiếp tới khi nghe thấy “done” "
        "hoặc bạn qua thẻ.\n"
        "• Nhấn phím vẫn hoạt động như thường.",
    ),
)
MODE = Field(
    AUTO,
    per_note_type=True,
    title=Text("Mode on the answer", "Chế độ ở đáp án"),
    choices=MODES,
    choice_labels=MODE_LABELS,
    choice_help={
        MANUAL: Text(
            "On the back, press the record shortcut or the 🎤 once; then it listens until "
            "it hears “done”",
            "Ở mặt sau, nhấn phím ghi âm hoặc nút 🎤 một lần; sau đó nó nghe tới khi nghe "
            "thấy “done”",
        ),
        AUTO: Text(
            "Listens once the back's audio ends and Start listening after has passed, until "
            "it hears “done”",
            "Tự nghe khi audio của mặt sau phát xong và qua Bắt đầu nghe sau, tới khi nghe "
            "thấy “done”",
        ),
    },
    section=LISTENING,
    view=_ON_THE_ANSWER,
    requires=_ON,
    description=Text(
        "How a “done” is listened for on the back of the card.\n"
        "• Auto waits for all of the back's own audio to end; a “done” said while it still "
        "plays does not count.\n"
        "• While the Pronunciation check is open, it does not listen; closing it listens "
        "again.",
        "“done” được nghe ở mặt sau của thẻ thế nào.\n"
        "• Tự động chờ toàn bộ audio của mặt sau phát xong; nói “done” khi audio còn phát thì "
        "không được tính.\n"
        "• Khi Kiểm tra phát âm đang mở, nó không nghe; đóng lại thì nó nghe tiếp.",
    ),
)
LISTEN_AFTER = Field(
    1.0,
    per_note_type=True,
    ge=0.0,
    le=10.0,
    step=0.25,
    title=Text("Start listening after", "Bắt đầu nghe sau"),
    unit=_SECONDS,
    section=LISTENING,
    view=_ON_THE_ANSWER,
    requires=_IN_AUTO,
    description=Text(
        "The wait between the end of all the back's own audio (or the back appearing, when "
        "it has none) and listening for “done”.",
        "Khoảng chờ từ khi toàn bộ audio của mặt sau phát xong (hoặc khi mặt sau hiện ra, nếu "
        "không có audio) tới khi bắt đầu nghe “done”.",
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
    view=_ON_THE_ANSWER,
    requires=_ON,
    description=Text(
        "A pause this long after you speak ends the take, and it is checked for “done” (a "
        "take lasts 3 s at most).",
        "Ngừng nói lâu bằng khoảng này thì lượt nói kết thúc, và được kiểm tra xem có “done” "
        "không (mỗi lượt dài tối đa 3 giây).",
    ),
)
SENSITIVITY = Field(
    MEDIUM,
    per_note_type=True,
    title=Text("Sensitivity", "Độ nhạy"),
    choices=SENSITIVITIES,
    choice_labels={
        LOW: Text("Low", "Thấp"),
        MEDIUM: Text("Medium", "Vừa"),
        HIGH: Text("High", "Cao"),
    },
    section=LISTENING,
    view=_ON_THE_ANSWER,
    requires=_ON,
    description=Text(
        "How loud you must speak for a “done” to be heard. Low: a noisy room; High: a quiet "
        "voice in a quiet room.",
        "Bạn phải nói to tới mức nào thì “done” mới được nghe. Thấp: phòng ồn; Cao: giọng nhỏ "
        "trong phòng yên tĩnh.",
    ),
)
IDLE_MINUTES = Field(
    5,
    per_note_type=True,
    ge=1,
    le=60,
    title=Text("Stop after no speech for", "Dừng sau khi không nói trong"),
    unit=Text("min", "phút"),
    section=LISTENING,
    view=_ON_THE_ANSWER,
    requires=_ON,
    description=Text(
        "Nothing said at all for this long (you walked away): listening pauses until you "
        "press the 🎤 or the record shortcut.",
        "Không nói gì trong suốt khoảng này (bạn đã rời đi): việc nghe tạm dừng tới khi bạn "
        "nhấn nút 🎤 hoặc phím ghi âm.",
    ),
)
