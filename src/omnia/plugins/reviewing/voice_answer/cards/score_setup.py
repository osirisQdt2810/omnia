"""The words of the spoken score's settings, and the fields that carry them (pure).

The Spoken score group folds away inside Grading, in three rows: the grace before speed counts
(with more per extra key phrase), the slow score, and what each hesitation costs up to its most.
Every factor of the spoken score (:mod:`~..matching.score`) always counts; a hesitation cost of
0 switches hesitation off. A note type or one card of it may have its own of each
(``per_note_type=True``). Each tooltip carries an example and links the guide's "How the spoken
score is worked out".

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards import sections
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import CAP, COST
from omnia.plugins.reviewing.voice_answer.matching.score.speed import (
    GRACE_PER_EXTRA_PHRASE_S,
    GRACE_S,
    SLOW_FLOOR,
)

#: The guide heading that explains the formula (each ⓘ's "See how →").
SCORE_GUIDE = "voice-answer/README.md#how-the-spoken-score-is-worked-out"
_SECONDS = Text("s", "giây")

GRACE_TITLE = Text("Grace", "Ân hạn")
GRACE_HELP = Text(
    "Start speaking within this and speed costs nothing: time to flip and read the card. "
    "The second number is added for each key phrase after the first, as a longer answer "
    "takes longer to gather.\n"
    "• 4 key phrases → 2.0 + 3 × 0.5 = 3.5 s; one key phrase → 2.0 s.\n"
    "• After the grace the score falls in a straight line to Slow score. Manual mode is "
    "not timed (you choose when to press), so speed counts 100% there.",
    "Bắt đầu nói trong khoảng này thì tốc độ không trừ gì: thời gian để lật và đọc thẻ. Số "
    "thứ hai được cộng thêm cho mỗi cụm từ khóa sau cụm đầu tiên, vì câu trả lời dài hơn cần "
    "thêm thời gian để nghĩ.\n"
    "• 4 cụm từ khóa → 2,0 + 3 × 0,5 = 3,5 giây; một cụm từ khóa → 2,0 giây.\n"
    "• Sau thời gian ân hạn, điểm giảm đều tới Điểm khi chậm. Chế độ Thủ công không tính giờ "
    "(bạn tự chọn lúc nhấn), nên tốc độ luôn tính 100%.",
)
GRACE_PER_PHRASE_TITLE = Text(
    "More grace per extra key phrase", "Thêm ân hạn cho mỗi cụm từ khóa"
)
_PER_EXTRA_PHRASE = Text("s per extra key phrase", "giây cho mỗi cụm từ khóa thêm")
SLOW_TITLE = Text("Slow score", "Điểm khi chậm")
SLOW_HELP = Text(
    "The lowest speed factor, reached when you start at Wait for you to speak (Listening); "
    "the score is multiplied by it.\n"
    "• Defaults (grace 2 s, wait 6 s, 75%): started after 4 s → × 0.88; just before the wait "
    "ends → × 0.75, so a perfect answer scores 75% → Hard.",
    "Hệ số tốc độ thấp nhất, khi bạn bắt đầu nói ở mốc Chờ bạn bắt đầu nói (Nghe); điểm "
    "được nhân với nó.\n"
    "• Mặc định (ân hạn 2 giây, chờ 6 giây, 75%): bắt đầu sau 4 giây → × 0,88; ngay trước "
    "khi hết giờ chờ → × 0,75, nên câu trả lời đúng hết được 75% → Hard.",
)
HESITATION_TITLE = Text("Hesitation", "Ngập ngừng")
HESITATION_HELP = Text(
    "What each hesitation costs, and the most they cost together. Fillers (um, uh, er, "
    "hmm), long pauses between words (the “…” the speech model writes) and stretched "
    "sounds (“sooo”) count; one per key phrase is free.\n"
    "• 5% each, at most 15%: “um… evoke” (a filler and a pause, one key phrase) → one "
    "extra → −5%; six extra → −15%.\n"
    "• Set the cost to 0 to leave hesitation out of the score.",
    "Mỗi lần ngập ngừng bị trừ bao nhiêu, và tổng cộng bị trừ tối đa bao nhiêu. Từ đệm (um, "
    "uh, er, hmm), khoảng ngừng dài giữa các từ (dấu “…” model chép lời ghi ra) và âm kéo "
    "dài (“sooo”) đều được tính; mỗi cụm từ khóa được miễn một lần.\n"
    "• 5% mỗi lần, tối đa 15%: “um… evoke” (một từ đệm và một khoảng ngừng, một cụm từ "
    "khóa) → thừa một lần → −5%; thừa sáu lần → −15%.\n"
    "• Đặt mức trừ là 0 để không tính ngập ngừng vào điểm.",
)
CAP_TITLE = Text("At most", "Tối đa")


def _row(title: Text, help_text: Text, default: float, **limits: Any) -> Any:
    """A row of the Spoken score group, shown while Grade spoken answers is on."""
    return Field(
        default,
        per_note_type=True,
        title=title,
        section=sections.SPOKEN_SCORE,
        requires="grade_from_coverage",
        description=help_text,
        guide=SCORE_GUIDE,
        **limits,
    )


# One row: "Grace: [2.0] s + [0.5] s per extra key phrase".
GRACE_SECONDS = _row(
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
GRACE_PER_PHRASE = _row(
    GRACE_PER_PHRASE_TITLE,
    GRACE_HELP,
    GRACE_PER_EXTRA_PHRASE_S,
    ge=0.0,
    le=5.0,
    step=0.25,
    unit=_PER_EXTRA_PHRASE,
)
SLOW_SCORE = _row(
    SLOW_TITLE,
    SLOW_HELP,
    SLOW_FLOOR,
    ge=0.0,
    le=1.0,
    step=0.05,
    format="percent",
)
# One row: "Hesitation: [5]% each, at most [15]%".
HESITATION_COST = _row(
    HESITATION_TITLE,
    HESITATION_HELP,
    COST,
    ge=0.0,
    le=0.25,
    step=0.01,
    format="percent",
    inline_with="hesitation_cap",
    inline_joiner=Text("each, at most", "mỗi lần, tối đa"),
)
HESITATION_CAP = _row(
    CAP_TITLE,
    HESITATION_HELP,
    CAP,
    ge=0.0,
    le=0.5,
    step=0.05,
    format="percent",
)
