"""The groups Voice Answer's settings are drawn in, top to bottom in the order a take flows (pure).

Listening & recognition (the take is recorded and written down) → Word match (when a heard word
is the answer's word, for both matchings) → Answer matching (the whole model answer) → Key phrase
matching (each key phrase) → Grading (the checks become the grade; the Spoken score folded
inside) → After answering (what the card does next; Advanced folded inside). Each group carries
one line saying its role.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.components.config.fields import Group
from omnia.core.language.i18n import Text

_GRADING = Text("Grading", "Chấm điểm")
_AFTER = Text("After answering", "Sau khi trả lời")

LISTENING = Group(
    Text("Listening & recognition", "Nghe & nhận dạng"),
    description=Text(
        "How your spoken answer is recorded and written down.",
        "Câu trả lời nói của bạn được ghi âm và chép thành chữ thế nào.",
    ),
)
WORD_MATCH = Group(
    Text("Word match", "Khớp từ"),
    description=Text(
        "When a word you said counts as the answer's word, for both matchings below.",
        "Khi nào một từ bạn nói được tính là từ của đáp án, cho cả hai cách so bên dưới.",
    ),
)
MATCHING = Group(
    Text("Answer matching", "Cách so đáp án"),
    collapsible=True,
    description=Text(
        "The whole model answer (up to 15 words), found in what you said.",
        "Toàn bộ đáp án mẫu (tối đa 15 từ), được tìm trong lời bạn nói.",
    ),
)
KEY_PHRASES = Group(
    Text("Key phrase matching", "So cụm từ khóa"),
    collapsible=True,
    description=Text(
        "Each key phrase, checked on its own: what the grade is built from.",
        "Từng cụm từ khóa, được kiểm tra riêng: điểm được tính từ đây.",
    ),
)
GRADING = Group(
    _GRADING,
    description=Text(
        "How the checks above become the card's grade.",
        "Các phần kiểm tra ở trên trở thành điểm của thẻ thế nào.",
    ),
)
#: Folded inside Grading; its ⓘ gives the whole formula, with an example (its two rows tune
#: speed; hesitation and self-correction have their rows in Grading itself).
SPOKEN_SCORE = Group(
    Text("Spoken score", "Điểm câu trả lời nói"),
    collapsible=True,
    within=_GRADING,
    description=Text(
        "How quick an answer must be to keep its score.",
        "Câu trả lời phải nhanh tới đâu để giữ điểm.",
    ),
    info=Text(
        "score = correctness × speed × (1 − hesitation) × (1 − self-correction); the grade "
        "bands then turn it into a grade.\n\n"
        "Example: every key phrase right (100%), started after 4 s (speed 0.88), one "
        "“um” too many (hesitation 5%), no self-correction: 100% × 0.88 × (1 − 0.05) = 83% "
        "→ Good.",
        "điểm = đúng × tốc độ × (1 − ngập ngừng) × (1 − tự sửa); rồi các dải điểm đổi nó thành "
        "một mức.\n\n"
        "Ví dụ: đúng mọi cụm từ khóa (100%), bắt đầu nói sau 4 giây (tốc độ 0,88), thừa một "
        "“um” (ngập ngừng 5%), không tự sửa: 100% × 0,88 × (1 − 0,05) = 83% → Good.",
    ),
)
AFTER = Group(
    _AFTER,
    description=Text(
        "What the card does with your answer, and what you can check afterwards.",
        "Thẻ làm gì với câu trả lời của bạn, và bạn có thể xem lại gì sau đó.",
    ),
)
#: Folded inside After answering: rarely changed.
ADVANCED = Group(
    Text("Advanced", "Nâng cao"),
    collapsible=True,
    within=_AFTER,
    description=Text(
        "Rarely changed: AI feedback on each answer.",
        "Ít khi đổi: nhận xét của AI cho mỗi câu trả lời.",
    ),
)
