"""What a card does once a spoken answer is written down (pure).

Two settings under Voice Answer's Advanced group, parent and child, which a note type or one
card of it may have its own of (Note types / cards):

* **Show the answer after transcribing** (``submit_after_transcribing``, on by default): the
  card flips once the answer is written down (on a typing card, after the answer goes into the
  box); off, the transcript waits for Enter;
* **When still nothing is heard** (``on_silence``), shown only while its parent is on, because when
  the parent is off nothing flips anyway: **Show the answer anyway** (the default: an empty
  answer flips like any other) or **Stay on the question** (a hands-free take that heard
  nothing — no speech before the start timeout, or no words in it — leaves the card on its
  question; the learner presses to answer again). A wrong answer still flips and is graded.

A value this build does not know reads as the default. A take
recorded by presses (Manual mode, or press-to-stop) that heard nothing has always stayed on its
question.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Help, Text

#: The child's values.
SHOW = "show"
STAY = "stay"
SILENCE_CHOICES = (SHOW, STAY)
SILENCE_LABELS = {
    SHOW: Text("Show the answer anyway", "Vẫn hiện đáp án"),
    STAY: Text("Stay on the question", "Ở lại câu hỏi"),
}
SHOW_TITLE = Text("Show the answer after transcribing", "Hiện đáp án sau khi chép lời")
SHOW_HELP = Help(
    what=Text(
        "The card flips by itself once your words are written down.",
        "Thẻ tự lật khi lời bạn đã được chép xong.",
    ),
    why=Text(
        "On a typing card they go into the answer box first, so Answer Grading grades "
        "them exactly as if you had typed; on a speaking card, what you said shows "
        "next to the model answer.",
        "Ở thẻ gõ đáp án, lời bạn được điền vào ô đáp án trước, nên Answer Grading "
        "chấm đúng như khi bạn gõ; ở thẻ nói, những gì bạn đã nói hiện cạnh đáp án "
        "mẫu.",
    ),
    watch_out=Text(
        "Off: the transcript waits; press Enter (or Show Answer) yourself.",
        "Tắt: bản chép lời chờ sẵn; bạn tự nhấn Enter (hoặc Show Answer).",
    ),
)
SILENCE_TITLE = Text("When still nothing is heard", "Khi vẫn không nghe thấy gì")
SILENCE_HELP = Help(
    what=Text(
        "What happens hands-free when you say nothing in time, once its listening "
        "again is over.",
        "Điều gì xảy ra ở chế độ rảnh tay khi bạn không nói gì kịp lúc, sau khi các "
        "lần nghe lại đã hết.",
    ),
    why=Text(
        "Stay on the question: press to answer again.",
        "Ở lại câu hỏi: nhấn để trả lời lại.",
    ),
    watch_out=Text(
        "Not when the answer is wrong: that still shows the answer and is graded.",
        "Không phải khi trả lời sai: lúc đó đáp án vẫn hiện và vẫn được chấm.",
    ),
)


@dataclass(frozen=True)
class AfterTranscribing:
    """What one card does once its spoken answer is written down.

    Attributes:
        shows_answer: Whether the card flips by itself (Show Answer is pressed for it).
        stays_when_silent: Whether a hands-free take that heard nothing leaves the card on its
            question instead of delivering an empty answer (only while it shows the answer).
    """

    shows_answer: bool = True
    stays_when_silent: bool = False

    @classmethod
    def of(cls, settings: Any) -> AfterTranscribing:
        """A card's choice, from the settings it reads (``submit_after_transcribing``,
        ``on_silence``)."""
        shows = settings.submit_after_transcribing is not False
        return cls(shows, shows and settings.on_silence == STAY)
