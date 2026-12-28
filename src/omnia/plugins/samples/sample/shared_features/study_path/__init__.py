"""Study Path: practice opens once its topics are learned, the mock once they are practiced.

A sample feature (ADR-040) of the Interview Prep bundle (ADR-107): the bundle presets each
member's role (Learning Quiz learns, Interview Speaking practices, its Mock card is the mock
interview), so installing it is all the setup; the learner can turn it on for any other note
type in the Sample Library, with the role its cards play.

A bundle gives each member note type, and each card template of it, a ROLE: Learning Quiz
cards **learn** a topic, Interview Speaking's cards **practice** it, its Mock card is the
**mock** interview. Topics are tag paths (``topic::llm-serving::rag-basics``). A practice note
opens once every topic it is tagged with is learned (enough of that topic's learn cards secure);
a mock card once its topics are practiced. Waiting cards are suspended and marked (custom data
``omsp``), released in teaching order under a daily cap per role.

This ``__init__`` is the feature; beside it the modules it alone uses, and the engine it runs in
subpackages, by what the code does:

- ``config``: the settings models, the feature's and each note type's.
- ``bundles``: :class:`~.bundles.StudyPaths`, one path per group of note types sharing settings: a
  bundle with Study Path settings of its own runs its own (ADR-128), two-stage (learn → mock)
  when none of its cards practices (pure);
- ``service``: :class:`StudyPathService`, its hooks, sweeps and maps while it runs.
- ``topics``: tag paths and the per-topic tallies (pure);
- ``rules``: secure bars, roles, the gate and the release plan (pure);
- ``sweep``: reading the collection, writing a plan as one undo step, and when sweeps run;
- ``report``: what the Study path map, its drawer and the unlock toast show (pure);
- ``decks``: Organise decks: where each card belongs, and the move.

Switching it off (on every note type) releases every card it held; a profile closing or a
setting saved leaves them held (:meth:`StudyPathFeature.idle`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.registry import (
    register_sample_feature,
)
from omnia.plugins.samples.sample.shared_features.study_path.config import (
    StudyPathNoteType,
    StudyPathSettings,
)
from omnia.plugins.samples.sample.shared_features.study_path.service import (
    StudyPathService,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("study_path")
class StudyPathFeature(SampleFeature):
    """Holds practice notes and Mock cards back until their topics are ready."""

    name = "Study Path"
    description = Text(
        "Open practice once its topics are learned and the Mock card once they are "
        "practiced, a few a day, with a map of where you are.",
        "Mở phần luyện tập khi các chủ đề của nó đã học xong và thẻ Mock khi đã luyện xong, "
        "vài note mỗi ngày, kèm bản đồ cho biết bạn đang ở đâu.",
    )
    usage = Text(
        "Install your course (IELTS or Interview Prep), tag its notes topic::…, and open its "
        "pane to see the map.",
        "Cài khóa học của bạn (IELTS hoặc Interview Prep), gắn tag topic::… cho note, rồi mở "
        "khung của khóa để xem bản đồ.",
    )
    brief = Text(
        "Opens practice once its lessons are secure, a few a day.",
        "Mở phần luyện tập khi bài học đã vững, mỗi ngày vài thẻ.",
    )
    guide = "study-path"
    config_model = StudyPathSettings
    note_type_model = StudyPathNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        StudyPathService(ctx, scope).start()

    def detach(self, ctx: PluginContext) -> None:
        service = StudyPathService.running()
        if service is not None:
            service.stop()

    def idle(self, ctx: PluginContext) -> None:
        StudyPathService.release_all()


__all__ = ["StudyPathFeature", "StudyPathService"]
