"""Saying the verdict out loud when the answer shows, for eyes-free review (pure).

Three settings in the "On the answer" view of How recording starts (under Listening, beside the
other answer-side rows), which a note type or one card of it may have its own of (Note types /
cards), drawn as switches and a number:

* **Say the verdict when the answer shows** (``say_verdict``, off by default): a voice says
  whether the spoken answer was right before the card's own answer audio plays;
* **Pause before the answer audio** (``verdict_pause_seconds``, 1.0 s): the silence between the
  verdict and the card's audio, shown only while the parent is on;
* **Also say when correct** (``verdict_when_correct``, off by default): off, only a wrong or a
  missing answer is said, so a run of right answers stays quiet.

:class:`SpokenVerdictSetup` is what one card reads of them
(:mod:`~omnia.plugins.reviewing.voice_answer.feedback.verdict` says it).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards import sections

#: The Mode row's "On the answer" view (``listening.answer_side.fields.ON_THE_ANSWER``): the
#: rows of what the answer side does, beside "Say “done” to move on".
_ON_THE_ANSWER = "mode=answer"
#: The pause's default, and its bounds.
PAUSE_S = 1.0
_PAUSE_MIN_S = 0.3
_PAUSE_MAX_S = 3.0

SAY_VERDICT = Field(
    False,
    per_note_type=True,
    title=Text("Say the verdict when the answer shows", "Đọc kết quả khi hiện đáp án"),
    section=sections.LISTENING,
    view=_ON_THE_ANSWER,
    description=Help(
        what=Text(
            "A voice says whether your spoken answer was right as the answer side shows.",
            "Một giọng đọc cho biết câu trả lời nói của bạn đúng hay sai khi mặt đáp án hiện.",
        ),
        why=Text(
            "Eyes-free review with a headset: you hear the result without looking.",
            "Ôn không cần nhìn khi đeo tai nghe: bạn nghe kết quả mà không phải nhìn màn hình.",
        ),
        example=Text(
            "You say “pounds” for “pounce”: “Not quite”, a pause, then the card's audio.",
            "Bạn nói “pounds” cho “pounce”: “Not quite”, một khoảng nghỉ, rồi audio của thẻ.",
        ),
        details=(
            Text(
                "The words change at random each time (“Wrong”, “Nope”, “Missed it”…), "
                "never the same twice in a row.",
                "Câu đọc đổi ngẫu nhiên mỗi lần (“Wrong”, “Nope”, “Missed it”…), không lặp "
                "lại hai lần liền.",
            ),
            Text(
                "Correct: every key phrase reached its match; a short answer said exactly "
                "as written, word forms not counted.",
                "Đúng: mọi cụm từ khóa đều đạt mức khớp; câu trả lời ngắn nói đúng như đáp "
                "án, không tính các dạng khác của từ.",
            ),
            Text(
                "Nothing heard: “No answer”; a card not answered by voice says nothing.",
                "Không nghe thấy gì: “No answer”; thẻ không trả lời bằng giọng nói thì "
                "không đọc gì.",
            ),
        ),
        watch_out=Text(
            "It plays even when the deck does not play audio by itself; your card "
            "templates are never changed.",
            "Nó vẫn phát cả khi deck không tự phát audio; card template của bạn không bao "
            "giờ bị sửa.",
        ),
    ),
)
PAUSE = Field(
    PAUSE_S,
    per_note_type=True,
    ge=_PAUSE_MIN_S,
    le=_PAUSE_MAX_S,
    step=0.1,
    unit=Text("s", "giây"),
    title=Text("Pause before the answer audio", "Khoảng nghỉ trước audio đáp án"),
    section=sections.LISTENING,
    view=_ON_THE_ANSWER,
    requires="say_verdict",
    description=Help(
        what=Text(
            "The silence between the spoken verdict and the card's own answer audio.",
            "Khoảng lặng giữa câu đọc kết quả và audio đáp án của thẻ.",
        ),
        why=Text(
            "Time to take in the verdict before the answer is read.",
            "Thời gian để nghe rõ kết quả trước khi đáp án được đọc.",
        ),
        example=Text(
            "1.0 s: “Wrong”, one second of silence, then the answer's audio.",
            "1,0 giây: “Wrong”, một giây im lặng, rồi audio đáp án.",
        ),
        details=Text(
            "From 0.3 to 3 s; a card with no answer audio just hears the verdict.",
            "Từ 0,3 đến 3 giây; thẻ không có audio đáp án thì chỉ nghe câu đọc kết quả.",
        ),
    ),
)
WHEN_CORRECT = Field(
    False,
    per_note_type=True,
    title=Text("Also say when correct", "Đọc cả khi trả lời đúng"),
    section=sections.LISTENING,
    view=_ON_THE_ANSWER,
    requires="say_verdict",
    description=Help(
        what=Text(
            "A right answer is said too (“Correct”, “Exactly”, “Well done”…).",
            "Câu trả lời đúng cũng được đọc (“Correct”, “Exactly”, “Well done”…).",
        ),
        why=Text(
            "Off, only a wrong or missing answer is said, so right answers stay quiet.",
            "Khi tắt, chỉ câu trả lời sai hoặc thiếu được đọc, nên câu đúng thì yên lặng.",
        ),
    ),
)


@dataclass(frozen=True)
class SpokenVerdictSetup:
    """What one card reads of the spoken verdict's settings.

    Attributes:
        say: Whether the verdict is said when the answer shows.
        pause_s: The silence after it, before the card's own answer audio, in seconds.
        when_correct: Whether a right answer is said too.
    """

    say: bool = False
    pause_s: float = PAUSE_S
    when_correct: bool = False

    @classmethod
    def of(cls, settings: Any) -> SpokenVerdictSetup:
        """A card's choice, from the settings it reads (a value out of range is clamped)."""
        try:
            pause = float(getattr(settings, "verdict_pause_seconds", PAUSE_S))
        except (TypeError, ValueError):
            pause = PAUSE_S
        return cls(
            getattr(settings, "say_verdict", False) is True,
            min(_PAUSE_MAX_S, max(_PAUSE_MIN_S, pause)),
            getattr(settings, "verdict_when_correct", False) is True,
        )
