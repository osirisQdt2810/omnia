"""Scene Quiz: questions on what a scene means.

The card asks what stands in the note's ``Quiz`` field, by itself, on a phone too; this feature
hands it the learner's settings (``window.omniaMovie.quiz``). Answers are judged by the note, never
by a model, and grade nothing.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings, for each note type.
- ``completing``: Questions, and how the words are said, for scenes added before.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, ClassVar, Optional, cast

from omnia.core.components import services
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.elsewhere import (
    DEFAULT_MODELS,
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.movie_listening.quiz.completing import (
    CompletingService,
)
from omnia.plugins.samples.sample.movie_listening.quiz.config import (
    SceneQuizNoteType,
    SceneQuizSettings,
)
from omnia.plugins.samples.sample.movie_listening.scene.writing import QuestionWriter
from omnia.plugins.samples.sample.page_facts import PageFacts
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.movie_listening.quiz.completing.job import Writers
    from omnia.plugins.samples.sample.scope import FeatureScope

#: The name its writer is published under: ``(note type, film, check) -> QuestionWriter``, or None
#: where the feature is off. Add a Film asks it for the questions of new scenes.
WRITER_CAPABILITY = "scene_quiz.writer"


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
    button = Text("Complete older scenes…", "Bổ sung cảnh cũ…")
    card_mark = 'data-omnia-walk="film"'
    config_model = SceneQuizSettings
    note_type_model = SceneQuizNoteType

    _facts: ClassVar[Optional[PageFacts]] = None
    _completing: ClassVar[Optional[CompletingService]] = None

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        def writer(
            note_type: str, film: str, check: Callable[[], None] = lambda: None
        ) -> Optional[QuestionWriter]:
            entry = scope.entries.get(note_type)
            if not isinstance(entry, SceneQuizNoteType):
                return None
            model = ctx.providers.llm(
                provider=entry.provider, model=entry.model, mode=entry.mode
            )
            return QuestionWriter(model, film, count=entry.questions, check=check)

        def told(note_type: str) -> Optional[dict[str, Any]]:
            entry = scope.entries.get(note_type)
            return entry.on_page() if isinstance(entry, SceneQuizNoteType) else None

        self.detach(ctx)
        SceneQuizFeature._facts = PageFacts("omniaMovie", told, "quiz")
        SceneQuizFeature._facts.install()
        SceneQuizFeature._completing = CompletingService(
            tuple(scope.entries), cast("Writers", writer)
        )
        services.provide(WRITER_CAPABILITY, writer)

    def detach(self, ctx: PluginContext) -> None:
        if SceneQuizFeature._facts is not None:
            SceneQuizFeature._facts.uninstall()
        SceneQuizFeature._facts = SceneQuizFeature._completing = None
        services.revoke(WRITER_CAPABILITY)

    @classmethod
    def press(cls, parent: object) -> bool:
        if cls._completing is None:
            return False
        from omnia.gui.samples.sample.movie_listening.quiz import (
            CompletingWindow,
        )

        CompletingWindow(cls._completing, parent).exec()
        return True
