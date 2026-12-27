"""Scene Quiz: questions on what a scene means.

The card asks what stands in the note's ``Quiz`` field, by itself, on a phone too; this feature
hands it the learner's settings (``window.omniaMovie.quiz``). Answers are judged by the note, never
by a model, and grade nothing.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings, for each note type.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.elsewhere import (
    DEFAULT_MODELS,
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.movie_listening.quiz.config import (
    SceneQuizNoteType,
    SceneQuizSettings,
)
from omnia.plugins.samples.sample.page_facts import PageFacts
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("scene_quiz")
class SceneQuizFeature(SampleFeature):
    """Asks what a scene means."""

    name = "Scene Quiz"
    brief = Text(
        "Asks two or three questions on what a scene means.",
        "Hỏi vài câu về ý nghĩa của một cảnh.",
    )
    description = Text(
        "After a scene, choose the right answer to a few questions about what people mean. A "
        "hint plays the line that holds the answer, and each answer says why.",
        "Sau một cảnh, chọn câu trả lời đúng cho vài câu hỏi về ý người nói. Gợi ý phát câu "
        "có câu trả lời, và mỗi câu đều giải thích vì sao.",
    )
    usage = Text(
        "Open a scene and choose Quiz. Answer with a click, or press A to D.",
        "Mở một cảnh và chọn Quiz. Trả lời bằng cách bấm, hoặc nhấn phím A đến D.",
    )
    elsewhere = (
        SettingElsewhere(
            DEFAULT_MODELS,
            "text",
            Text(
                "Writes the questions, unless you choose another above.",
                "Viết câu hỏi, trừ khi bạn chọn model khác ở trên.",
            ),
            name=Text("Text model", "Model văn bản"),
        ),
    )
    guide = "scene-quiz"
    card_mark = 'data-omnia-walk="film"'
    config_model = SceneQuizSettings
    note_type_model = SceneQuizNoteType

    _facts: ClassVar[Optional[PageFacts]] = None

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        def told(note_type: str) -> Optional[dict[str, Any]]:
            entry = scope.entries.get(note_type)
            return entry.on_page() if isinstance(entry, SceneQuizNoteType) else None

        self.detach(ctx)
        SceneQuizFeature._facts = PageFacts("omniaMovie", told, "quiz")
        SceneQuizFeature._facts.install()

    def detach(self, ctx: PluginContext) -> None:
        if SceneQuizFeature._facts is not None:
            SceneQuizFeature._facts.uninstall()
        SceneQuizFeature._facts = None
