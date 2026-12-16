"""The words of the spoken score's settings, and the fields that carry them (pure).

The Spoken score group sits under Grading: each factor of the spoken score
(:mod:`~..matching.score`) has a switch there (on by default) with its knobs, global only (no
note type has its own). The grade bands stay in Grading's one bands control.
Each tooltip carries an example and links the guide's "How the spoken score is worked out". New
keys (ADR-010): an older build ignores them.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.score.correctness import (
    PHRASE_FLOOR,
)
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import CAP, COST
from omnia.plugins.reviewing.voice_answer.matching.score.speed import (
    GRACE_PER_EXTRA_PHRASE_S,
    GRACE_S,
    SLOW_FLOOR,
)

#: The guide heading that explains the formula (each ⓘ's "See how →").
SCORE_GUIDE = "voice-answer/README.md#how-the-spoken-score-is-worked-out"
SPOKEN_SCORE = Text("Spoken score", "Điểm câu trả lời nói")
_SECONDS = Text("s", "giây")

CORRECTNESS_TITLE = Text("Partial credit", "Tính điểm từng phần")
CORRECTNESS_HELP = Text(
    "Each key phrase earns what you got right, not just 100% or 0%, and the card scores "
    "their mean.\n"
    "• Each word earns how alike the word you said is (spelling, word forms, sound), and "
    "the phrase their sum ÷ its words. “evoke” = 100%; “resilience” for “resilient” = 90%; "
    "“deliverd on time” for “delivered on time” = (0.89 + 1 + 1) ÷ 3 = 96%; “bounce back” "
    "for “bounce back quickly” = 67%.\n"
    "• 100%, 90% and a missed phrase make 63%. Off: a phrase counts 100% once covered.",
    "Mỗi cụm từ khóa được tính theo phần bạn nói đúng, không chỉ 100% hoặc 0%, và điểm của "
    "thẻ là trung bình của chúng.\n"
    "• Mỗi từ được tính theo độ giống của từ bạn nói (chữ viết, dạng từ, âm), và cụm lấy "
    "tổng của chúng ÷ số từ. “evoke” = 100%; “resilience” cho “resilient” = 90%; “deliverd "
    "on time” cho “delivered on time” = (0,89 + 1 + 1) ÷ 3 = 96%; “bounce back” cho “bounce "
    "back quickly” = 67%.\n"
    "• 100%, 90% và một cụm bị sót được 63%. Tắt: một cụm được tính 100% khi đã nói đủ.",
)
FLOOR_PHRASE_TITLE = Text("Least share of a phrase", "Phần tối thiểu của một cụm")
FLOOR_PHRASE_HELP = Text(
    "A phrase of several words said less than this earns nothing, so a stray “the” is not "
    "credit. At 34%: one word of “bounce back quickly” (33%) = 0%; two (67%) = 67%.",
    "Cụm nhiều từ được nói ít hơn mức này thì không được điểm, để một chữ “the” lạc vào "
    "không được tính. Với 34%: một từ của “bounce back quickly” (33%) = 0%; hai từ (67%) = "
    "67%.",
)
SPEED_TITLE = Text("Count answer speed", "Tính tốc độ trả lời")
SPEED_HELP = Text(
    "How soon you start to speak once it listens (after the card's audio and Start "
    "listening after). Within Grace before speed counts the score keeps 100%; then it falls in a "
    "straight line to Slow score at Wait for you to speak (Recording). Defaults (2 s, 6 s, "
    "75%): started after 4 s → × 0.88.\n"
    "• Manual mode is not timed (you choose when to press), so speed counts 100% there.",
    "Bạn bắt đầu nói sớm tới đâu khi nó bắt đầu nghe (sau audio của thẻ và Bắt đầu nghe "
    "sau). Trong Ân hạn trước khi tính tốc độ điểm giữ 100%; sau đó giảm đều tới Điểm khi chậm ở mốc "
    "Chờ bạn bắt đầu nói (Ghi âm). Mặc định (2 giây, 6 giây, 75%): bắt đầu sau 4 giây → "
    "× 0,88.\n"
    "• Chế độ Thủ công không tính giờ (bạn tự chọn lúc nhấn), nên tốc độ luôn tính 100%.",
)
GRACE_TITLE = Text("Grace before speed counts", "Ân hạn trước khi tính tốc độ")
GRACE_HELP = Text(
    "Start speaking within this and speed costs nothing: time to flip and read the card. "
    "The first number is the grace; the second is added for each key phrase after the "
    "first, as a longer answer takes longer to gather.\n"
    "• 4 key phrases → 2.0 + 3 × 0.5 = 3.5 s; one key phrase → 2.0 s.\n"
    "• Set the second to 0 for a fixed grace.",
    "Bắt đầu nói trong khoảng này thì tốc độ không trừ gì: thời gian để lật và đọc thẻ. Số "
    "thứ nhất là thời gian ân hạn; số thứ hai được cộng thêm cho mỗi cụm từ khóa sau cụm "
    "đầu tiên, vì câu trả lời dài hơn cần thêm thời gian để nghĩ.\n"
    "• 4 cụm từ khóa → 2,0 + 3 × 0,5 = 3,5 giây; một cụm từ khóa → 2,0 giây.\n"
    "• Đặt số thứ hai là 0 để có thời gian ân hạn cố định.",
)
GRACE_PER_PHRASE_TITLE = Text(
    "More grace per extra key phrase", "Thêm ân hạn cho mỗi cụm từ khóa"
)
_PER_EXTRA_PHRASE = Text("s per extra key phrase", "giây cho mỗi cụm từ khóa thêm")
SLOW_TITLE = Text("Slow score", "Điểm khi chậm")
SLOW_HELP = Text(
    "What the score is multiplied by when you start at Wait for you to speak (Recording). "
    "75%: a perfect answer started just before it gives up scores 75% → Hard.",
    "Hệ số nhân điểm khi bạn bắt đầu nói ở mốc Chờ bạn bắt đầu nói (Ghi âm). 75%: câu trả "
    "lời đúng hết nhưng bắt đầu ngay trước khi hết giờ chờ được 75% → Hard.",
)
HESITATION_TITLE = Text("Count hesitation", "Tính ngập ngừng")
HESITATION_HELP = Text(
    "Fillers (um, uh, er, hmm), long pauses between words (the “…” the speech model writes) "
    "and stretched sounds (“sooo”). One per key phrase is free; each one more costs Cost "
    "per hesitation, up to Most. “um… evoke” (a filler and a pause, one key phrase): one "
    "extra → −5%.",
    "Từ đệm (um, uh, er, hmm), khoảng ngừng dài giữa các từ (dấu “…” model chép lời ghi ra) "
    "và âm kéo dài (“sooo”). Mỗi cụm từ khóa được miễn một lần; mỗi lần thêm bị trừ Mức trừ "
    "mỗi lần, tối đa Trừ nhiều nhất. “um… evoke” (một từ đệm và một khoảng ngừng, một cụm "
    "từ khóa): thừa một lần → −5%.",
)
COST_TITLE = Text("Cost per hesitation", "Mức trừ mỗi lần")
COST_HELP = Text(
    "What each hesitation beyond the free ones costs. 5%: two extra → −10%.",
    "Mỗi lần ngập ngừng vượt số được miễn bị trừ bao nhiêu. 5%: thừa hai lần → −10%.",
)
CAP_TITLE = Text("Most", "Trừ nhiều nhất")
CAP_HELP = Text(
    "The most hesitation can cost. 15%: five extra hesitations still cost 15%.",
    "Ngập ngừng bị trừ tối đa bao nhiêu. 15%: thừa năm lần vẫn chỉ trừ 15%.",
)
PER_PHRASE_TITLE = Text("Self-correction per key phrase", "Trừ tự sửa theo cụm từ khóa")
PER_PHRASE_HELP = Text(
    "The Self-correction penalty hits only the corrected phrase's share, and never more "
    "than the penalty in all. Three key phrases, one corrected at 25%: −8% (25% ÷ 3). One "
    "key phrase: −25%. Off: the whole score pays it.",
    "Mức trừ khi tự sửa chỉ tính trên phần của cụm được sửa, và tổng cộng không quá mức trừ "
    "đó. Ba cụm từ khóa, một cụm tự sửa với 25%: −8% (25% ÷ 3). Một cụm từ khóa: −25%. "
    "Tắt: trừ trên toàn bộ điểm.",
)

_SWITCH = {"section": SPOKEN_SCORE, "requires": "grade_from_coverage"}


def _knob(
    switch: str, title: Text, help_text: Text, default: float, **limits: Any
) -> Any:
    """A knob of the Spoken score group, shown while ``switch`` is on."""
    return Field(
        default,
        title=title,
        section=SPOKEN_SCORE,
        requires=switch,
        description=help_text,
        guide=SCORE_GUIDE,
        **limits,
    )


GRADED_CORRECTNESS = Field(
    True,
    title=CORRECTNESS_TITLE,
    description=CORRECTNESS_HELP,
    guide=SCORE_GUIDE,
    **_SWITCH,
)
PHRASE_CREDIT_FLOOR = _knob(
    "graded_correctness",
    FLOOR_PHRASE_TITLE,
    FLOOR_PHRASE_HELP,
    PHRASE_FLOOR,
    ge=0.0,
    le=1.0,
    step=0.01,
    format="percent",
)
SCORE_SPEED = Field(
    True, title=SPEED_TITLE, description=SPEED_HELP, guide=SCORE_GUIDE, **_SWITCH
)
# One row: "Grace before speed counts: [2.0] s + [0.5] s per extra key phrase".
GRACE_SECONDS = _knob(
    "score_speed",
    GRACE_TITLE,
    GRACE_HELP,
    GRACE_S,
    ge=0.0,
    le=10.0,
    step=0.25,
    unit=_SECONDS,
    inline_with="grace_per_extra_phrase_seconds",
    inline_joiner=Text("+", "+"),
)
GRACE_PER_PHRASE = _knob(
    "score_speed",
    GRACE_PER_PHRASE_TITLE,
    GRACE_HELP,
    GRACE_PER_EXTRA_PHRASE_S,
    ge=0.0,
    le=5.0,
    step=0.25,
    unit=_PER_EXTRA_PHRASE,
)
SLOW_SCORE = _knob(
    "score_speed",
    SLOW_TITLE,
    SLOW_HELP,
    SLOW_FLOOR,
    ge=0.0,
    le=1.0,
    step=0.05,
    format="percent",
)
SCORE_HESITATION = Field(
    True,
    title=HESITATION_TITLE,
    description=HESITATION_HELP,
    guide=SCORE_GUIDE,
    **_SWITCH,
)
HESITATION_COST = _knob(
    "score_hesitation",
    COST_TITLE,
    COST_HELP,
    COST,
    ge=0.0,
    le=0.25,
    step=0.01,
    format="percent",
)
HESITATION_CAP = _knob(
    "score_hesitation",
    CAP_TITLE,
    CAP_HELP,
    CAP,
    ge=0.0,
    le=0.5,
    step=0.05,
    format="percent",
)
PER_PHRASE = Field(
    True,
    title=PER_PHRASE_TITLE,
    section=SPOKEN_SCORE,
    requires="self_correction_penalty",
    description=PER_PHRASE_HELP,
    guide=SCORE_GUIDE,
)
