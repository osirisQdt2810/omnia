"""Target Band: the band the learner aims for, on the four IELTS Exam cards.

The back of a Listening or Reading Exam says what that band needs; a Writing or Speaking Exam is
graded by the learner's own bands against it. The cards aim for 7.5 by themselves
(``TARGET_BAND`` in their templates); with this feature they aim for the band set once for the
IELTS sample, or for a skill's own.

This module is the feature and nothing else.

Modules and packages:

- ``reviewer``: :class:`TargetOnCard`, which hands the band to the card on screen.
- ``config``: The settings: the band, and one entry per skill.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.elsewhere import SettingElsewhere
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.ielts.target_band.config import (
    TargetBandNoteType,
    TargetBandSettings,
)
from omnia.plugins.samples.sample.ielts.target_band.reviewer import TargetOnCard
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("target_band")
class TargetBandFeature(SampleFeature):
    """Tells the IELTS Exam cards the band the learner aims for."""

    name = "Target Band"
    brief = Text(
        "The band your Exam cards measure you against.",
        "Band mà các thẻ Exam so bạn với nó.",
    )
    guide = "target-band"
    description = Text(
        "Set the IELTS band you aim for once, or one for each skill. The Exam cards say what it "
        "needs, and grade Writing and Speaking against it.",
        "Đặt một lần band IELTS bạn nhắm tới, hoặc mỗi kỹ năng một band. Các thẻ Exam cho biết "
        "band đó cần gì, và chấm Writing với Speaking theo nó.",
    )
    usage = Text(
        "Pick your band, then take an Exam card and turn it over.",
        "Chọn band của bạn, rồi làm một thẻ Exam và lật thẻ.",
    )
    elsewhere = (
        SettingElsewhere(
            "answer_grading",
            "choice_good_from",
            Text(
                "From this share right, an Exam is Good.",
                "Từ tỉ lệ đúng này, bài Exam được Good.",
            ),
        ),
        SettingElsewhere(
            "answer_grading",
            "choice_hard_from",
            Text(
                "From here it is Hard; below, Again.",
                "Từ đây là Hard; dưới đó là Again.",
            ),
        ),
    )
    #: The Exam cards' shared shell, on their front.
    card_mark = "ielts-shell:begin"
    config_model = TargetBandSettings
    note_type_model = TargetBandNoteType

    def __init__(self) -> None:
        self._on_card: Optional[TargetOnCard] = None

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        self._on_card = TargetOnCard(scope)
        self._on_card.install()

    def detach(self, ctx: PluginContext) -> None:
        if self._on_card is not None:
            self._on_card.uninstall()
            self._on_card = None
