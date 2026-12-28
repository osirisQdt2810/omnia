"""Add a Film: one video becomes one deck of scenes, with a sound check (ADR-151).

Only the video is needed. Its English lines come from a subtitle beside it or inside it, or from a
speech model that listens; the Vietnamese ones from a subtitle or a text model. The film is cut
where nobody speaks into scenes of 30 to 90 seconds, each clip's own sound is checked against its
lines, and the learner sees every scene with what was found before anything is added.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings: the two models, the picture, one switch per note type.
- ``lines``: The spoken lines: subtitles read, cleaned, paired, written on a note (pure).
- ``hearing``: The sound cut at pauses and heard by a speech model (pure).
- ``scenes``: The lines gathered into scenes (pure).
- ``checking``: The sound check (pure).
- ``translating``: The Vietnamese lines from a text model (pure).
- ``making``: The request, the job, the draft, the notes, and the running service.
- ``shelf``: My films: those in the collection, one picture each, and those not added yet.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Union

from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.elsewhere import (
    DEFAULT_MODELS,
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.movie_listening.add_film.config import (
    AddFilmNoteType,
    AddFilmSettings,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
    AddFilmService,
)
from omnia.plugins.samples.sample.movie_listening.add_film.shelf import ShelfService
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("add_film")
class AddFilmFeature(SampleFeature):
    """Makes a deck of scenes from a video, and checks each clip's sound first."""

    name = "Add a Film"
    brief = Text(
        "Cuts a film or a podcast into cards, with its lines.",
        "Cắt phim hay podcast thành các thẻ, kèm lời thoại.",
    )
    elsewhere = (
        SettingElsewhere(
            DEFAULT_MODELS,
            "stt",
            Text(
                "Hears the film, unless you choose another above.",
                "Nghe phim, trừ khi bạn chọn model khác ở trên.",
            ),
            name=Text("Speech model", "Model giọng nói"),
        ),
        SettingElsewhere(
            DEFAULT_MODELS,
            "text",
            Text(
                "Translates the lines, unless you choose another above.",
                "Dịch lời thoại, trừ khi bạn chọn model khác ở trên.",
            ),
            name=Text("Text model", "Model văn bản"),
        ),
    )
    guide = "add-film"
    description = Text(
        "Make a deck from a video or a podcast you have: it is cut into scenes, or parts, with "
        "their English and Vietnamese lines, and every clip's sound is checked before it is added. A subtitle "
        "is optional: a speech model can write the lines.",
        "Làm một deck từ một video hay podcast bạn có: nó được cắt thành các cảnh, hay các phần, kèm lời thoại tiếng "
        "Anh và tiếng Việt, và âm thanh từng đoạn được kiểm tra trước khi thêm. Phụ đề là tùy "
        "chọn: model giọng nói có thể viết lời thoại.",
    )
    usage = Text(
        "Open Tools → Omnia · Add a film, pick a video or a podcast, and press Make the scenes.",
        "Mở Tools → Omnia · Thêm phim, chọn một video hoặc podcast, rồi bấm Tạo các cảnh.",
    )
    button = Text("Add a film…", "Thêm phim…")
    second_button = Text("My films…", "Phim của tôi…")
    config_model = AddFilmSettings
    note_type_model = AddFilmNoteType

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        maker = AddFilmService(ctx, scope)
        maker.start()
        ShelfService(tuple(scope.entries), maker).start()

    def detach(self, ctx: PluginContext) -> None:
        for service in (ShelfService.running(), AddFilmService.running()):
            if service is not None:
                service.stop()

    @classmethod
    def press(cls, parent: object) -> bool:
        return cls._open(AddFilmService.running(), parent)

    @classmethod
    def press_second(cls, parent: object) -> bool:
        return cls._open(ShelfService.running(), parent)

    @staticmethod
    def _open(
        service: Optional[Union[AddFilmService, ShelfService]], parent: object
    ) -> bool:
        """Open the window of ``service``, in the place of the settings (``parent``)."""
        if service is None:
            return False
        # The settings window holds every other window back while it is open.
        close = getattr(parent, "close", None)
        if callable(close):
            close()
        anki_compat.single_shot(0, service.open)
        return True
