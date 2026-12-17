"""Study Path: practice opens once its topics are learned, the mock once they are practiced.

A sample feature (ADR-040) of the Interview Prep bundle (ADR-107): the bundle presets each
member's role (Learning Quiz learns, Interview Speaking practices, its Mock card is the mock
interview), so installing it is all the setup; the learner can turn it on for any other note
type in the Sample Library, with the role its cards play.

What it runs is the engine in ``sample_library/study_path``; this package is the feature:

- ``config``: the settings models, the feature's and each note type's.
- ``service``: :class:`StudyPathService`, its hooks, sweeps and map while it runs.

Switching it off (on every note type) releases every card it held; a profile closing or a
setting saved leaves them held (:meth:`StudyPathFeature.idle`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample_library.features.base import SampleFeature
from omnia.plugins.samples.sample_library.features.registry import (
    register_sample_feature,
)
from omnia.plugins.samples.sample_library.features.study_path.config import (
    StudyPathNoteType,
    StudyPathSettings,
)
from omnia.plugins.samples.sample_library.features.study_path.service import (
    StudyPathService,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample_library.features.scope import FeatureScope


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
        "Install or update Interview Prep, tag your notes topic::…, and open its pane to "
        "see the map.",
        "Cài hoặc cập nhật Interview Prep, gắn tag topic::… cho note, rồi mở khung của nó "
        "để xem bản đồ.",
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
