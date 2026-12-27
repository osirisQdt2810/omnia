"""Scene Chat: talking about the scene, with the Assistant as the partner.

The Assistant's panel opens beside the card on a talk (``CardTalk``) this feature builds from the
note: its opening question stands in the field ``Talk``, so a chat opens at once, and a phone has
something to ask. Nothing said is kept, and nothing is
scored: a number would differ between two runs.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings, for each note type.
- ``talk``: What the partner is told, its voice, and the page's ops.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.elsewhere import (
    DEFAULT_MODELS,
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.movie_listening.chat.config import (
    SceneChatNoteType,
    SceneChatSettings,
)
from omnia.plugins.samples.sample.movie_listening.chat.talk import ChatDesk, ReplyVoice
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.page_facts import PageFacts
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("scene_chat")
class SceneChatFeature(SampleFeature):
    """Talks about the scene on screen."""

    name = "Scene Chat"
    brief = Text(
        "The Assistant talks with you about the scene.",
        "Trợ lý trò chuyện với bạn về cảnh phim.",
    )
    description = Text(
        "The Assistant asks about the scene you just saw, and you answer in English, by voice or "
        "by typing. It says your sentence better, then asks on. Hints when you are stuck.",
        "Trợ lý hỏi về cảnh bạn vừa xem, bạn trả lời bằng tiếng Anh, nói hoặc gõ. Nó viết lại câu "
        "của bạn hay hơn, rồi hỏi tiếp. Bí thì có gợi ý.",
    )
    usage = Text(
        "Open a scene and choose Chat. Press the microphone and answer.",
        "Mở một cảnh và chọn Chat. Bấm micro rồi trả lời.",
    )
    elsewhere = (
        SettingElsewhere(
            DEFAULT_MODELS,
            "stt",
            Text(
                "Writes down what you say, unless the Assistant has its own.",
                "Chép lại điều bạn nói, trừ khi Trợ lý có model riêng.",
            ),
            name=Text("Speech model", "Model giọng nói"),
        ),
    )
    guide = "scene-chat"
    card_mark = 'data-omnia-walk="film"'
    config_model = SceneChatSettings
    note_type_model = SceneChatNoteType

    _facts: ClassVar[Optional[PageFacts]] = None
    _desk: ClassVar[Optional[ChatDesk]] = None

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        def told(note_type: str) -> Optional[dict[str, Any]]:
            entry = scope.entries.get(note_type)
            return entry.on_page() if isinstance(entry, SceneChatNoteType) else None

        self.detach(ctx)
        desk = ChatDesk(SceneLink(scope), ReplyVoice(lambda: ctx.providers))
        SceneChatFeature._facts = PageFacts("omniaMovie", told, "chat")
        SceneChatFeature._facts.install()
        SceneChatFeature._desk = desk
        ctx.web.add_handler(self.id, "open", desk.open)
        ctx.web.add_handler(self.id, "close", desk.close)

    def detach(self, ctx: PluginContext) -> None:
        if SceneChatFeature._facts is not None:
            SceneChatFeature._facts.uninstall()
        if SceneChatFeature._desk is not None:
            SceneChatFeature._desk.shut()
        SceneChatFeature._facts = SceneChatFeature._desk = None
        ctx.web.remove(self.id)
