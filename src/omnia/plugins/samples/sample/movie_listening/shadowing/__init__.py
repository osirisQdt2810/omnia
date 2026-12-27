"""Shadowing: a line said after the actor, recorded, played back and measured.

The card asks its lines by itself and on a phone goes on after a pause; with this feature on and
Voice Answer beside it, a line has a Record button and a result: how much of it was heard, how its
sounds and its pace were, and one thing to do better. A line said while Voice Answer listens (the
card's Voice switch) is measured the same way. Nothing here grades a card, and the recording stays
in the temp folder until the next one.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings, for each note type.
- ``measuring``: What a recording says about how a line was said (pure).
- ``reviewer``: The page's messages, the microphone, and the models asked.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.components import services
from omnia.core.intelligence.speech.pronunciation import TakeFile
from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.elsewhere import SettingElsewhere
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.movie_listening.shadowing.config import (
    SceneShadowingNoteType,
    SceneShadowingSettings,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer import (
    LineRecorder,
    TakeMeasurer,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer.measurer import (
    PRACTICE,
)
from omnia.plugins.samples.sample.page_facts import PageFacts
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

#: Hooks after which no line of the card before is on screen.
_LEAVES = (
    "reviewer_did_show_question",
    "reviewer_did_show_answer",
    "reviewer_will_end",
)


@register_sample_feature("scene_shadowing")
class SceneShadowingFeature(SampleFeature):
    """Records the lines said in Shadowing and shows how each one went."""

    name = "Shadowing"
    brief = Text(
        "Records the line you say and shows how close you were.",
        "Thu câu bạn nói và cho thấy bạn nói giống đến đâu.",
    )
    description = Text(
        "In Shadowing, record a line after the actor. The card shows the words it heard, your "
        "pace beside the actor's, the sounds that differ, and one thing to improve first.",
        "Trong Shadowing, thu câu bạn nói theo diễn viên. Thẻ cho thấy các từ nghe được, nhịp của "
        "bạn so với diễn viên, các âm bị khác, và một điều nên sửa trước.",
    )
    usage = Text(
        "Open a scene, choose Shadowing, press Record and say the line.",
        "Mở một cảnh, chọn Shadowing, bấm Record rồi nói câu đó.",
    )
    elsewhere = (
        SettingElsewhere(
            "voice_answer",
            "own_speech_model",
            Text("Writes down what you say.", "Chép lại lời bạn nói."),
        ),
        SettingElsewhere(
            "voice_answer",
            "match_coverage",
            Text(
                "From here a line you said counts as right.",
                "Từ mức này, câu bạn nói được tính là đúng.",
            ),
        ),
    )
    guide = "scene-shadowing"
    card_mark = 'data-omnia-walk="film"'
    config_model = SceneShadowingSettings
    note_type_model = SceneShadowingNoteType

    _facts: ClassVar[Optional[PageFacts]] = None
    _recorder: ClassVar[Optional[LineRecorder]] = None
    _measurer: ClassVar[Optional[TakeMeasurer]] = None

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        def told(note_type: str) -> Optional[dict[str, Any]]:
            entry = scope.entries.get(note_type)
            if not isinstance(entry, SceneShadowingNoteType):
                return None
            return entry.on_page(records=services.lookup(PRACTICE) is not None)

        self.detach(ctx)
        cls = SceneShadowingFeature
        link, take = SceneLink(scope), TakeFile("omnia-take-scene-")
        cls._facts = PageFacts("omniaMovie", told, "shadow")
        cls._facts.install()
        cls._measurer = TakeMeasurer(ctx, link, take)
        cls._measurer.publish()
        cls._recorder = LineRecorder(link, cls._measurer, take)
        for op, handler in cls._recorder.handlers().items():
            ctx.web.add_handler(self.id, op, handler)
        for hook in _LEAVES:
            anki_compat.subscribe_hook(hook, cls._recorder.forget)

    def detach(self, ctx: PluginContext) -> None:
        cls = SceneShadowingFeature
        if cls._facts is not None:
            cls._facts.uninstall()
        if cls._recorder is not None:
            for hook in _LEAVES:
                anki_compat.unsubscribe_hook(hook, cls._recorder.forget)
            cls._recorder.drop()
        if cls._measurer is not None:
            cls._measurer.withdraw()
        cls._facts = cls._recorder = cls._measurer = None
        ctx.web.remove(self.id)
