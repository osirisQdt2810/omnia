"""The settings of how a round's items are answered on the back, declared once (pure).

Voice, Keyboard, or Auto (typed while the card is young, up to a review of it, then said), whether the
round is answered while the card's own audio plays, and the key that switches the way. Round 2's own are
these on its tab (:mod:`..second_round.fields`).

New keys (ADR-010): an older build ignores them; the way "auto" it reads as Voice.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    BOTH_ROUNDS,
    MOVE_ON,
    ON_THE_ANSWER,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.overlap import (
    RoundOverlapLine,
)

_ON = "done_enabled"
#: How this computer answers the items: said, or typed in a bar under the card (TODO 78).
VOICE = "voice"
KEYBOARD = "keyboard"
#: Typed while the card is still young, then said (:data:`TYPED_REVIEWS`).
BY_REVIEWS = "auto"
ANSWERED_BY = (VOICE, KEYBOARD, BY_REVIEWS)
#: Three tabs, as Mode on the answer (no ``choice_help``). This
#: computer's, like the microphone (``per_machine``): the office types, home speaks.
ANSWER_BY = Field(
    VOICE,
    per_machine=True,
    title=Text("Answer the items by", "Trả lời các mục bằng"),
    choices=ANSWERED_BY,
    choice_labels={
        VOICE: Text("Voice", "Giọng"),
        KEYBOARD: Text("Keyboard", "Bàn phím"),
        BY_REVIEWS: Text("Auto", "Tự động"),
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
                "Auto: typed while the card is young, said once you have reviewed it more often "
                "than the number below.",
                "Tự động: gõ khi thẻ còn mới, và nói khi bạn đã ôn nó nhiều hơn số lần ở dưới.",
            ),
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
TYPED_REVIEWS = Field(
    1,
    per_note_type=True,
    ge=0,
    le=100,
    title=Text("Type up to review number", "Gõ tới lần ôn thứ"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires=f"done_answer_by={BY_REVIEWS}",
    description=Help(
        what=Text(
            "Auto types the items up to this review of the card, and has you say them after it. "
            "0: only while the card is still being learned.",
            "Tự động cho bạn gõ các mục tới lần ôn này của thẻ, sau đó thì nói. 0: chỉ gõ khi thẻ "
            "còn đang học.",
        ),
        why=Text(
            "Spell a new word first, then say it from memory.",
            "Gõ đúng chính tả từ mới trước, rồi nói lại từ trí nhớ.",
        ),
        example=Text(
            "At 1: typed in the learning steps and at the first review, said from the second on.",
            "Đặt 1: gõ trong các bước học và ở lần ôn đầu, nói từ lần ôn thứ hai.",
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
