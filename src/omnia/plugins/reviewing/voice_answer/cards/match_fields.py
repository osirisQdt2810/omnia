"""The words of Voice Answer's answer-matching settings, and the fields that share them (pure).

The global settings (Answer matching, and the self-correction penalty under Grading) and a card's
override under Advanced in Fields per note type say the same thing, so their tooltips live
here once, each a plain explanation with an example. The new global keys are declared here
too and assigned in the settings model (ADR-010: an older build ignores them).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    SELF_CORRECTION_PENALTY,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import ACCEPT

#: The guide heading that explains how Tolerant lines the words up (the ⓘ's "See how →").
TOLERANT_GUIDE = (
    "voice-answer/README.md#how-tolerant-lines-your-words-up-with-the-answer"
)
#: The section headings the global fields declared here sit in (the settings model's own).
MATCHING = Text("Answer matching", "Cách so đáp án")
GRADING = Text("Grading", "Chấm điểm")

STRATEGY_HELP = Text(
    "How a short answer is found in what you said. A card may override it (Fields per note "
    "type › Advanced).\n"
    "• Exact: “handstand” ✓, “um handstand” ✓ (fillers are cleaned), “headstand handstand” "
    "✗.\n"
    "• Tolerant: tries and restarts are forgiven. “um the cat sa- the cat sat on a the mat” "
    "for “the cat sat on the mat”: all 6 words in order (100% ≥ Sentence match), 4 extra "
    "words ÷ 6 = 0.7 ≤ 3, one restart: self-corrected, and the box gets “the cat sat on the "
    "mat”. “the cat on the mat” misses “sat” (83%): not said.",
    "Cách tìm đáp án ngắn trong lời bạn nói. Từng thẻ có thể đặt riêng (Field theo từng note "
    "type › Nâng cao).\n"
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
    "How alike a heard word must be to count as the answer word: its spelling ratio, lifted "
    "when the two sound alike. “headstand” vs “handstand” = 0.78: not accepted at 0.80, "
    "accepted at 0.75.",
    "Một từ nghe được phải giống tới mức nào để tính là từ của đáp án: tỷ lệ giống về chữ "
    "viết, được nâng lên khi hai từ đọc giống nhau. “headstand” và “handstand” = 0,78: không "
    "được chấp nhận ở 0,80, được chấp nhận ở 0,75.",
)
PENALTY_TITLE = Text("Self-correction penalty", "Mức trừ khi tự sửa")
PENALTY_HELP = Text(
    "What an answer found after wrong tries or a restart (“headstand… handstand”) loses from "
    "its score, which then falls into the Grade bands like any score. Penalty 25%: a full "
    "answer after one wrong try scores 100% × (1 − 0.25) = 75% → Hard (bands: Again < 50% ≤ "
    "Hard < 80% ≤ Good < 95% ≤ Easy). 0%: graded as a fluent answer.",
    "Phần điểm bị trừ khi câu trả lời được tìm thấy sau vài lần thử sai hoặc nói lại "
    "(“headstand… handstand”); điểm còn lại rơi vào Các dải điểm như mọi điểm khác. Trừ 25%: "
    "câu trả lời đủ sau một lần thử sai được 100% × (1 − 0,25) = 75% → Hard (các dải: Again "
    "< 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy). 0%: chấm như câu trả lời trôi chảy.",
)
PER_TRY_TITLE = Text("Per extra try", "Theo mỗi lần thử thêm")
PER_TRY_HELP = Text(
    "The penalty is paid once per wrong try before the right one, as independent "
    "deductions, never above 100%. At 25%: two wrong tries pay 1 − 0.75 × 0.75 = 44%, so a "
    "full answer scores 56% → Hard.",
    "Mức trừ được tính một lần cho mỗi lần thử sai trước lần đúng, như các mức trừ độc lập, "
    "không quá 100%. Với 25%: hai lần thử sai trừ 1 − 0,75 × 0,75 = 44%, nên câu trả lời đủ "
    "được 56% → Hard.",
)
#: Where the word-match threshold may be set.
WORD_MATCH_RANGE = (0.5, 1.0)

#: The global word-match threshold (Answer matching; acts with the tolerant strategy).
WORD_MATCH = Field(
    ACCEPT,
    ge=WORD_MATCH_RANGE[0],
    le=WORD_MATCH_RANGE[1],
    step=0.05,
    title=Text("Word match (spelling + sound)", "Khớp từ (chữ viết + âm)"),
    section=MATCHING,
    requires="match_strategy=tolerant",
    description=WORD_MATCH_HELP,
    guide=TOLERANT_GUIDE,
)
#: The global self-correction penalty (Grading).
PENALTY = Field(
    SELF_CORRECTION_PENALTY,
    ge=0.0,
    le=1.0,
    step=0.05,
    format="percent",
    title=PENALTY_TITLE,
    section=GRADING,
    requires="grade_from_coverage",
    description=PENALTY_HELP,
)
#: Whether it is paid per wrong try, shown only while there is a penalty to pay.
PER_TRY = Field(
    False,
    title=PER_TRY_TITLE,
    section=GRADING,
    requires="self_correction_penalty",
    description=PER_TRY_HELP,
)
