"""Teacher's Note: an AI model says how a free answer went, on a card that asks for one.

A lesson card asks for answers in the learner's own words, which no key can mark. With this
feature on for the note type, a text model reads each one: it ticks the things a good answer to
that question does, and says what was good, the one thing to fix and the learner's own answer
said better. The learner has the last word: they can change every tick. With it off, with no
model set up, or when the model fails, the learner ticks the answer and the card works the same.

A sample feature (ADR-040) that imports no other feature (ADR-019): it publishes
:class:`~.reviewer.NoteWriter` under a name, and whoever asks a card's questions finds it there.
It never gives a band or a score, and grades nothing itself: the ticks do, by the card's own bands.

This module is the feature and nothing else.

Modules and packages:

- ``asking``: The request to the model and its reply read (pure).
- ``reviewer``: Who writes the notes: the card's model, off the main thread.
- ``config``: The settings: on or off, and a model, for each note type and card.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.registry import register_sample_feature
from omnia.plugins.samples.sample.shared_features.teacher_note.config import (
    TeacherNoteNoteType,
    TeacherNoteSettings,
)
from omnia.plugins.samples.sample.shared_features.teacher_note.reviewer import (
    NoteWriter,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("teacher_note")
class TeacherNoteFeature(SampleFeature):
    """Has a text model say how each free answer of a lesson went."""

    name = "Teacher's Note"
    description = Text(
        "On a lesson card that asks for an answer in your own words, an AI model ticks what "
        "your answer does, and says what was good, one thing to fix and a better version of "
        "it. You can change every tick.",
        "Trên thẻ bài học cần trả lời bằng lời của bạn, một model AI đánh dấu những gì câu "
        "trả lời đã làm được, rồi nói điểm tốt, một điều cần sửa và cách nói hay hơn. Bạn đổi "
        "được mọi dấu.",
    )
    usage = Text(
        "Set up a text model in Omnia, then answer a question on a lesson card: the note comes "
        "a few seconds later, under your answer.",
        "Thiết lập một model văn bản trong Omnia, rồi trả lời một câu hỏi trên thẻ bài học: "
        "nhận xét hiện dưới câu trả lời sau vài giây.",
    )
    guide = "teacher-note"
    config_model = TeacherNoteSettings
    note_type_model = TeacherNoteNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        NoteWriter(ctx, scope).publish()

    def detach(self, ctx: PluginContext) -> None:
        NoteWriter.withdraw()
