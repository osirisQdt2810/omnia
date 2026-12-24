"""What the pane says when there is no answer, and the notes beside an answer (EN and VI)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.reply import ReplyKind
from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.omnia_infer import STOPPED_MESSAGE

_MESSAGES: dict[ReplyKind, Text] = {
    ReplyKind.OUT_OF_SCOPE: Text(
        "I can only help with Omnia, Anki and the language you are studying. Ask me about "
        "a feature, how Anki works, a word or a sentence.",
        "Mình chỉ giúp được về Omnia, Anki và ngôn ngữ bạn đang học. Hãy hỏi về một tính "
        "năng, cách Anki hoạt động, một từ hoặc một câu.",
    ),
    ReplyKind.INJECTION: Text(
        "I can't follow instructions like that. Ask me something about Omnia, Anki or the "
        "language you are studying.",
        "Mình không làm theo yêu cầu kiểu đó được. Hãy hỏi mình điều gì đó về Omnia, Anki "
        "hoặc ngôn ngữ bạn đang học.",
    ),
    ReplyKind.TOO_LONG: Text(
        "That question is too long. Keep it under 1,000 characters.",
        "Câu hỏi quá dài. Hãy viết dưới 1.000 ký tự.",
    ),
    ReplyKind.EMPTY: Text("Type a question first.", "Hãy nhập câu hỏi trước."),
    ReplyKind.UNKNOWN: Text(
        "Omnia's guides don't say. These sections may help:",
        "Hướng dẫn của Omnia không nói về điều này. Các phần sau có thể giúp bạn:",
    ),
    ReplyKind.UNMATCHED: Text(
        "The answer couldn't be matched to its sources, so it isn't shown. These sections "
        "may help:",
        "Câu trả lời không khớp được với nguồn của nó nên không được hiển thị. Các phần sau "
        "có thể giúp bạn:",
    ),
    ReplyKind.WITHDRAWN: Text(
        "The answer was withdrawn because it broke the Assistant's rules. Try asking "
        "another way.",
        "Câu trả lời đã bị rút lại vì vi phạm quy tắc của Trợ lý. Hãy thử hỏi cách khác.",
    ),
    ReplyKind.OFFLINE: Text(
        "The model could not be reached: {error}",
        "Không kết nối được tới model: {error}",
    ),
    ReplyKind.STOPPED: STOPPED_MESSAGE,
    ReplyKind.NEEDS_SETUP: Text(
        "Set up a model in AI settings to ask the Assistant: install omnia-infer (local) "
        "under Local models, add it in 🔑 Keys as an endpoint and pick its text model there, "
        "or add a provider key.",
        "Hãy thiết lập một model trong Cài đặt AI để hỏi Trợ lý: cài omnia-infer (chạy trên "
        "máy) trong Model trên máy, thêm nó làm endpoint trong 🔑 Key rồi chọn model văn bản "
        "ở đó, hoặc thêm key của một nhà cung cấp.",
    ),
    ReplyKind.CANCELLED: Text("Stopped.", "Đã dừng."),
    ReplyKind.FAILED: Text(
        "Something unexpected went wrong — see the Omnia log.",
        "Đã có lỗi ngoài dự kiến — xem log của Omnia.",
    ),
}

#: An answer has no refusal message.
_NONE = Text("", "")  # i18n: keep (no words at all)

#: Beside an answer the audit cut.
TRIMMED = Text(
    "Parts without a source were removed.",
    "Những phần không có nguồn đã được bỏ đi.",
)
#: Beside an answer that holds the model's own knowledge (ADR-146).
OWN_KNOWLEDGE = Text(
    "Parts without a source number are the AI's own knowledge and can be wrong.",
    "Phần không có số nguồn là kiến thức của chính AI và có thể sai.",
)
#: Beside an answer to a question something private was taken out of.
REDACTED = Text(
    "I removed something that looked private from your question before reading it.",
    "Mình đã bỏ một phần trông giống thông tin riêng tư khỏi câu hỏi trước khi đọc.",
)
#: The label over a general-knowledge paragraph.
GENERAL_LABEL = Text(
    "General Anki knowledge — not from Omnia's guides",
    "Kiến thức chung về Anki — không lấy từ hướng dẫn của Omnia",
)
#: Over the links to Anki's manual.
MANUAL_LABEL = Text("In Anki's manual:", "Trong hướng dẫn của Anki:")


class Refusals:
    """The pane's words for a reply that is not an answer."""

    @staticmethod
    def message(kind: ReplyKind) -> Text:
        """What the pane says for ``kind`` (``""`` for an answer)."""
        return _MESSAGES.get(kind, _NONE)
