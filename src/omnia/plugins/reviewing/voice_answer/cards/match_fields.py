"""The words of Voice Answer's answer-matching settings, and the fields that share them (pure).

Answer matching, and the self-correction penalty under Grading. A note type or one card of it
may have its own of each (``per_note_type=True``). Each tooltip is a plain explanation with an
example; the fields are declared here and assigned in the settings model.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards import sections
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    SELF_CORRECTION_PENALTY,
)

#: The guide heading that explains how Tolerant lines the words up (the ⓘ's "See how →").
TOLERANT_GUIDE = "voice-answer/README.md#4a-answer-match-b"

#: What every row of the answer check is for: the one judgement the verdict and the grade read.
_USED_FOR = Text(
    "Used for: verdict and grade. The verdict is the “Correct” / “Not quite” clip, Say it "
    "again, the early accept at a pause and the items on the back; the grade, the spoken "
    "score.",
    "Dùng cho: kết quả đúng/sai và điểm. Kết quả là câu đọc “Correct” / “Not quite”, Nói "
    "lại, việc chấp nhận sớm khi bạn ngừng và các mục ở mặt sau; điểm là điểm câu trả lời "
    "nói.",
)
STRATEGY_HELP = Help(
    what=Text(
        "Answer match, on an answer of one line of up to 15 words: how it is found in what "
        "you said. Exact: the words, fillers cleaned, must be the answer. Tolerant: wrong "
        "tries, fillers and restarts are forgiven, within the rows below. It is right when "
        "the words it found are the answer itself, and scores how closely they match.",
        "Khớp đáp án, trên đáp án một dòng tối đa 15 từ: cách tìm nó trong lời bạn nói. "
        "Chính xác: các từ, đã bỏ từ đệm, phải đúng là đáp án. Dễ tính: bỏ qua lần thử sai, "
        "từ đệm và việc nói lại, trong giới hạn của các dòng bên dưới. Nó đúng khi các từ tìm "
        "được chính là đáp án, và được điểm theo mức khớp.",
    ),
    why=_USED_FOR,
    example=(
        Text(
            "Exact: “handstand” ✓, “um handstand” ✓ (fillers are cleaned), “headstand "
            "handstand” ✗.",
            "Chính xác: “handstand” ✓, “um handstand” ✓ (từ đệm được bỏ), “headstand "
            "handstand” ✗.",
        ),
        Text(
            "Tolerant, “um the cat sa- the cat sat on a the mat” for “the cat sat on "
            "the mat”: all 6 words in order (100% ≥ Sentence match), 4 extra words ÷ "
            "6 = 0.7 ≤ 3, one restart: self-corrected.",
            "Dễ tính, “um the cat sa- the cat sat on a the mat” cho “the cat sat on "
            "the mat”: đủ 6 từ theo thứ tự (100% ≥ Khớp câu), 4 từ thừa ÷ 6 = 0,7 ≤ "
            "3, một lần nói lại: tự sửa.",
        ),
        Text(
            "Tolerant, “the cat on the mat” misses “sat” (83%): not said.",
            "Dễ tính, “the cat on the mat” thiếu “sat” (83%): chưa nói.",
        ),
    ),
    details=(
        Text(
            "“Correct” when the answer is said word for word, or this or the key phrases are "
            "right; the higher of their scores is the correctness the grade starts from.",
            "“Correct” khi đáp án được nói đúng từng từ, hoặc cách này hay các cụm từ khóa "
            "đúng; điểm cao hơn trong hai là độ đúng mà điểm số bắt đầu từ đó.",
        ),
        Text(
            "Tolerant forgives tries and restarts, and the box gets the answer as said "
            "cleanly (“the cat sat on the mat”).",
            "Dễ tính bỏ qua lần thử và nói lại, và ô đáp án nhận câu trả lời đã được làm "
            "sạch (“the cat sat on the mat”).",
        ),
    ),
)
TRIES_HELP = Help(
    what=Text(
        "With Tolerant, how many tries at one answer word count, the right one included; "
        "more is a guess, not an answer.",
        "Với Dễ tính, số lần thử cho một từ của đáp án được tính, kể cả lần đúng; nhiều hơn "
        "là đoán, không phải trả lời.",
    ),
    why=_USED_FOR,
    example=Text(
        "At 3: “headstand, handspring, handstand” ✓, a fourth try ✗.",
        "Với 3: “headstand, handspring, handstand” ✓, lần thử thứ tư ✗.",
    ),
)
SENTENCE_HELP = Help(
    what=Text(
        "With Tolerant, how much of a phrase or sentence answer you must say, in its "
        "order, for it to be found. A long answer without key phrases (over 15 words) is "
        "lined up whole and must reach this share too, or it scores 0.",
        "Với Dễ tính, bạn phải nói được bao nhiêu phần của đáp án là cụm từ hoặc câu, theo "
        "đúng thứ tự, thì nó mới được tìm thấy. Đáp án dài không có cụm từ khóa (hơn 15 từ) "
        "được xếp thẳng hàng cả câu và cũng phải đạt phần này, nếu không thì được 0.",
    ),
    why=_USED_FOR,
    example=Text(
        "At 90%: a 10-word sentence needs at least 9 words said in order.",
        "Với 90%: câu 10 từ cần ít nhất 9 từ được nói đúng thứ tự.",
    ),
)
EXTRA_HELP = Help(
    what=Text(
        "With Tolerant, how many other words may come with each answer word before the "
        "answer counts as a guess.",
        "Với Dễ tính, số từ khác được đi kèm mỗi từ của đáp án trước khi câu trả lời bị "
        "tính là đoán.",
    ),
    why=_USED_FOR,
    example=Text(
        "At 3: a one-word answer may come with up to 3 other words (“um, the answer "
        "is handstand” ✓).",
        "Với 3: đáp án một từ được kèm tối đa 3 từ khác (“um, the answer is "
        "handstand” ✓).",
    ),
)
PHRASE_HELP = Help(
    what=Text(
        "How much of each key phrase must line up with what you said, in its order, for it "
        "to count; below it the phrase scores 0. The key phrases are right when every one "
        "counts, and score their mean.",
        "Mỗi cụm từ khóa phải khớp với lời bạn nói, theo thứ tự, tới mức nào thì mới được "
        "tính; dưới mức đó cụm được 0. Các cụm từ khóa đúng khi cụm nào cũng được tính, và "
        "được điểm bằng trung bình của chúng.",
    ),
    why=_USED_FOR,
    example=Text(
        "0.6: “bounce back” for “bounce back quickly” lines up 67%: it counts.",
        "0.6: “bounce back” cho “bounce back quickly” khớp 67%: được tính.",
    ),
    details=Text(
        "Each word pairs from Word match; word forms match unless Reduce words to their "
        "stem is off.",
        "Mỗi từ được ghép từ mức Khớp từ; các dạng của từ vẫn khớp, trừ khi tắt Đưa về từ "
        "gốc.",
    ),
)
MEANING_HELP = Help(
    what=Text(
        "Also looks for each key phrase you missed said in other words, with a sentence "
        "embedding model, and adds a meaning line to the panel.",
        "Tìm thêm từng cụm từ khóa bạn bỏ sót mà được nói theo cách khác, bằng model nhúng "
        "câu, và thêm một dòng về nghĩa vào khung câu trả lời.",
    ),
    why=Text(
        "A phrase found by meaning counts as said and scores 1.0. Used for: verdict and "
        "grade, once it has run (it comes after the words: a verdict said before it reads "
        "the words alone).",
        "Cụm được tìm thấy theo nghĩa được tính là đã nói và được 1,0. Dùng cho: kết quả "
        "đúng/sai và điểm, khi nó đã chạy (nó đến sau phần so từ: kết quả đọc trước đó chỉ "
        "dựa vào từ).",
    ),
    example=Text(
        "“over time” for “in the long run”.",
        "“over time” cho “in the long run”.",
    ),
    details=Text(
        "Uses Voice Answer's Sentence embedding model, chosen just below once this is on "
        "(Omnia's default until you pick one). It lists the models installed on your "
        "endpoints, such as omnia-infer on this computer.",
        "Dùng model nhúng câu (sentence embedding) của Voice Answer, chọn ngay bên dưới khi "
        "mục này được bật (mặc định của Omnia cho tới khi bạn chọn). Danh sách gồm các model "
        "đã cài trên endpoint của bạn, như omnia-infer trên máy tính này.",
    ),
    watch_out=Text(
        "MiniLM reads English only; a multilingual model reads every language.",
        "MiniLM chỉ đọc tiếng Anh; model đa ngôn ngữ đọc được mọi ngôn ngữ.",
    ),
)
MEANING_CLOSE_HELP = Help(
    what=Text(
        "How close in meaning a missed phrase must be to count as said in other words; "
        "higher accepts only close paraphrases.",
        "Một cụm bị sót phải gần nghĩa tới mức nào thì được tính là đã nói theo cách khác; "
        "cao hơn chỉ nhận cách nói rất gần nghĩa.",
    ),
    why=Text(
        "Only Also check meaning: its meaning line and its credit to the spoken grade.",
        "Chỉ cho Kiểm tra cả nghĩa: dòng về nghĩa và phần điểm nó cộng cho điểm câu trả lời "
        "nói.",
    ),
)
WORD_MATCH_HELP = Help(
    what=Text(
        "The score at which a heard word counts as the answer word (spelling + sound "
        "+ word forms).",
        "Mức điểm mà từ nghe được được tính là từ của đáp án (chữ viết + âm + dạng "
        "từ).",
    ),
    why=_USED_FOR,
    example=Text(
        "“hacksaw” vs “hackstar” = 0.75 → not counted at 0.90.",
        "“hacksaw” và “hackstar” = 0,75 → không được tính ở 0,90.",
    ),
    details=(
        Text(
            "Below it the pair scores 0.",
            "Thấp hơn mức này thì cặp từ được 0 điểm.",
        ),
        Text(
            "Read by the Answer match and by each key phrase's line-up: a word written a "
            "little differently from what you said can still count.",
            "Được Khớp đáp án và việc xếp hàng từng cụm từ khóa dùng: từ được chép hơi khác "
            "với điều bạn nói vẫn có thể được tính.",
        ),
    ),
)
PENALTY_TITLE = Text("Penalty for self-correction", "Mức trừ khi tự sửa")
PENALTY_HELP = Help(
    what=Text(
        "What an answer found after wrong tries or a restart (“headstand… handstand”) "
        "loses from its score.",
        "Phần điểm bị trừ khi câu trả lời được tìm thấy sau vài lần thử sai hoặc nói "
        "lại (“headstand… handstand”).",
    ),
    why=Text(
        "A right answer reached by correcting yourself counts, but less than one said "
        "at once.",
        "Đáp án đúng nhờ tự sửa vẫn được tính, nhưng ít hơn đáp án nói đúng ngay.",
    ),
    formula=Text(
        "score × (1 − penalty), then the Grade bands like any score; with several key "
        "phrases, penalty ÷ key phrases.",
        "điểm × (1 − mức trừ), rồi vào Các dải điểm như mọi điểm khác; khi có nhiều "
        "cụm từ khóa, mức trừ ÷ số cụm từ khóa.",
    ),
    example=(
        Text(
            "25%: a full answer after one wrong try scores 100% × (1 − 0.25) = 75% → "
            "Hard (bands: Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy).",
            "25%: câu trả lời đủ sau một lần thử sai được 100% × (1 − 0,25) = 75% → "
            "Hard (các dải: Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy).",
        ),
        Text(
            "Three key phrases at 25% → −8% (25% ÷ 3).",
            "Ba cụm từ khóa với 25% → −8% (25% ÷ 3).",
        ),
    ),
    details=Text(
        "The correction is found once, on the whole short answer (at most 15 words): "
        "which key phrase was corrected is not known, so dividing by the key phrases "
        "only spreads its cost.",
        "Việc tự sửa được phát hiện một lần, trên cả câu trả lời ngắn (tối đa 15 từ): "
        "không biết cụm từ khóa nào được sửa, nên việc chia cho số cụm từ khóa chỉ là "
        "chia đều mức trừ.",
    ),
    watch_out=Text(
        "0%: graded as a fluent answer.",
        "0%: chấm như câu trả lời trôi chảy.",
    ),
)
PER_TRY_TITLE = Text("Per extra try", "Theo mỗi lần thử thêm")
PER_TRY_HELP = Help(
    what=Text(
        "The penalty is paid once per wrong try before the right one, each on what is "
        "left.",
        "Mức trừ được tính một lần cho mỗi lần thử sai trước lần đúng, mỗi lần trên "
        "phần còn lại.",
    ),
    why=Text(
        "More wrong tries cost more.",
        "Thử sai nhiều lần thì bị trừ nhiều hơn.",
    ),
    example=Text(
        "25% per try: one wrong try → 75%, two → 56% (0.75×0.75).",
        "25% mỗi lần: một lần thử sai → 75%, hai lần → 56% (0,75×0,75).",
    ),
    watch_out=Text(
        "Never above 100%.",
        "Không quá 100%.",
    ),
)
#: Where the word-match threshold may be set.
WORD_MATCH_RANGE = (0.5, 1.0)
#: Its default: stricter than the scorer's own floor (``ACCEPT``, which other checks share), so a
#: near word ("hacksaw" for "hackstar", 0.75; "headstand" for "handstand", 0.78) is not taken.
WORD_MATCH_DEFAULT = 0.9

#: The word-match threshold (Answer matching; every strategy and the spoken score read it).
WORD_MATCH = Field(
    WORD_MATCH_DEFAULT,
    per_note_type=True,
    ge=WORD_MATCH_RANGE[0],
    le=WORD_MATCH_RANGE[1],
    step=0.05,
    title=Text("Word match (spelling + sound)", "Khớp từ (chữ viết + âm)"),
    section=sections.ANSWER_MATCH,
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
    section=sections.SPOKEN_SCORE,
    requires="grade_from_coverage",
    description=PENALTY_HELP,
)
#: Whether it is paid per wrong try, shown only while there is a penalty to pay.
PER_TRY = Field(
    False,
    per_note_type=True,
    title=PER_TRY_TITLE,
    section=sections.SPOKEN_SCORE,
    requires="self_correction_penalty",
    description=PER_TRY_HELP,
)
