"""The settings of what follows a judged take on the back, declared once (pure).

They are about saying the answer again and saying a word to move on, the takes that come one after
another on a back. The answer to the question itself, with its spoken verdict
(:mod:`~omnia.plugins.reviewing.voice_answer.cards.spoken_verdict`), reads neither.

New keys (ADR-010): an older build ignores them, speaks and waits.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    ADVANCED,
    ON_THE_ANSWER,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.overlap import (
    ONLY_WITH_HEADPHONES_AT_ONCE,
    WAITS_FOR_OMNIA,
    OverlapLine,
)

#: How right and wrong are told: a short tone, or a voice ("Correct", "Not quite").
TONE = "tone"
VOICE = "voice"
WAYS = (TONE, VOICE)
#: What both settings leave alone, in their help.
_ONLY_THE_TAKES_AFTER = Text(
    "Only for saying the answer again and saying a word to move on. Your answer to the question, "
    "and Say the verdict when the answer shows, stay as they are.",
    "Chỉ cho việc nói lại đáp án và nói một từ để qua thẻ. Câu trả lời cho câu hỏi, và Đọc kết "
    "quả khi hiện đáp án, vẫn như cũ.",
)

TOLD_BY = Field(
    VOICE,
    per_note_type=True,
    title=Text("How right and wrong are told", "Cách báo đúng và sai"),
    choices=WAYS,
    choice_labels={
        TONE: Text("Short tone", "Tiếng báo ngắn"),
        VOICE: Text("Voice", "Giọng"),
    },
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=ADVANCED,
    description=Help(
        what=Text(
            "What you hear when a try is right or wrong: a high tone or a low one, or a voice "
            "that says “Correct” or “Not quite”.",
            "Bạn nghe gì khi nói đúng hoặc sai: một tiếng cao hoặc một tiếng thấp, hoặc giọng "
            "đọc “Correct” hay “Not quite”.",
        ),
        why=Text(
            "A tone takes a third of a second, so the back gets on with it.",
            "Tiếng báo chỉ dài một phần ba giây, nên mặt sau đi tiếp ngay.",
        ),
        example=Text(
            "Short tone: you say “calm”, a high tone, then the word is read back.",
            "Tiếng báo ngắn: bạn nói “calm”, một tiếng cao, rồi từ đó được đọc lại.",
        ),
        details=Text(
            "On the items it is heard while Say the result and the item is on.",
            "Với các mục, nó chỉ phát khi bật Đọc kết quả và mục.",
        ),
        watch_out=_ONLY_THE_TAKES_AFTER,
    ),
)
AT_ONCE = Field(
    True,
    per_note_type=True,
    title=Text("Speak as soon as ✓ or ✗ shows", "Nói ngay khi hiện ✓ hoặc ✗"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=ADVANCED,
    status_from=OverlapLine(lines=WAITS_FOR_OMNIA),
    description=Help(
        what=Text(
            "The microphone opens with the ✓ or ✗ of your try, while Omnia is still telling the "
            "result or reading the word back.",
            "Micro mở cùng lúc với ✓ hoặc ✗, trong khi Omnia còn đang báo kết quả hoặc đọc lại "
            "từ đó.",
        ),
        why=Text(
            "Say the next word as soon as you know it, without waiting for Omnia to finish.",
            "Nói từ tiếp theo ngay khi bạn biết, không phải chờ Omnia đọc xong.",
        ),
        example=Text(
            "You say “perturb” in round 1: ✓, and while it is read back you already say “calm” "
            "for round 2.",
            "Bạn nói “perturb” ở lượt 1: ✓, và trong lúc nó được đọc lại, bạn đã nói “calm” cho "
            "lượt 2.",
        ),
        details=(
            Text(
                "Your speech stops the reading. A breath or a noise does not.",
                "Khi bạn nói, phần đang đọc dừng lại. Tiếng thở hay tiếng ồn thì không.",
            ),
            Text(
                "While the card's own audio plays, saying a word to move on always waits for its "
                "end.",
                "Khi audio của chính thẻ đang phát, việc nói một từ để qua thẻ luôn chờ audio "
                "phát xong.",
            ),
            Text(
                "After the last word nothing is left to say: the microphone stays shut and the "
                "card moves on once the word was read.",
                "Sau từ cuối cùng không còn gì để nói: micro không mở, và thẻ qua khi từ đó đã "
                "được đọc xong.",
            ),
        ),
        watch_out=(ONLY_WITH_HEADPHONES_AT_ONCE, _ONLY_THE_TAKES_AFTER),
    ),
)
