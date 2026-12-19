"""The words of the spoken score's settings, and the fields that carry them (pure).

The Spoken score group folds away right before Grading, in two rows: the grace before speed counts
(with more per extra key phrase) and the slow score. Hesitation's row sits in Grading itself,
beside the self-correction penalty: what each hesitation costs, the most, and how long a pause
counts, on one row. Every factor of the spoken score
(:mod:`~..matching.score`) always counts; a hesitation cost of 0 switches hesitation off. A note
type or one card of it may have its own of each (``per_note_type=True``). Each tooltip carries
an example and links the guide's "How the spoken score is worked out".

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards import sections
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import (
    CAP,
    COST,
    LONG_PAUSE_S,
)
from omnia.plugins.reviewing.voice_answer.matching.score.speed import (
    GRACE_PER_EXTRA_PHRASE_S,
    GRACE_S,
    SLOW_FLOOR,
)

#: The guide heading that explains the formula (each ⓘ's "See how →").
SCORE_GUIDE = "voice-answer/README.md#how-the-spoken-score-is-worked-out"
_SECONDS = Text("s", "giây")

GRACE_TITLE = Text(
    "Grace period before speed counts", "Thời gian ân hạn trước khi tính tốc độ"
)
GRACE_HELP = Help(
    what=Text(
        "Start speaking within this and speed costs nothing.",
        "Bắt đầu nói trong khoảng này thì tốc độ không trừ gì.",
    ),
    why=Text(
        "Time to flip and read the card; a longer answer takes longer to gather.",
        "Thời gian để lật và đọc thẻ; câu trả lời dài hơn cần thêm thời gian để nghĩ.",
    ),
    formula=Text(
        "grace = first number + second number × (key phrases − 1).",
        "ân hạn = số thứ nhất + số thứ hai × (số cụm từ khóa − 1).",
    ),
    example=Text(
        "4 key phrases → 2.0 + 3 × 0.5 = 3.5 s; one key phrase → 2.0 s.",
        "4 cụm từ khóa → 2,0 + 3 × 0,5 = 3,5 giây; một cụm từ khóa → 2,0 giây.",
    ),
    details=Text(
        "After the grace the score falls in a straight line to Score for a slow "
        "answer.",
        "Sau thời gian ân hạn, điểm giảm đều tới Điểm khi trả lời chậm.",
    ),
    watch_out=Text(
        "Manual mode is not timed (you choose when to press), so speed counts 100% "
        "there.",
        "Chế độ Thủ công không tính giờ (bạn tự chọn lúc nhấn), nên tốc độ luôn tính "
        "100%.",
    ),
)
GRACE_PER_PHRASE_TITLE = Text(
    "More grace per extra key phrase", "Thêm ân hạn cho mỗi cụm từ khóa"
)
_PER_EXTRA_PHRASE = Text("s per extra key phrase", "giây cho mỗi cụm từ khóa thêm")
SLOW_TITLE = Text("Score for a slow answer", "Điểm khi trả lời chậm")
SLOW_HELP = Help(
    what=Text(
        "The lowest speed factor, reached when you start at Wait for you to speak "
        "(Listening).",
        "Hệ số tốc độ thấp nhất, khi bạn bắt đầu nói ở mốc Chờ bạn bắt đầu nói (Nghe).",
    ),
    why=Text(
        "A right answer you were slow to start lands a lower grade.",
        "Câu trả lời đúng mà bạn bắt đầu chậm sẽ được điểm thấp hơn.",
    ),
    formula=Text(
        "The score is multiplied by it.",
        "Điểm được nhân với nó.",
    ),
    example=Text(
        "Defaults (grace 2 s, wait 6 s, 75%): started after 4 s → × 0.88; just before "
        "the wait ends → × 0.75, so a perfect answer scores 75% → Hard.",
        "Mặc định (ân hạn 2 giây, chờ 6 giây, 75%): bắt đầu sau 4 giây → × 0,88; ngay "
        "trước khi hết giờ chờ → × 0,75, nên câu trả lời đúng hết được 75% → Hard.",
    ),
)
HESITATION_TITLE = Text("Penalty for hesitating", "Mức trừ khi ngập ngừng")
HESITATION_HELP = Help(
    what=Text(
        "What each hesitation costs, the most they cost together, and how long a "
        "pause counts.",
        "Mỗi lần ngập ngừng bị trừ bao nhiêu, tổng cộng bị trừ tối đa bao nhiêu, và "
        "khoảng ngừng dài bao lâu thì được tính.",
    ),
    why=Text(
        "Fillers (um, uh, er, hmm), long pauses between words and stretched sounds "
        "(“sooo”) lower the score of an answer you had to search for.",
        "Từ đệm (um, uh, er, hmm), khoảng ngừng dài giữa các từ và âm kéo dài "
        "(“sooo”) làm giảm điểm của câu trả lời mà bạn phải nghĩ mới ra.",
    ),
    formula=Text(
        "penalty = min(cap, max(0, hesitations − key phrases) × cost): one per key "
        "phrase is free.",
        "mức trừ = min(tối đa, max(0, số lần ngập ngừng − số cụm từ khóa) × mức mỗi "
        "lần): mỗi cụm từ khóa được miễn một lần.",
    ),
    example=Text(
        "5% each, at most 15%: “um… evoke” (a filler and a pause, one key phrase) → "
        "one extra → −5%; two key phrases and four hesitations → two extra → −10%.",
        "5% mỗi lần, tối đa 15%: “um… evoke” (một từ đệm và một khoảng ngừng, một cụm "
        "từ khóa) → thừa một lần → −5%; hai cụm từ khóa và bốn lần ngập ngừng → thừa "
        "hai lần → −10%.",
    ),
    details=Text(
        "A pause between two words longer than the last number counts when the speech "
        "model times its words (else each “…” it writes between two words): at 1.2 s, "
        "1.6 s between two words is one hesitation, 0.7 s none.",
        "Khoảng ngừng giữa hai từ dài hơn số cuối được tính khi model giọng nói có "
        "thời gian của từng từ (nếu không, mỗi dấu “…” nó ghi giữa hai từ): ở 1,2 "
        "giây, 1,6 giây giữa hai từ là một lần ngập ngừng, 0,7 giây thì không.",
    ),
    watch_out=Text(
        "0%: hesitation is left out of the score.",
        "0%: không tính ngập ngừng vào điểm.",
    ),
)
CAP_TITLE = Text("Most hesitation can cost", "Mức trừ ngập ngừng tối đa")
LONG_PAUSE_TITLE = Text(
    "Pause that counts as hesitation", "Khoảng ngừng được tính là ngập ngừng"
)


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


def _grading_row(title: Text, help_text: Text, default: Any, **limits: Any) -> Any:
    """A hesitation row in Grading, beside the self-correction penalty."""
    limits.setdefault("requires", "grade_from_coverage")
    return Field(
        default,
        per_note_type=True,
        title=title,
        section=sections.GRADING,
        description=help_text,
        guide=SCORE_GUIDE,
        **limits,
    )


# One row: "Hesitation: [5]% per hesitation, at most [15]%, a pause over [1.2] s counts".
HESITATION_COST = _grading_row(
    HESITATION_TITLE,
    HESITATION_HELP,
    COST,
    ge=0.0,
    le=0.25,
    step=0.01,
    format="percent",
    inline_with="hesitation_cap",
    inline_joiner=Text("per hesitation, at most", "mỗi lần, tối đa"),
)
HESITATION_CAP = _grading_row(
    CAP_TITLE,
    HESITATION_HELP,
    CAP,
    ge=0.0,
    le=0.5,
    step=0.05,
    format="percent",
    inline_with="hesitation_long_pause_seconds",
    inline_joiner=Text(", a pause over", ", khoảng ngừng trên"),
)
LONG_PAUSE = _grading_row(
    LONG_PAUSE_TITLE,
    HESITATION_HELP,
    LONG_PAUSE_S,
    ge=0.3,
    le=5.0,
    step=0.1,
    unit=Text("s counts", "giây được tính"),
)
