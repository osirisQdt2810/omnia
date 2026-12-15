"""The Recognition section of Voice Answer's settings: its fields, declared once (pure).

Each field here is assigned to its key in Voice Answer's settings model
(:class:`~omnia.plugins.reviewing.voice_answer.config.VoiceAnswerSettings`), so the form draws
them in the settings' own order while their words live beside the hint they configure
(:mod:`.hint`). Every key is new (ADR-010): an older build ignores them and sends no prompt. ``recognition_content`` is a plain ``str`` with ``choices``, so a value a newer
build adds still loads (read as the default).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    ANSWER,
    ANSWER_EXAMPLE,
    CONFIDENCE_FLOOR,
    CONTENTS,
    DEFAULT_TEMPLATE,
    SENTENCE,
)

#: The heading the Recognition fields are grouped under.
RECOGNITION = Text("Recognition", "Nhận dạng")
_ON: dict[str, Any] = {"section": RECOGNITION, "requires": "bias_recognition"}

TIDY = Field(
    True,
    title=Text(
        "Ignore capitalisation and end punctuation from speech",
        "Bỏ qua chữ hoa và dấu câu cuối từ giọng nói",
    ),
    section=RECOGNITION,
    description=Text(
        "What you say is typed into a card's answer box with the card's own capitals and "
        "without the full stop, ! or ? the speech model adds, so “Knitting needle.” is not "
        "two typing errors for “knitting needle”. An answer that ends with one keeps it.",
        "Những gì bạn nói được gõ vào ô đáp án của thẻ theo đúng chữ hoa của thẻ và không có "
        "dấu chấm, ! hay ? mà model nhận dạng thêm vào, nên “Knitting needle.” không bị tính "
        "hai lỗi gõ so với “knitting needle”. Đáp án tự kết thúc bằng dấu đó thì vẫn giữ.",
    ),
)
BIAS = Field(
    True,
    title=Text(
        "Bias recognition toward the expected answer",
        "Nghiêng phần nhận dạng về phía đáp án",
    ),
    section=RECOGNITION,
    description=Text(
        "Tells the speech model the answer the card expects, in a short prompt, so a word "
        "said alone is not heard as a more common one (“surf” as “stove”). The model still "
        "writes what it hears.\n• Off: no prompt is sent anywhere.",
        "Cho model nhận dạng giọng nói biết thẻ đang chờ câu trả lời nào, bằng một lời gợi ý "
        "ngắn, để một từ nói riêng lẻ không bị nghe thành từ phổ biến hơn (“surf” thành "
        "“stove”). Model vẫn chép đúng những gì nó nghe.\n• Tắt: không gửi gợi ý ở đâu cả.",
    ),
)
CONTENT = Field(
    ANSWER_EXAMPLE,
    title=Text("What to send", "Gửi những gì"),
    choices=CONTENTS,
    choice_labels={
        ANSWER: Text("Expected answer only", "Chỉ đáp án"),
        ANSWER_EXAMPLE: Text("Answer + card example", "Đáp án + câu ví dụ của thẻ"),
        SENTENCE: Text("Also whole sentence answers", "Cả đáp án là câu dài"),
    },
    choice_help={
        ANSWER: Text(
            "A word or short phrase answer, nothing else",
            "Đáp án là một từ hoặc cụm ngắn, không thêm gì",
        ),
        ANSWER_EXAMPLE: Text(
            "A word's answer with the card's example or context sentence",
            "Đáp án là một từ, kèm câu ví dụ hoặc câu ngữ cảnh của thẻ",
        ),
        SENTENCE: Text(
            "As above, and a sentence answer is sent whole too",
            "Như trên, và đáp án là một câu cũng được gửi nguyên câu",
        ),
    },
    description=Text(
        "What the prompt names. An answer of more than three words is a sentence: it is sent "
        "only with Also whole sentence answers.",
        "Lời gợi ý nêu những gì. Đáp án dài hơn ba từ là một câu: chỉ được gửi khi chọn Cả "
        "đáp án là câu dài.",
    ),
    **_ON,
)
TEMPLATE = Field(
    DEFAULT_TEMPLATE,
    title=Text("Prompt template", "Mẫu lời gợi ý"),
    resettable=True,
    description=Text(
        "The prompt's words. {answer} is the expected answer, {example} the card's example "
        "as “Example: …” (or nothing), {language} the answer's language. Reset restores "
        "the default.",
        "Lời của câu gợi ý. {answer} là đáp án, {example} là câu ví dụ của thẻ dưới dạng "
        "“Example: …” (hoặc không có gì), {language} là ngôn ngữ của đáp án. Đặt lại sẽ "
        "trả về mẫu mặc định.",
    ),
    **_ON,
)
RETRY = Field(
    True,
    title=Text("Retry without the prompt", "Thử lại không có gợi ý"),
    description=Text(
        "When the prompted result is empty or less sure than the floor below, your answer "
        "is heard once more without the prompt, and the better result is kept.",
        "Khi kết quả có gợi ý trống hoặc kém chắc chắn hơn ngưỡng bên dưới, câu trả lời của "
        "bạn được nghe lại một lần không có gợi ý, và kết quả tốt hơn được giữ.",
    ),
    **_ON,
)
FLOOR = Field(
    CONFIDENCE_FLOOR,
    ge=0.0,
    le=0.9,
    step=0.05,
    format="percent",
    title=Text("Retry below confidence", "Thử lại khi độ chắc chắn dưới"),
    section=RECOGNITION,
    requires="recognition_retry",
    description=Text(
        "A prompted result this unsure, or less, is heard again without the prompt.",
        "Kết quả có gợi ý chắc chắn tới mức này hoặc thấp hơn thì được nghe lại không có "
        "gợi ý.",
    ),
)
IN_GRADING = Field(
    True,
    title=Text("Use for grading", "Dùng khi chấm điểm"),
    description=Text(
        "The transcription your answer is checked and graded on is prompted.",
        "Bản chép lời dùng để kiểm tra và chấm câu trả lời của bạn có gợi ý.",
    ),
    **_ON,
)
IN_CHECK = Field(
    True,
    title=Text("Use for the Pronunciation check", "Dùng cho Kiểm tra phát âm"),
    description=Text(
        "The Pronunciation check hears your take with the same prompt: the take, the "
        "re-check and Is it me or the model?.",
        "Kiểm tra phát âm nghe bản ghi của bạn với cùng lời gợi ý: bản ghi, phần kiểm tra "
        "lại và Do tôi hay do model?.",
    ),
    **_ON,
)
