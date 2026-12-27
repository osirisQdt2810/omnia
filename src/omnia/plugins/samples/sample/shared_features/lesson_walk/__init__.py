"""Idea by Idea: a card that asks a whole lesson, one idea after another.

A lesson card's front and back are a run of ideas: each is asked, answered and shown before the
next. The card's template draws all of it and works by itself. With this feature on for the note
type, Omnia's reviewing plugins do for each idea what they do for a card: Auto Flip times it, Voice
Answer hears it, says its verdict and moves on, Answer Grading grades it, all by their own
settings, and going on means the next idea. After the last one the card turns over, and it is
graded from its ideas (the lowest, their average or the share right), unless its page leaves the grade to the learner: a film scene, whose
dozens of lines are steps too, would nearly always be Again.

A sample feature (ADR-040) that imports no other feature (ADR-019): it asks its card in steps
through the core seam (:class:`~omnia.core.reviewer.side.CardSteps`), which the reviewing plugins
follow, and has typed and picked answers graded through
:class:`~omnia.core.reviewer.ease_pipeline.AnswerMarks`.

This module is the feature and nothing else.

Modules and packages:

- ``marking``: The ideas, what each came to, one showing's walk and the card's grade (pure).
- ``reviewer``: The reviewer glue: the steps, the page's messages, the grade.
- ``config``: The settings, per note type: on or off, what grades the card, the opening.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.elsewhere import (
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.registry import (
    register_sample_feature,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.config import (
    LessonWalkNoteType,
    LessonWalkSettings,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer import (
    LessonReviewer,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.walker import (
    MARKER,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("lesson_walk")
class LessonWalkFeature(SampleFeature):
    """Asks a lesson card idea by idea, and grades it from them."""

    name = "Idea by Idea"
    description = Text(
        "Auto Flip, Voice Answer and Answer Grading work on each idea of a lesson card, as "
        "they do on a whole card; the card's grade comes from its ideas.",
        "Auto Flip, Voice Answer và Answer Grading chạy cho từng ý của thẻ bài học, như với "
        "cả một thẻ; điểm của thẻ lấy từ các ý.",
    )
    usage = Text(
        "Review a lesson card and answer each idea; press Voice or Auto on the card to switch "
        "Voice Answer or Auto Flip on for it.",
        "Ôn một thẻ bài học và trả lời từng ý; nhấn Voice hoặc Auto trên thẻ để bật Voice "
        "Answer hoặc Auto Flip cho thẻ đó.",
    )
    brief = Text(
        "Asks, times and grades the card one idea at a time.",
        "Hỏi, tính giờ và chấm thẻ lần lượt từng ý.",
    )
    elsewhere = (
        SettingElsewhere(
            "auto_flip",
            "delay_question_seconds",
            Text("Then the answer shows by itself.", "Hết giờ, đáp án tự hiện."),
        ),
        SettingElsewhere(
            "auto_flip",
            "delay_answer_seconds",
            Text("Then the next idea is asked.", "Hết giờ, sang ý sau."),
        ),
        SettingElsewhere(
            "voice_answer",
            "mode",
            Text("When an idea has been asked.", "Khi một ý vừa được hỏi."),
        ),
        SettingElsewhere(
            "voice_answer",
            "match_coverage",
            Text(
                "From here a spoken answer is right.",
                "Từ mức này, câu nói được tính là đúng.",
            ),
        ),
        SettingElsewhere(
            "voice_answer",
            "say_again_tries",
            Text(
                "How often a wrong answer is said again.",
                "Câu sai được nói lại mấy lần.",
            ),
        ),
        SettingElsewhere(
            "voice_answer",
            "move_on_when_right",
            Text(
                "A right answer goes on to the next idea.",
                "Trả lời đúng thì tự sang ý sau.",
            ),
        ),
        SettingElsewhere(
            "answer_grading",
            "threshold",
            Text("From here a typed answer is Good.", "Từ mức này, câu gõ được Good."),
        ),
        SettingElsewhere(
            "answer_grading",
            "choice_good_from",
            Text(
                "From this share right or ticked, it is Good.",
                "Từ tỉ lệ đúng hay được đánh dấu này là Good.",
            ),
        ),
        SettingElsewhere(
            "audio_speed",
            "rate",
            Text(
                "How fast the audio of an idea plays.",
                "Audio của một ý phát nhanh hay chậm.",
            ),
        ),
    )
    card_mark = MARKER
    guide = "idea-by-idea"
    config_model = LessonWalkSettings
    note_type_model = LessonWalkNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        LessonReviewer(self.id, scope).attach(ctx)

    def detach(self, ctx: PluginContext) -> None:
        LessonReviewer.detach(ctx, self.id)
