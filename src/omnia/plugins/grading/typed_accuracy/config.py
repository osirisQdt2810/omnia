"""Typing-accuracy settings model (the plugin's own Pydantic v1 config).

Co-located with the plugin; the generic settings form is derived from it via
:func:`omnia.core.components.config.schema.schema_from_model`. Field descriptions become GUI tooltips
and ``ge``/``le`` bounds drive the numeric widgets.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, root_validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Band, Bands
from omnia.core.language.i18n import Text
from omnia.plugins.grading.typed_accuracy.scoring.comparison import BAND_OFF

# Omitted from the serialized form while never set — see TypedAccuracySettings.dict. Listed
# once so the prune cannot drift from the set it covers.
_PRUNE_WHILE_UNSET = ("high_threshold", "high_ease", "again_threshold", "again_ease")

# The three cutoffs and the four bands between them, drawn by the settings page as ONE track.
# Each band's grade is fixed by where it sits; the toggle only says whether it acts. The top
# band closes when its cutoff is stored as 0, which is how every build has stored "no Easy
# band" — so the page writes exactly what an older build already reads as off.
_BANDS = Bands(
    title=Text("Grade bands", "Các dải điểm"),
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


class TypedAccuracySettings(PersistedModel):
    """Settings for the typing-accuracy grader.

    Three cutoffs on the accuracy ratio make four bands — Again, Hard, Good, Easy, low to high
    — and each band can be switched to ``"no"`` (stage nothing; your own press stands). See
    :class:`omnia.plugins.grading.typed_accuracy.scoring.comparison.GradingBands` for how the cutoffs are read.

    The grade toggles once took a free choice of grade (a fail could be Again, a pass Easy). Those
    values are TRANSLATED on load into the band layout that grades the same, never rejected:
    these settings are synced, so a value written by an older build is normal traffic (ADR-024).
    """

    threshold: float = Field(
        0.7,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        title=Text("Pass mark", "Mốc đạt"),
        # One track for all three cutoffs and the four band toggles: the bands between the
        # marks ARE the setting, and separate rows make the reader reconstruct them.
        bands=_BANDS,
        description=Text(
            "How accurately you typed decides the grade. Three marks split the score into "
            "four bands: Again, Hard, Good, Easy, low to high.\n"
            "• Drag a mark, or click it and use the arrow keys; its value shows above "
            "it.\n"
            "• Click a band to switch it to No: your own key press then stands.\n"
            "• Drag the Easy mark past the right end of the track to remove the Easy band.\n"
            "\n"
            "With FSRS, Hard means remembered with difficulty and Again means forgotten. "
            "An Again mark below the pass mark records a mostly wrong answer as forgotten "
            "without failing every typo; an Easy mark at 1.00 keeps Easy for perfect answers.",
            "Độ chính xác khi gõ quyết định điểm. Ba mốc chia điểm thành bốn dải: Again, "
            "Hard, Good, Easy, từ thấp đến cao.\n"
            "• Kéo một mốc, hoặc nhấn vào nó rồi dùng các phím mũi tên; giá trị hiện "
            "phía trên mốc.\n"
            "• Bấm vào một dải để chuyển nó sang Không: khi đó phím bạn nhấn được giữ "
            "nguyên.\n"
            "• Kéo mốc Easy ra quá đầu bên phải của thanh để bỏ dải Easy.\n"
            "\n"
            "Với FSRS, Hard nghĩa là nhớ nhưng vất vả, còn Again nghĩa là đã quên. Mốc Again "
            "đặt dưới mốc đạt sẽ ghi một câu trả lời sai gần hết là đã quên mà không đánh "
            "trượt mọi lỗi gõ nhầm; mốc Easy ở 1.00 dành Easy cho câu trả lời hoàn hảo.",
        ),
    )
    # The optional BOTTOM cutoff. With FSRS, Hard means "recalled, with difficulty" — right for
    # a typo, wrong for an answer that was mostly wrong. Zero means no Again band; a value above
    # ``threshold`` is read as ``threshold``, which makes every fail Again.
    again_threshold: float = Field(
        0.0,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        title=Text("Again below", "Again khi dưới"),
        description=Text(
            "Below this score the answer is graded Again (forgotten).\n"
            "• 0: no Again band; every fail is Hard.",
            "Dưới điểm này, câu trả lời được chấm Again (đã quên).\n"
            "• 0: không có dải Again; mọi lần trượt đều là Hard.",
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
        ge=0.0,
        le=1.0,
        title=Text("Easy from", "Easy từ"),
        description=Text(
            "At or above this score the answer is graded Easy.\n"
            "• off (0): no Easy band; every pass is Good.\n"
            "• 1.00: only a perfect answer is Easy.",
            "Từ điểm này trở lên, câu trả lời được chấm Easy.\n"
            "• tắt (0): không có dải Easy; mọi lần đạt đều là Good.\n"
            "• 1.00: chỉ câu trả lời hoàn hảo mới là Easy.",
        ),
    )
    # The four band toggles: each band's own grade, or "no" (stage nothing — the user's own key
    # press stands). ``Literal`` both validates the value and drives the settings form.
    again_ease: Literal["again", "no"] = Field(
        "again",
        per_note_type=True,
        title=Text("Again band", "Dải Again"),
        description=Text(
            "Below the Again mark: grade Again, or No to leave your own press.",
            "Dưới mốc Again: chấm Again, hoặc Không để giữ nút bạn nhấn.",
        ),
    )
    fail_ease: Literal["hard", "no"] = Field(
        "hard",
        per_note_type=True,
        title=Text("Hard band", "Dải Hard"),
        description=Text(
            "From the Again mark to the pass mark: grade Hard, or No.",
            "Từ mốc Again tới mốc đạt: chấm Hard, hoặc Không.",
        ),
    )
    pass_ease: Literal["good", "no"] = Field(
        "good",
        per_note_type=True,
        title=Text("Good band", "Dải Good"),
        description=Text(
            "From the pass mark to the Easy mark: grade Good, or No.",
            "Từ mốc đạt tới mốc Easy: chấm Good, hoặc Không.",
        ),
    )
    high_ease: Literal["easy", "no"] = Field(
        "easy",
        per_note_type=True,
        title=Text("Easy band", "Dải Easy"),
        description=Text(
            "At or above the Easy mark: grade Easy, or No.",
            "Từ mốc Easy trở lên: chấm Easy, hoặc Không.",
        ),
    )

    show_stats: bool = Field(
        True,
        title=Text("Show stats", "Hiện thống kê"),
        description=Text(
            "Add a typed-accuracy panel to Anki's Statistics screen.\n"
            "• An interactive donut plus a Good/Bad/Miss/Empty breakdown.\n"
            "• Off: the grader still runs; only the stats panel is hidden.",
            "Thêm bảng độ chính xác khi gõ vào màn hình Statistics của Anki.\n"
            "• Một biểu đồ tròn tương tác cùng bảng chia Good/Sai/Thiếu/Trống.\n"
            "• Tắt: bộ chấm vẫn chạy; chỉ bảng thống kê bị ẩn.",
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
        return translate_legacy_grades(values)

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
        default = TypedAccuracySettings.__fields__["threshold"].default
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
