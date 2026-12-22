"""Answer Grading's settings model (the plugin's own Pydantic v1 config).

Two sections (ADR-094): **Typing**, the bands a typed answer's accuracy falls into, and
**Choice**, the bands a picked option or a template's own quiz falls into, with its slow
deduction. Every band and mark may differ per note type (ADR-090).

Co-located with the plugin; the generic settings form is derived from it via
:func:`omnia.core.components.config.schema.schema_from_model`. Field descriptions become GUI
tooltips and ``ge``/``le`` bounds drive the numeric widgets.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, root_validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Band, Bands
from omnia.core.language.i18n import Help, Text
from omnia.plugins.grading.answer_grading.scoring.comparison import BAND_OFF

_TYPING = Text("Typing", "Gõ")
_CHOICE = Text("Choice", "Chọn")
_STATS = Text("Statistics", "Thống kê")

# Omitted from the serialized form while never set — see AnswerGradingSettings.dict. Listed
# once so the prune cannot drift from the set it covers.
_PRUNE_WHILE_UNSET = (
    "high_threshold",
    "high_ease",
    "again_threshold",
    "again_ease",
    "choice_hard_from",
    "choice_good_from",
    "choice_slow_seconds",
    "choice_slow_penalty",
    "case_sensitive",
)

# The three cutoffs and the four bands between them, drawn by the settings page as ONE track.
# Each band's grade is fixed by where it sits; the toggle only says whether it acts. The top
# band closes when its cutoff is stored as 0, which is how every build has stored "no Easy
# band" — so the page writes exactly what an older build already reads as off.
_BANDS = Bands(
    title=Text("Grade bands for typed answers", "Các dải điểm khi gõ"),
    cutoffs=("again_threshold", "threshold", "high_threshold"),
    bands=(
        # The grader's own "off" value, so the page and the grader cannot disagree about it. The
        # tones follow Anki's own answer buttons: Again red, Hard amber, Good green, Easy blue.
        Band("again_ease", "Again", "again", BAND_OFF, "danger"),
        Band("fail_ease", "Hard", "hard", BAND_OFF, "warning"),
        Band("pass_ease", "Good", "good", BAND_OFF, "success"),
        Band("high_ease", "Easy", "easy", BAND_OFF, "info"),
    ),
    off_label=Text("No", "Không"),
    top_closed=0.0,
)

# A choice or a quiz grades Again, Hard or Good: never Easy (a pick shows recognition, not more),
# and no band can be switched off, so a pick is always graded.
_CHOICE_BANDS = Bands(
    title=Text("Grade bands for choices", "Các dải điểm khi chọn"),
    cutoffs=("choice_hard_from", "choice_good_from"),
    bands=(
        Band("", "Again", tone="danger"),
        Band("", "Hard", tone="warning"),
        Band("", "Good", tone="success"),
    ),
    off_label=Text("No", "Không"),
)


class AnswerGradingSettings(PersistedModel):
    """Settings for Answer Grading: its Typing section, then its Choice section.

    Three cutoffs on the accuracy ratio make four bands — Again, Hard, Good, Easy, low to high
    — and each band can be switched to ``"no"`` (stage nothing; your own press stands). See
    :class:`omnia.plugins.grading.answer_grading.scoring.comparison.GradingBands` for how the cutoffs are read.

    The grade toggles once took a free choice of grade (a fail could be Again, a pass Easy). Those
    values are TRANSLATED on load into the band layout that grades the same, never rejected:
    these settings are synced, so a value written by an older build is normal traffic (ADR-024).
    """

    threshold: float = Field(
        0.7,
        per_note_type=True,
        section=_TYPING,
        ge=0.0,
        le=1.0,
        title=Text("Pass mark", "Mốc đạt"),
        # One track for all three cutoffs and the four band toggles: the bands between the
        # marks ARE the setting, and separate rows make the reader reconstruct them.
        bands=_BANDS,
        description=Help(
            what=Text(
                "How accurately you typed decides the grade: three marks split the "
                "score into four bands, Again, Hard, Good, Easy, low to high.",
                "Độ chính xác khi gõ quyết định điểm: ba mốc chia điểm thành bốn dải, "
                "Again, Hard, Good, Easy, từ thấp đến cao.",
            ),
            why=Text(
                "With FSRS, Hard means remembered with difficulty and Again means "
                "forgotten.",
                "Với FSRS, Hard nghĩa là nhớ nhưng vất vả, còn Again nghĩa là đã quên.",
            ),
            example=(
                Text(
                    "An Again mark below the pass mark records a mostly wrong answer "
                    "as forgotten without failing every typo.",
                    "Mốc Again đặt dưới mốc đạt sẽ ghi một câu trả lời sai gần hết là "
                    "đã quên mà không đánh trượt mọi lỗi gõ nhầm.",
                ),
                Text(
                    "An Easy mark at 1.00 keeps Easy for perfect answers.",
                    "Mốc Easy ở 1.00 dành Easy cho câu trả lời hoàn hảo.",
                ),
            ),
            details=(
                Text(
                    "Drag a mark, or click it and use the arrow keys; its value shows "
                    "above it.",
                    "Kéo một mốc, hoặc nhấn vào nó rồi dùng các phím mũi tên; giá trị "
                    "hiện phía trên mốc.",
                ),
                Text(
                    "Click a band to switch it to No: your own key press then stands.",
                    "Bấm vào một dải để chuyển nó sang Không: khi đó phím bạn nhấn "
                    "được giữ nguyên.",
                ),
                Text(
                    "Drag the Easy mark past the right end of the track to remove the "
                    "Easy band.",
                    "Kéo mốc Easy ra quá đầu bên phải của thanh để bỏ dải Easy.",
                ),
            ),
        ),
    )
    # The optional BOTTOM cutoff. With FSRS, Hard means "recalled, with difficulty" — right for
    # a typo, wrong for an answer that was mostly wrong. Zero means no Again band; a value above
    # ``threshold`` is read as ``threshold``, which makes every fail Again.
    again_threshold: float = Field(
        0.0,
        per_note_type=True,
        section=_TYPING,
        ge=0.0,
        le=1.0,
        title=Text("Again below", "Again khi dưới"),
        description=Help(
            what=Text(
                "Below this score the answer is graded Again (forgotten).",
                "Dưới điểm này, câu trả lời được chấm Again (đã quên).",
            ),
            why=Text(
                "A mostly wrong answer counts as forgotten, not just hard.",
                "Câu trả lời sai gần hết được tính là đã quên, không chỉ là khó.",
            ),
            watch_out=Text(
                "0: no Again band; every fail is Hard.",
                "0: không có dải Again; mọi lần trượt đều là Hard.",
            ),
        ),
    )
    # The optional TOP cutoff. Zero means no Easy band — and so does any value below
    # ``threshold``, because a top band starting under the pass mark is not a band. Degrading
    # rather than rejecting is deliberate: this is a SYNCED value, so a nonsensical pair can
    # arrive from another device or another release, and a grader that refuses to load is worse
    # than one that grades the way it always did. Equal to ``threshold`` (above 0) means every
    # pass is Easy.
    high_threshold: float = Field(
        0.0,
        per_note_type=True,
        section=_TYPING,
        ge=0.0,
        le=1.0,
        title=Text("Easy from", "Easy từ"),
        description=Help(
            what=Text(
                "At or above this score the answer is graded Easy.",
                "Từ điểm này trở lên, câu trả lời được chấm Easy.",
            ),
            why=Text(
                "A near-perfect answer moves the card further out than Good.",
                "Câu trả lời gần như hoàn hảo đẩy thẻ đi xa hơn Good.",
            ),
            example=Text(
                "1.00: only a perfect answer is Easy.",
                "1.00: chỉ câu trả lời hoàn hảo mới là Easy.",
            ),
            watch_out=Text(
                "off (0): no Easy band; every pass is Good.",
                "tắt (0): không có dải Easy; mọi lần đạt đều là Good.",
            ),
        ),
    )
    # The four band toggles: each band's own grade, or "no" (stage nothing — the user's own key
    # press stands). ``Literal`` both validates the value and drives the settings form.
    again_ease: Literal["again", "no"] = Field(
        "again",
        per_note_type=True,
        section=_TYPING,
        title=Text("Again band", "Dải Again"),
        description=Help(
            what=Text(
                "Below the Again mark: grade Again, or No to leave your own press.",
                "Dưới mốc Again: chấm Again, hoặc Không để giữ nút bạn nhấn.",
            ),
            why=Text(
                "Turn the band off when you would rather judge a wrong answer "
                "yourself.",
                "Tắt dải này khi bạn muốn tự đánh giá câu trả lời sai.",
            ),
        ),
    )
    fail_ease: Literal["hard", "no"] = Field(
        "hard",
        per_note_type=True,
        section=_TYPING,
        title=Text("Hard band", "Dải Hard"),
        description=Help(
            what=Text(
                "From the Again mark to the pass mark: grade Hard, or No.",
                "Từ mốc Again tới mốc đạt: chấm Hard, hoặc Không.",
            ),
            why=Text(
                "Turn the band off when you would rather judge a near miss yourself.",
                "Tắt dải này khi bạn muốn tự đánh giá câu trả lời gần đúng.",
            ),
        ),
    )
    pass_ease: Literal["good", "no"] = Field(
        "good",
        per_note_type=True,
        section=_TYPING,
        title=Text("Good band", "Dải Good"),
        description=Help(
            what=Text(
                "From the pass mark to the Easy mark: grade Good, or No.",
                "Từ mốc đạt tới mốc Easy: chấm Good, hoặc Không.",
            ),
            why=Text(
                "Turn the band off when you would rather judge a pass yourself.",
                "Tắt dải này khi bạn muốn tự đánh giá câu trả lời đạt.",
            ),
        ),
    )
    high_ease: Literal["easy", "no"] = Field(
        "easy",
        per_note_type=True,
        section=_TYPING,
        title=Text("Easy band", "Dải Easy"),
        description=Help(
            what=Text(
                "At or above the Easy mark: grade Easy, or No.",
                "Từ mốc Easy trở lên: chấm Easy, hoặc Không.",
            ),
            why=Text(
                "Turn the band off when you would rather choose Easy yourself.",
                "Tắt dải này khi bạn muốn tự chọn Easy.",
            ),
        ),
    )
    # Anki's comparison is case-sensitive: "thursday" for "Thursday" is marked a wrong letter.
    # Off, a stretch of the answer that differs from the key only by case counts as right
    # (``answer.js`` measures both ways; the card's own setting picks one).
    case_sensitive: bool = Field(
        True,
        per_note_type=True,
        section=_TYPING,
        title=Text("Letter case counts", "Tính chữ hoa, chữ thường"),
        description=Help(
            what=Text(
                "Whether a letter typed in the wrong case (thursday for Thursday) counts "
                "as a wrong letter, as Anki's comparison marks it.",
                "Một chữ gõ sai kiểu hoa, thường (thursday thay cho Thursday) có bị tính "
                "là chữ sai hay không, như phần so sánh của Anki đánh dấu.",
            ),
            why=Text(
                "Some answers are right whatever their case: only their spelling "
                "matters.",
                "Có những câu trả lời đúng dù viết hoa hay thường: chỉ chính tả của "
                "chúng là quan trọng.",
            ),
            watch_out=Text(
                "Off: only the case is forgiven; a wrong or missing letter still counts. "
                "Anki still shows the case as a mistake on the card.",
                "Tắt: chỉ bỏ qua kiểu hoa, thường; chữ sai hay thiếu vẫn bị tính. Trên "
                "thẻ, Anki vẫn đánh dấu chữ sai kiểu hoa, thường là lỗi.",
            ),
        ),
    )

    # --- Choice: an option picked, or a template's own quiz (ADR-094) ---------------------
    choice_hard_from: float = Field(
        0.5,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        section=_CHOICE,
        title=Text("Hard from", "Hard từ"),
        bands=_CHOICE_BANDS,
        description=Help(
            what=Text(
                "The share answered right decides the grade; two marks split it into "
                "Again, Hard and Good.",
                "Tỉ lệ trả lời đúng quyết định điểm; hai mốc chia nó thành Again, "
                "Hard và Good.",
            ),
            why=Text(
                "A choice or quiz card is graded without a key press.",
                "Thẻ chọn hay bài kiểm tra được chấm mà không cần nhấn nút.",
            ),
            example=Text(
                "One option picked is 100% or 0%; a quiz is the share of its "
                "questions answered right.",
                "Chọn một đáp án là 100% hoặc 0%; một bài kiểm tra là tỉ lệ câu bạn "
                "làm đúng.",
            ),
            details=(
                Text(
                    "Drag a mark, or click it and use the arrow keys.",
                    "Kéo một mốc, hoặc nhấn vào nó rồi dùng các phím mũi tên.",
                ),
                Text(
                    "No help deduction applies here: a choice is already the easy "
                    "form. A slow answer loses the deduction for a slow answer below.",
                    "Không trừ điểm trợ giúp ở đây: chọn đã là dạng dễ. Trả lời chậm "
                    "bị trừ theo mục Trừ điểm khi trả lời chậm bên dưới.",
                ),
                Text(
                    "A Memory Stages Level 2 round lifts the score by its reward "
                    "first (a wrong pick: 50%, Hard).",
                    "Một lượt Level 2 của Memory Stages nâng điểm theo phần thưởng "
                    "của nó trước (chọn sai: 50%, Hard).",
                ),
            ),
            watch_out=Text(
                "A choice is never graded Easy: picking shows you recognise the "
                "answer, not that you can produce it.",
                "Chọn không bao giờ được chấm Easy: chọn đúng cho thấy bạn nhận ra "
                "đáp án, chưa phải tự nhớ ra nó.",
            ),
        ),
    )
    choice_good_from: float = Field(
        0.8,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        section=_CHOICE,
        title=Text("Good from", "Good từ"),
        description=Help(
            what=Text(
                "At or above this score a choice or quiz is graded Good.",
                "Từ điểm này trở lên, câu chọn hay bài kiểm tra được chấm Good.",
            ),
            why=Text(
                "Sets how much of a quiz must be right to count as a clean pass.",
                "Đặt bao nhiêu phần của bài kiểm tra phải đúng để tính là đạt trọn.",
            ),
            example=Text(
                "80%: four of five questions right is Good; three is Hard.",
                "80%: đúng bốn trên năm câu là Good; ba câu là Hard.",
            ),
        ),
    )
    choice_slow_seconds: float = Field(
        10.0,
        per_note_type=True,
        ge=0.0,
        le=600.0,
        section=_CHOICE,
        title=Text("Slower than (seconds per question)", "Chậm hơn (giây mỗi câu)"),
        unit=Text("s", "giây"),
        off_label=Text("Never", "Không bao giờ"),
        on_value=10,
        description=Help(
            what=Text(
                "An answer that took longer than this per question counts as slow.",
                "Câu trả lời mất lâu hơn ngần này cho mỗi câu thì tính là chậm.",
            ),
            why=Text(
                "A right pick you had to hunt for is not as solid as a quick one.",
                "Chọn đúng mà phải dò lâu thì chưa chắc bằng chọn nhanh.",
            ),
            example=Text(
                "A quiz of 4 questions has 4 × this before it is slow.",
                "Một bài kiểm tra 4 câu có 4 × khoảng này trước khi bị tính là chậm.",
            ),
            watch_out=Text(
                "Never: speed does not matter.",
                "Không bao giờ: tốc độ không quan trọng.",
            ),
        ),
    )
    choice_slow_penalty: float = Field(
        0.25,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        section=_CHOICE,
        title=Text("Deduction for a slow answer", "Trừ điểm khi trả lời chậm"),
        format="percent",
        description=Help(
            what=Text(
                "What a slow answer loses from its score.",
                "Câu trả lời chậm bị trừ bao nhiêu điểm.",
            ),
            why=Text(
                "A slow right pick lands lower, so the card comes back sooner.",
                "Chọn đúng nhưng chậm được điểm thấp hơn, nên thẻ quay lại sớm hơn.",
            ),
            formula=Text(
                "score × (1 − this)",
                "điểm × (1 − mức này)",
            ),
            example=Text(
                "At 25%, a slow right pick scores 75%: Hard with the default marks.",
                "Ở 25%, chọn đúng nhưng chậm được 75%: Hard với các mốc mặc định.",
            ),
        ),
    )

    # --- Statistics: one switch for both stats tabs (Typing and Choice) --------------------
    show_stats: bool = Field(
        True,
        title=Text("Show the statistics panel", "Hiện bảng thống kê"),
        section=_STATS,
        description=Help(
            what=Text(
                "Add an Answer Grading panel to Anki's Statistics screen, with a tab "
                "for each section.",
                "Thêm bảng Answer Grading vào màn hình Statistics của Anki, mỗi phần "
                "một thẻ.",
            ),
            why=Text(
                "See how accurate your typing and picking are over time.",
                "Xem độ chính xác khi gõ và khi chọn của bạn theo thời gian.",
            ),
            details=(
                Text(
                    "Typing: an interactive donut plus a Good/Bad/Miss/Empty "
                    "breakdown.",
                    "Gõ: một biểu đồ tròn tương tác cùng bảng chia "
                    "Good/Sai/Thiếu/Trống.",
                ),
                Text(
                    "Choice: how often you picked right, how long it took, by note "
                    "type.",
                    "Chọn: bạn chọn đúng thường tới đâu, mất bao lâu, theo từng note "
                    "type.",
                ),
            ),
            watch_out=Text(
                "Off: the grader still runs; only the stats panel is hidden.",
                "Tắt: bộ chấm vẫn chạy; chỉ bảng thống kê bị ẩn.",
            ),
        ),
    )

    # pydantic v1's root_validator is untyped, so mypy calls the decorated method untyped.
    @root_validator(pre=True)  # type: ignore[misc]
    @classmethod
    def _translate_legacy_grades(cls, values: dict[str, Any]) -> dict[str, Any]:
        """Rewrite a grade the narrowed vocabulary no longer has into the bands that match it.

        Runs on every load and only ADDS keys when a rule fires, so a blob in the current
        vocabulary passes through untouched and a translated one is idempotent. Nothing is
        written back here — only a save from the settings panel persists the translation.
        """
        return _choice_marks_in_order(translate_legacy_grades(values))

    def dict(self, **kwargs: Any) -> dict[str, Any]:
        """Serialize, omitting the optional-cutoff keys while they have never been set.

        These settings live in the SYNCED collection blob, so a key written here reaches every
        device the profile touches — including ones on releases that predate the key. Omitting
        them keeps the stored form byte-identical for anybody who has not turned the second
        band on, which is the same discipline ``SmartNotesSettings`` applies to its own
        never-set keys.

        "Never set", not "equal to the default": a user who deliberately picks ``easy`` for the
        high band, when ``easy`` is already the default, has still made a choice — and would
        lose it on the next save if the prune were keyed on the value.

        Args:
            **kwargs: Passed through to :meth:`pydantic.BaseModel.dict` unchanged.

        Returns:
            The settings' serialized form, without the never-set optional-cutoff keys.
        """
        data: dict[str, Any] = super().dict(**kwargs)
        for key in _PRUNE_WHILE_UNSET:
            if key not in self.__fields_set__:
                data.pop(key, None)
        return data


def _choice_marks_in_order(values: dict[str, Any]) -> dict[str, Any]:
    """A Hard mark above the Good mark reads as the Good mark: no Hard band, never refused.

    Synced values can arrive in any pair (ADR-024); an unparseable mark is left for field
    validation.
    """
    hard, good = values.get("choice_hard_from"), values.get("choice_good_from")
    if hard is None or good is None:
        return values
    try:
        if float(hard) <= float(good):
            return values
    except (TypeError, ValueError):
        return values
    return {**values, "choice_hard_from": good}


def translate_legacy_grades(values: dict[str, Any]) -> dict[str, Any]:
    """Map the grade values an older build could store onto the fixed four-band layout.

    Each band's grade used to be a free choice; now it is fixed by position, so three stored
    values have no field of their own any more. Each is rewritten into the band layout that
    grades the same, never rejected (ADR-024): these settings are synced, and a refused value
    would switch the feature off on every device still running the older build's config.

    ========================  ====================================================
    stored                    becomes
    ========================  ====================================================
    ``high_ease="good"``      no Easy band: ``high_ease="easy"``, ``high_threshold=0``
    ``pass_ease="easy"``      Easy from the pass mark: ``pass_ease="good"``,
                              ``high_threshold=threshold``, ``high_ease="easy"``
    ``fail_ease="again"``     Again up to the pass mark: ``fail_ease="hard"``,
                              ``again_threshold=threshold``
    ========================  ====================================================

    Applied in that order, so a pass of Easy above a top band of Good (which no fixed layout
    can say) ends as "every pass is Easy". A value no build ever wrote ("medium") is left for
    field validation to refuse, and so is an unparseable ``threshold`` — the two rules that copy
    it are skipped rather than guessing.

    Args:
        values: The raw section, before field validation. Not modified.

    Returns:
        A shallow copy with the rules applied — or ``values`` itself when none fires.
    """
    rules = (
        values.get("high_ease") == "good",
        values.get("pass_ease") == "easy",
        values.get("fail_ease") == "again",
    )
    if not any(rules):
        return values
    out = dict(values)
    if rules[0]:
        out.update(high_ease="easy", high_threshold=0.0)
    try:
        default = AnswerGradingSettings.__fields__["threshold"].default
        threshold = float(out.get("threshold", default))
    except (TypeError, ValueError):
        return out
    if rules[1]:
        # ponytail: at threshold 0 "every pass is Easy" has no layout (a 0 Easy mark means no
        # Easy band), so it grades Good -- give the Easy band its own "from 0" value if anyone
        # ever stores that combination on purpose.
        out.update(pass_ease="good", high_threshold=threshold, high_ease="easy")
    if rules[2]:
        out.update(fail_ease="hard", again_threshold=threshold)
    return out
