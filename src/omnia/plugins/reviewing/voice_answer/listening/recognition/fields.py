"""Voice Answer's recognition settings (under Listening & recognition), declared once (pure).

Each field here is assigned to its key in Voice Answer's settings model
(:class:`~omnia.plugins.reviewing.voice_answer.config.VoiceAnswerSettings`), so the form draws
them in the settings' own order while their words live beside the hint they configure
(:mod:`.hint`). The prompt itself, its retry and its cap are fixed there, not settings.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING

TIDY = Field(
    True,
    per_note_type=True,
    title=Text(
        "Ignore capitalisation and end punctuation from speech",
        "Bỏ qua chữ hoa và dấu câu cuối từ giọng nói",
    ),
    section=LISTENING,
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
    per_note_type=True,
    title=Text(
        "Bias recognition toward the expected answer",
        "Nghiêng phần nhận dạng về phía đáp án",
    ),
    section=LISTENING,
    description=Text(
        "Tells the speech model the answer the card expects, in a short prompt, so a word "
        "said alone is not heard as a more common one (“surf” as “stove”). The model still "
        "writes what it hears, and that transcript is the one graded.\n"
        "• A prompted result that is empty or under 15% sure is heard again without the "
        "prompt, and the better one is kept.\n"
        "• Off: grading sends no prompt.",
        "Cho model nhận dạng giọng nói biết thẻ đang chờ câu trả lời nào, bằng một lời gợi ý "
        "ngắn, để một từ nói riêng lẻ không bị nghe thành từ phổ biến hơn (“surf” thành "
        "“stove”). Model vẫn chép đúng những gì nó nghe, và bản chép lời đó được chấm.\n"
        "• Kết quả có gợi ý mà trống hoặc chắc chắn dưới 15% được nghe lại không có gợi ý, "
        "và kết quả tốt hơn được giữ.\n"
        "• Tắt: phần chấm điểm không gửi gợi ý.",
    ),
)
