"""Step-through: a long answer asked one part at a time, on the front of its card.

An Interview Speaking answer of four ~40-word points is too much to ask in one go: a choice
of four whole answers cannot be read, a cue of the whole answer gives nothing away usefully.
So a card whose answer has Parts (split by ``||``), or runs past 40 words, is walked part by
part on the FRONT: the learner answers part 1 (picked, cued, typed or said, as Memory Stages
asks the card), Enter or the trigger word ("next"; "done" too) reveals part 1's model answer
with its score, and part 2 is asked under it; after the last part the card's score is staged,
and only then does Enter turn the card over. Its grade is the parts' scores weighted by their
words (``① 100% · ② 80% · ③ 0% · ④ 90% → 64% · Hard``).

The card template does the walking, with or without Omnia (→, N or Next part ›); this feature
adds the asking per part and the scores. A sample feature (ADR-040), using only public seams:
its own grader on the ease pipeline, the pipeline's adjust for the showing's penalties and rewards,
the card claim (``ctx.answers.askers``), Memory Stages' form decision and Voice Answer's spoken
score, both found by name.

This module is the feature and nothing else.

Modules and packages:

- ``answer``: The parts of a long answer (pure).
- ``asking``: How each part is asked: its form, a choice, a cue, the weakest part (pure).
- ``scoring``: Each part's score and the card's (pure).
- ``flow``: One showing's walk, the page's reports, a part's score (pure).
- ``reviewer``: The reviewer glue: claim, payloads, Enter, the grade.
- ``config``: The settings models, the feature's and each note type's.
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
from omnia.plugins.samples.sample.shared_features.step_through.config import (
    StepThroughNoteType,
    StepThroughSettings,
)
from omnia.plugins.samples.sample.shared_features.step_through.reviewer import (
    StepReviewer,
)
from omnia.plugins.samples.sample.shared_features.step_through.reviewer.walk import (
    MARKER,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("step_through")
class StepThroughFeature(SampleFeature):
    """Asks a long answer one part at a time, and grades it from its parts."""

    name = "Step-through"
    description = Text(
        "Ask a long answer one part at a time on the front, each part revealed with its "
        "score, and grade the card from its parts.",
        "Hỏi một câu trả lời dài từng phần một ở mặt trước, mỗi phần hiện ra kèm điểm, và "
        "chấm thẻ theo các phần.",
    )
    usage = Text(
        "Review an Interview Speaking card whose answer has Parts: answer part 1, press → "
        "(or say “next”), then the next part.",
        "Ôn một thẻ Interview Speaking có câu trả lời chia Parts: trả lời phần 1, nhấn → "
        "(hoặc nói “next”), rồi tới phần sau.",
    )
    brief = Text(
        "Asks a long answer part by part, on cards made before 2.0.",
        "Hỏi câu trả lời dài theo từng phần, trên thẻ làm trước bản 2.0.",
    )
    elsewhere = (
        SettingElsewhere(
            "voice_answer",
            "mode",
            Text(
                "So you can say a part, and the word that moves on.",
                "Để bạn nói một phần, và từ để sang phần sau.",
            ),
        ),
    )
    card_mark = MARKER
    guide = "step-through"
    config_model = StepThroughSettings
    note_type_model = StepThroughNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        StepReviewer(self.id, scope).attach(ctx)

    def detach(self, ctx: PluginContext) -> None:
        StepReviewer.detach(ctx, self.id)
