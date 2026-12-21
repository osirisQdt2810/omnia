"""The groups Voice Answer's settings are drawn in, top to bottom in the order a take flows (pure).

Five sections, titled in sentence case (TODO 49): Listening (the take is recorded) →
Recognition (it is written down) → The card's answer (what it is compared with: the model
answer fields, and the key phrases field when the note type has one) → Grading (how what was
said is matched and becomes the grade, in four sub-groups: Answer match, Key phrases, Spoken
score, Grade bands) → After answering (what the card does next). Each group carries one line
saying its role; a sub-group is drawn inside Grading (``within``).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.components.config.fields import Group
from omnia.core.language.i18n import Help, Text

_GRADING = Text("Grading", "Chấm điểm")

LISTENING = Group(
    Text("Listening", "Nghe"),
    description=Text(
        "How your spoken answer is recorded: when listening starts and stops, on the "
        "question and on the answer.",
        "Câu trả lời nói của bạn được ghi âm thế nào: khi nào bắt đầu và dừng nghe, ở "
        "câu hỏi và ở đáp án.",
    ),
)
RECOGNITION = Group(
    Text("Recognition", "Nhận dạng"),
    description=Text(
        "How what you said is written down: the speech model, and what it is told to "
        "expect.",
        "Lời bạn nói được chép thành chữ thế nào: model giọng nói, và những gì nó được "
        "báo trước.",
    ),
)
ANSWER = Group(
    Text("The card's answer", "Đáp án của thẻ"),
    description=Text(
        "What your answer is compared with: the model answer fields (required) and the "
        "key phrases field (optional).",
        "Câu trả lời của bạn được so với gì: các field đáp án mẫu (bắt buộc) và field "
        "cụm từ khóa (không bắt buộc).",
    ),
)
GRADING = Group(
    _GRADING,
    description=Text(
        "How what you said is matched, and how that becomes the card's grade.",
        "Lời bạn nói được so khớp thế nào, và trở thành điểm của thẻ ra sao.",
    ),
)
ANSWER_MATCH = Group(
    Text("Answer match", "Khớp đáp án"),
    collapsible=True,
    within=_GRADING,
    description=Text(
        "When what you said counts as the model answer (up to 15 words), word by word.",
        "Khi nào lời bạn nói được tính là đáp án mẫu (tối đa 15 từ), từng từ một.",
    ),
)
KEY_PHRASES = Group(
    Text("Key phrases", "Cụm từ khóa"),
    collapsible=True,
    within=_GRADING,
    description=Text(
        "Each key phrase, checked on its own: what the grade is built from.",
        "Từng cụm từ khóa, được kiểm tra riêng: điểm được tính từ đây.",
    ),
    info=Help(
        what=Text(
            "When a key phrase you said counts, for a card with a key phrases field.",
            "Khi nào một cụm từ khóa bạn nói được tính, ở thẻ có field cụm từ khóa.",
        ),
        why=Text(
            "Key phrases decide the grade, and also the spoken verdict: right only when "
            "every key phrase counts.",
            "Cụm từ khóa quyết định điểm, và cả câu đọc kết quả: chỉ đúng khi mọi cụm từ "
            "khóa đều được tính.",
        ),
        example=Text(
            "“pay off || in the long run”; you say “it will pay off”: 1 of 2, so the "
            "verdict is “Not quite”.",
            "“pay off || in the long run”; bạn nói “it will pay off”: 1 trên 2, nên câu "
            "đọc kết quả là “Not quite”.",
        ),
        details=Text(
            "On a note type whose Key phrases field is None these rows are hidden.",
            "Ở note type có Field cụm từ khóa là Không, các dòng này bị ẩn.",
        ),
    ),
)
#: Folded inside Grading; its ⓘ gives the whole formula, with an example.
SPOKEN_SCORE = Group(
    Text("Spoken score", "Điểm câu trả lời nói"),
    collapsible=True,
    within=_GRADING,
    description=Text(
        "How quick and smooth an answer must be to keep its score.",
        "Câu trả lời phải nhanh và trôi chảy tới đâu để giữ điểm.",
    ),
    info=Help(
        what=Text(
            "How a spoken answer's score is worked out, before the grade bands turn "
            "it into a grade.",
            "Cách tính điểm của câu trả lời nói, trước khi các dải điểm đổi nó thành "
            "một mức.",
        ),
        why=Text(
            "A right answer said slowly, with fillers or after a restart scores less "
            "than one said at once.",
            "Câu trả lời đúng nhưng nói chậm, có từ đệm hoặc phải nói lại được điểm "
            "thấp hơn câu nói đúng ngay.",
        ),
        formula=Text(
            "score = correctness × speed × (1 − hesitation) × (1 − self-correction)",
            "điểm = đúng × tốc độ × (1 − ngập ngừng) × (1 − tự sửa)",
        ),
        example=Text(
            "Every key phrase right (100%), started after 4 s (speed 0.88), one “um” "
            "too many (hesitation 5%), no self-correction: 100% × 0.88 × (1 − 0.05) = "
            "83% → Good.",
            "Đúng mọi cụm từ khóa (100%), bắt đầu nói sau 4 giây (tốc độ 0,88), thừa "
            "một “um” (ngập ngừng 5%), không tự sửa: 100% × 0,88 × (1 − 0,05) = 83% → "
            "Good.",
        ),
        details=Text(
            "The rows here tune speed, hesitation and self-correction.",
            "Các dòng ở đây chỉnh tốc độ, ngập ngừng và tự sửa.",
        ),
    ),
)
BANDS = Group(
    Text("Grade bands", "Các dải điểm"),
    within=_GRADING,
    description=Text(
        "Where the spoken score turns into Again, Hard, Good or Easy.",
        "Nơi điểm câu trả lời nói trở thành Again, Hard, Good hoặc Easy.",
    ),
)
AFTER = Group(
    Text("After answering", "Sau khi trả lời"),
    description=Text(
        "What the card does with your answer, how it moves on, and what you can check "
        "afterwards.",
        "Thẻ làm gì với câu trả lời của bạn, qua thẻ thế nào, và bạn có thể xem lại gì "
        "sau đó.",
    ),
)
