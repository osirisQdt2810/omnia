"""Idea by Idea: a card that asks a whole lesson, one idea after another.

A lesson card's front and back are a run of ideas: each is asked, answered and shown before the
next. The card's template draws all of it and works by itself. With this feature on for the note
type, Omnia's reviewing plugins do for each idea what they do for a card: Auto Flip times it, Voice
Answer hears it, says its verdict and moves on, Answer Grading grades it, all by their own
settings, and going on means the next idea. After the last one the card turns over, and it is
graded at its lowest idea, unless its page leaves the grade to the learner: a film scene, whose
dozens of lines are steps too, would nearly always be Again.

A sample feature (ADR-040) that imports no other feature (ADR-019): it asks its card in steps
through the core seam (:class:`~omnia.core.reviewer.side.CardSteps`), which the reviewing plugins
follow, and has typed and picked answers graded through
:class:`~omnia.core.reviewer.ease_pipeline.AnswerMarks`.

This module is the feature and nothing else.

Modules and packages:

- ``marking``: The ideas, what each came to, one showing's walk and the lowest grade (pure).
- ``reviewer``: The reviewer glue: the steps, the page's messages, the grade.
- ``config``: The settings: on or off per note type.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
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

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("lesson_walk")
class LessonWalkFeature(SampleFeature):
    """Asks a lesson card idea by idea, and grades it at its lowest idea."""

    name = "Idea by Idea"
    description = Text(
        "Auto Flip, Voice Answer and Answer Grading work on each idea of a lesson card, as "
        "they do on a whole card; the card gets its lowest idea's grade.",
        "Auto Flip, Voice Answer và Answer Grading chạy cho từng ý của thẻ bài học, như với "
        "cả một thẻ; thẻ nhận điểm của ý thấp nhất.",
    )
    usage = Text(
        "Review a lesson card and answer each idea; press Voice or Auto on the card to switch "
        "Voice Answer or Auto Flip on for it.",
        "Ôn một thẻ bài học và trả lời từng ý; nhấn Voice hoặc Auto trên thẻ để bật Voice "
        "Answer hoặc Auto Flip cho thẻ đó.",
    )
    guide = "idea-by-idea"
    config_model = LessonWalkSettings
    note_type_model = LessonWalkNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        LessonReviewer(self.id, scope).attach(ctx)

    def detach(self, ctx: PluginContext) -> None:
        LessonReviewer.detach(ctx, self.id)
