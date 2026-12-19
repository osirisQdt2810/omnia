"""The words of Voice Answer's answer-matching settings, and the fields that share them (pure).

Answer matching, and the self-correction penalty under Grading. A note type or one card of it
may have its own of each (``per_note_type=True``). Each tooltip is a plain explanation with an
example; the fields are declared here and assigned in the settings model.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards import sections
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    SELF_CORRECTION_PENALTY,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import ACCEPT

#: The guide heading that explains how Tolerant lines the words up (the ⓘ's "See how →").
TOLERANT_GUIDE = "voice-answer/README.md#4a-answer-match-b"

STRATEGY_HELP = Text(
    "How a short answer is found in what you said.\n"
    "• Exact: “handstand” ✓, “um handstand” ✓ (fillers are cleaned), “headstand handstand” "
    "✗.\n"
    "• Tolerant: tries and restarts are forgiven. “um the cat sa- the cat sat on a the mat” "
    "for “the cat sat on the mat”: all 6 words in order (100% ≥ Sentence match), 4 extra "
    "words ÷ 6 = 0.7 ≤ 3, one restart: self-corrected, and the box gets “the cat sat on the "
    "mat”. “the cat on the mat” misses “sat” (83%): not said.",
    "Cách tìm đáp án ngắn trong lời bạn nói.\n"
    "• Chính xác: “handstand” ✓, “um handstand” ✓ (từ đệm được bỏ), “headstand handstand” "
    "✗.\n"
    "• Dễ tính: bỏ qua lần thử và nói lại. “um the cat sa- the cat sat on a the mat” cho "
    "“the cat sat on the mat”: đủ 6 từ theo thứ tự (100% ≥ Khớp câu), 4 từ thừa ÷ 6 = 0,7 "
    "≤ 3, một lần nói lại: tự sửa, và ô đáp án nhận “the cat sat on the mat”. “the cat on "
    "the mat” thiếu “sat” (83%): chưa nói.",
)
TRIES_HELP = Text(
    "Tries per answer word that count, the right one included; more is a guess. At 3: "
    "“headstand, handspring, handstand” ✓, a fourth try ✗.",
    "Số lần thử cho mỗi từ của đáp án được tính, kể cả lần đúng; nhiều hơn là đoán. Với 3: "
    "“headstand, handspring, handstand” ✓, lần thử thứ tư ✗.",
)
SENTENCE_HELP = Text(
    "How much of a phrase or sentence answer you must say, in its order. At 90%: a 10-word "
    "sentence needs at least 9 words said in order.",
    "Bạn phải nói được bao nhiêu phần của đáp án là cụm từ hoặc câu, theo đúng thứ tự. Với "
    "90%: câu 10 từ cần ít nhất 9 từ được nói đúng thứ tự.",
)
EXTRA_HELP = Text(
    "Extra words allowed per answer word; more and the answer counts as a guess. At 3: a "
    "one-word answer may come with up to 3 other words (“um, the answer is handstand” ✓).",
    "Số từ thừa cho phép trên mỗi từ của đáp án; nhiều hơn thì bị tính là đoán. Với 3: đáp án "
    "một từ được kèm tối đa 3 từ khác (“um, the answer is handstand” ✓).",
)
WORD_MATCH_HELP = Text(
    "The per-word similarity cut-off both groups below use: the score at which a heard word "
    "counts as the answer word (spelling + sound + word forms). Below it the pair scores 0.\n"
    "• Example: “hacksaw” vs “hackstar” = 0.75 → not counted at 0.80.\n"
    "• Used by both answer matchings and by the spoken score's correctness.",
    "Ngưỡng giống nhau của từng từ mà cả hai nhóm bên dưới dùng: mức điểm mà từ nghe được được "
    "tính là từ của đáp án (chữ viết + âm + dạng từ). Thấp hơn mức này thì cặp từ được 0 điểm.\n"
    "• Ví dụ: “hacksaw” và “hackstar” = 0,75 → không được tính ở 0,80.\n"
    "• Dùng cho cả hai cách so đáp án và cho độ đúng của điểm câu trả lời nói.",
)
PENALTY_TITLE = Text("Self-correction penalty", "Mức trừ khi tự sửa")
PENALTY_HELP = Text(
    "What it is\n"
    "• What an answer found after wrong tries or a restart (“headstand… handstand”) loses "
    "from its score.\n"
    "What it's for\n"
    "• A right answer reached by correcting yourself counts, but less than one said at once.\n"
    "Formula\n"
    "• score × (1 − penalty), then the Grade bands like any score; with several key phrases, "
    "penalty ÷ key phrases.\n"
    "Example\n"
    "• 25%: a full answer after one wrong try scores 100% × (1 − 0.25) = 75% → Hard (bands: "
    "Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy). Three key phrases at 25% → −8% (25% ÷ "
    "3).\n"
    "Details / Watch out\n"
    "• The correction is found once, on the whole short answer (at most 15 words): which key "
    "phrase was corrected is not known, so dividing by the key phrases only spreads its cost.\n"
    "• 0%: graded as a fluent answer.",
    "Nó là gì\n"
    "• Phần điểm bị trừ khi câu trả lời được tìm thấy sau vài lần thử sai hoặc nói lại "
    "(“headstand… handstand”).\n"
    "Dùng để làm gì\n"
    "• Đáp án đúng nhờ tự sửa vẫn được tính, nhưng ít hơn đáp án nói đúng ngay.\n"
    "Công thức\n"
    "• điểm × (1 − mức trừ), rồi vào Các dải điểm như mọi điểm khác; khi có nhiều cụm từ khóa, "
    "mức trừ ÷ số cụm từ khóa.\n"
    "Ví dụ\n"
    "• 25%: câu trả lời đủ sau một lần thử sai được 100% × (1 − 0,25) = 75% → Hard (các dải: "
    "Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy). Ba cụm từ khóa với 25% → −8% (25% ÷ 3).\n"
    "Chi tiết / Lưu ý\n"
    "• Việc tự sửa được phát hiện một lần, trên cả câu trả lời ngắn (tối đa 15 từ): không biết "
    "cụm từ khóa nào được sửa, nên việc chia cho số cụm từ khóa chỉ là chia đều mức trừ.\n"
    "• 0%: chấm như câu trả lời trôi chảy.",
)
PER_TRY_TITLE = Text("Per extra try", "Theo mỗi lần thử thêm")
PER_TRY_HELP = Text(
    "The penalty is paid once per wrong try before the right one, each on what is left, "
    "never above 100%. 25% per try: one wrong try → 75%, two → 56% (0.75×0.75).",
    "Mức trừ được tính một lần cho mỗi lần thử sai trước lần đúng, mỗi lần trên phần còn lại, "
    "không quá 100%. 25% mỗi lần: một lần thử sai → 75%, hai lần → 56% (0,75×0,75).",
)
#: Where the word-match threshold may be set.
WORD_MATCH_RANGE = (0.5, 1.0)

#: The word-match threshold (Answer matching; every strategy and the spoken score read it).
WORD_MATCH = Field(
    ACCEPT,
    per_note_type=True,
    ge=WORD_MATCH_RANGE[0],
    le=WORD_MATCH_RANGE[1],
    step=0.05,
    title=Text("Word match (spelling + sound)", "Khớp từ (chữ viết + âm)"),
    section=sections.WORD_MATCH,
    description=WORD_MATCH_HELP,
    guide=TOLERANT_GUIDE,
)
#: The self-correction penalty (Grading).
PENALTY = Field(
    SELF_CORRECTION_PENALTY,
    per_note_type=True,
    ge=0.0,
    le=1.0,
    step=0.05,
    format="percent",
    title=PENALTY_TITLE,
    section=sections.GRADING,
    requires="grade_from_coverage",
    description=PENALTY_HELP,
)
#: Whether it is paid per wrong try, shown only while there is a penalty to pay.
PER_TRY = Field(
    False,
    per_note_type=True,
    title=PER_TRY_TITLE,
    section=sections.GRADING,
    requires="self_correction_penalty",
    description=PER_TRY_HELP,
)
