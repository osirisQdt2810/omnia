"""Shadowing: the Shadowing tab of a Movie Listening card hears the learner (ADR-151).

The tab works without it: the line plays, a pause leaves time to repeat it. With it on, a
microphone in the tab says which words of the line were heard, through Voice Answer's spoken
practice, found by name while Voice Answer is on (ADR-019). It never grades.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings: when the microphone opens, one switch per note type.
- ``judging``: What was said against the line (pure).
- ``reviewer``: The reviewer glue.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.movie_listening.shadowing.config import (
    ShadowingNoteType,
    ShadowingSettings,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer import (
    LineMicrophone,
)
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("shadowing")
class ShadowingFeature(SampleFeature):
    """Hears the line the learner repeats and shows which words came through."""

    name = "Shadowing"
    guide = "shadowing"
    description = Text(
        "In the Shadowing tab of a film scene, say the line after the actor and see which of "
        "its words were heard.",
        "Ở tab Shadowing của một cảnh phim, nói lại câu thoại sau diễn viên và xem từ nào nghe "
        "được.",
    )
    usage = Text(
        "Turn on Voice Answer, open a Movie Listening card, go to Shadowing and press Say it.",
        "Bật Voice Answer, mở một thẻ Movie Listening, vào Shadowing rồi bấm Nói câu này.",
    )
    config_model = ShadowingSettings
    note_type_model = ShadowingNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        LineMicrophone(self.id, scope).attach(ctx)

    def detach(self, ctx: PluginContext) -> None:
        LineMicrophone.detach()
        ctx.web.remove(self.id)
