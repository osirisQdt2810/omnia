"""What a card does once a spoken answer is written down (pure).

Two settings, parent and child:

* **Show the answer after transcribing** (``submit_after_transcribing``): the card flips once
  the answer is written down (on a typing card, after the answer goes into the box);
* **When nothing is heard** (``on_silence``), shown only while its parent is on, because when
  the parent is off nothing flips anyway: **Show the answer anyway** (the default, the
  behaviour before the setting: an empty answer flips like any other) or **Stay on the
  question** (a hands-free take that heard nothing — no speech before the start timeout, or
  no words in it — leaves the card on its question; the learner presses to answer again). A
  wrong answer still flips and is graded.

Both are global, and a card's setup may override them under Advanced in Fields per note type:
its parent ("As set above", Show the answer, Wait for me) and, while that says Show the answer,
its child ("As set above", Show the answer anyway, Stay on the question). A value this build
does not know reads as "as set above". A take recorded by presses (Manual mode, or
press-to-stop) that heard nothing has always stayed on its question.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from pydantic import Field

from omnia.core.language.i18n import Text

AS_SET_ABOVE = ""
#: The parent's override values.
ON = "on"
OFF = "off"
PARENT_CHOICES = (AS_SET_ABOVE, ON, OFF)
PARENT_LABELS = {
    AS_SET_ABOVE: Text("As set above", "Như ở trên"),
    ON: Text("Show the answer", "Hiện đáp án"),
    OFF: Text("Wait for me", "Chờ tôi"),
}
#: The child's values.
SHOW = "show"
STAY = "stay"
SILENCE_CHOICES = (SHOW, STAY)
SILENCE_LABELS = {
    SHOW: Text("Show the answer anyway", "Vẫn hiện đáp án"),
    STAY: Text("Stay on the question", "Ở lại câu hỏi"),
}
_SILENCE_HELP = Text(
    "Hands-free, when you say nothing in time (not when the answer is wrong: that still "
    "shows the answer and is graded).\n• Stay on the question: press to answer again.",
    "Ở chế độ rảnh tay, khi bạn không nói gì kịp lúc (không phải khi trả lời sai: lúc đó "
    "đáp án vẫn hiện và vẫn được chấm).\n• Ở lại câu hỏi: nhấn để trả lời lại.",
)
#: The global child, declared here beside what reads it and assigned in the settings model
#: right under its parent (a new key, ADR-010: an older build ignores it and shows the answer).
ON_SILENCE = Field(
    SHOW,
    title=Text("When nothing is heard", "Khi không nghe thấy gì"),
    choices=SILENCE_CHOICES,
    choice_labels=SILENCE_LABELS,
    section=Text("Recording", "Ghi âm"),
    requires="submit_after_transcribing",
    description=_SILENCE_HELP,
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
    def of(cls, settings: Any, setup: Mapping[str, Any]) -> AfterTranscribing:
        """A card's choice: its setup's override, else Voice Answer's global settings."""
        parent = setup.get("submit_after_transcribing")
        if parent == OFF:
            return cls(False)
        if parent == ON:
            child = setup.get("on_silence")
            silence = child if child in SILENCE_CHOICES else settings.on_silence
            return cls(True, silence == STAY)
        shows = bool(settings.submit_after_transcribing)
        return cls(shows, shows and settings.on_silence == STAY)
