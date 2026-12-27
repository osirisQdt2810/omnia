"""Add Tapes: listening questions the learner has become tapes to write down.

The lines are found in each sound by its pauses, a speech model says where the old script is wrong,
a text model chooses the key phrases and a title, and the learner sees the doubts before anything is
added. The notes they come from are only read.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings: the two models, the deck, one switch per note type.
- ``reading``: What an old note holds (pure).
- ``cutting``: Where each line stands in its sound, and whether it says what is written (pure).
- ``phrasing``: The key phrases and the titles (pure).
- ``making``: The job, the draft, the notes, and the running service.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.config import (
    AddTapesNoteType,
    AddTapesSettings,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.service import (
    AddTapesService,
)
from omnia.plugins.samples.sample.elsewhere import (
    DEFAULT_MODELS,
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("add_tapes")
class AddTapesFeature(SampleFeature):
    """Makes tapes from listening notes, and checks their text against the sound first."""

    name = "Add Tapes"
    brief = Text(
        "Makes tapes from listening notes you have.",
        "Tạo băng từ các note nghe bạn đã có.",
    )
    elsewhere = (
        SettingElsewhere(
            DEFAULT_MODELS,
            "stt",
            Text(
                "Hears the sounds, unless you choose another above.",
                "Nghe các âm thanh, trừ khi bạn chọn model khác ở trên.",
            ),
            name=Text("Speech model", "Model giọng nói"),
        ),
        SettingElsewhere(
            DEFAULT_MODELS,
            "text",
            Text(
                "Chooses the key phrases, unless you choose another above.",
                "Chọn các cụm từ chính, trừ khi bạn chọn model khác ở trên.",
            ),
            name=Text("Text model", "Model văn bản"),
        ),
    )
    guide = "add-tapes"
    description = Text(
        "Make tapes from notes you have with a sound and its lines (A, B, C…): each line is found "
        "in the sound, its text is compared with what is said, and its key phrase is chosen. The "
        "notes you have stay as they are.",
        "Tạo băng từ các note bạn có, gồm một âm thanh và các câu (A, B, C…): từng câu được tìm "
        "trong âm thanh, lời được so với những gì nghe được, và cụm từ chính được chọn. Các note "
        "bạn có vẫn giữ nguyên.",
    )
    usage = Text(
        "Press Add tapes…, choose a deck, and press Make the tapes.",
        "Bấm Thêm băng…, chọn một deck, rồi bấm Tạo băng.",
    )
    button = Text("Add tapes…", "Thêm băng…")
    config_model = AddTapesSettings
    note_type_model = AddTapesNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        AddTapesService(ctx, scope).start()

    def detach(self, ctx: PluginContext) -> None:
        service = AddTapesService.running()
        if service is not None:
            service.stop()

    @classmethod
    def press(cls, parent: object) -> bool:
        service = AddTapesService.running()
        if service is None:
            return False
        # The settings window holds every other window back while it is open.
        close = getattr(parent, "close", None)
        if callable(close):
            close()
        anki_compat.single_shot(0, service.open)
        return True
