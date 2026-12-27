"""Scene Player: how a scene opens and plays, and what a word in it means.

The card does all of it by itself with its own defaults; this feature hands it the learner's
(``window.omniaMovie.player``) and answers a click on a word: the learner's own card for it, found
through Word Lookup by name, else a text model that is given the line.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings, for each note type.
- ``looking``: What a word means: the learner's card, or what a model is asked (pure).
- ``reviewer``: The page's ``look`` op.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.elsewhere import (
    DEFAULT_MODELS,
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.movie_listening.player.config import (
    ScenePlayerNoteType,
    ScenePlayerSettings,
)
from omnia.plugins.samples.sample.movie_listening.player.reviewer import WordAnswers
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.page_facts import PageFacts
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("scene_player")
class ScenePlayerFeature(SampleFeature):
    """Opens and plays a scene the learner's way, and says what its words mean."""

    name = "Scene Player"
    brief = Text(
        "How a scene opens and plays, and what a click on a word does.",
        "Cảnh mở ra và phát thế nào, và bấm vào một từ thì có gì.",
    )
    description = Text(
        "Choose the mode and the speed a scene opens with, how often Repeat plays a line, and how "
        "many words Fill in leaves out. In Subtitles a click on a word shows its meaning.",
        "Chọn chế độ và tốc độ khi mở cảnh, nút lặp phát một câu mấy lần, và Fill in bỏ trống "
        "mấy từ. Trong Subtitles, bấm vào một từ để xem nghĩa.",
    )
    usage = Text(
        "Set it here; the next scene you review opens that way.",
        "Đặt ở đây; cảnh kế tiếp bạn ôn sẽ mở ra như vậy.",
    )
    elsewhere = (
        SettingElsewhere(
            DEFAULT_MODELS,
            "text",
            Text(
                "Says what a word means, unless you choose another above.",
                "Giải nghĩa từ, trừ khi bạn chọn model khác ở trên.",
            ),
            name=Text("Text model", "Model văn bản"),
        ),
    )
    guide = "scene-player"
    card_mark = 'data-omnia-walk="film"'
    config_model = ScenePlayerSettings
    note_type_model = ScenePlayerNoteType

    #: What tells the pages, while the feature runs.
    _facts: ClassVar[Optional[PageFacts]] = None

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        def told(note_type: str) -> Optional[dict[str, Any]]:
            entry = scope.entries.get(note_type)
            return entry.on_page() if isinstance(entry, ScenePlayerNoteType) else None

        self.detach(ctx)
        ScenePlayerFeature._facts = PageFacts("omniaMovie", told, "player")
        ScenePlayerFeature._facts.install()
        ctx.web.add_handler(self.id, "look", WordAnswers(ctx, SceneLink(scope)).look)

    def detach(self, ctx: PluginContext) -> None:
        if ScenePlayerFeature._facts is not None:
            ScenePlayerFeature._facts.uninstall()
        ScenePlayerFeature._facts = None
        ctx.web.remove(self.id)
