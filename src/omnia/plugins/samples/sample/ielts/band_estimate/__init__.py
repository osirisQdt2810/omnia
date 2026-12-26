"""Band Estimate: an AI band for each criterion on the back of the IELTS Exam cards (ADR-145).

The back of a Writing or Speaking Exam asks the learner to rate themselves. With this feature
on for the note type, a block under their own bands offers a second opinion: a band for each
criterion with its reason, an overall, and up to three faults quoted from their own words.
Writing is read from the answer on the back; Speaking is heard during the test through Voice
Answer's spoken practice, found by name while it is on (ADR-019).

A model's opinion is shown and never graded on (ADR-023): nothing here reports a score, taps
the rubric or touches the ease. A sample feature (ADR-040); without Omnia the card has an empty
slot and works as before.

This module is the feature and nothing else.

Modules and packages:

- ``estimating``: The criteria, the answer, the request and the reply read (pure).
- ``reviewer``: The reviewer glue: the test heard, the requests, the block's words.
- ``config``: The settings: the model, when it is asked, one switch per note type.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.elsewhere import (
    DEFAULT_MODELS,
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.ielts.band_estimate.config import (
    BandEstimateNoteType,
    BandEstimateSettings,
)
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer import ExamReviewer
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("band_estimate")
class BandEstimateFeature(SampleFeature):
    """Shows an AI band estimate beside the learner's own bands; never grades."""

    name = "Band Estimate"
    brief = Text(
        "Estimates your band on the Exam card.",
        "Ước lượng band của bạn ở thẻ Exam.",
    )
    elsewhere = (
        SettingElsewhere(
            DEFAULT_MODELS,
            "stt",
            Text(
                "Writes down what you say in a Speaking test.",
                "Chép lại lời bạn nói trong bài Speaking.",
            ),
            name=Text("Speech model", "Model giọng nói"),
        ),
        SettingElsewhere(
            DEFAULT_MODELS,
            "text",
            Text(
                "Estimates the band, unless you choose another above.",
                "Ước lượng band, trừ khi bạn chọn model khác ở trên.",
            ),
            name=Text("Text model", "Model văn bản"),
        ),
    )
    guide = "band-estimate"
    description = Text(
        "The back of a Writing or Speaking Exam card can show an AI estimate of your band, "
        "criterion by criterion. Speaking answers are transcribed by Voice Answer's speech "
        "model during the test, even if you never ask for the estimate.",
        "Mặt sau thẻ Exam của Writing hoặc Speaking có thể hiện band do AI ước lượng, từng "
        "tiêu chí một. Câu trả lời Speaking được model giọng nói của Voice Answer chép lại "
        "trong lúc thi, kể cả khi bạn không yêu cầu ước lượng.",
    )
    usage = Text(
        "Take an Exam card, turn it over, rate yourself, then press Estimate my band. For "
        "Speaking, turn on Voice Answer first.",
        "Làm một thẻ Exam, lật thẻ, tự chấm, rồi bấm Ước lượng band. Với Speaking, hãy bật "
        "Voice Answer trước.",
    )
    config_model = BandEstimateSettings
    note_type_model = BandEstimateNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        ExamReviewer(self.id, scope).attach(ctx)

    def detach(self, ctx: PluginContext) -> None:
        ExamReviewer.detach(ctx, self.id)
