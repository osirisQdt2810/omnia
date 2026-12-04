"""Sample Library: ready-made note types, installed in one click, with a study guide each.

A learner who built a rich note type on one machine — fields, card templates, styling, Smart
Notes rules, user tools, card roles — had no way to get it onto another machine or hand it to
someone new except rebuilding it by hand. The library ships such note types as SAMPLES (data
under ``samples/<id>/`` beside the package) and installs one into the open collection, never
deleting a field, a template or a note on the way.

The moving parts, everything but the dialog unit-testable headless:

* :mod:`.domain.catalog` — reading and validating ``samples/<id>/``;
* :mod:`.domain.document` — ``sample.md``, one sample as one readable document;
* :mod:`.domain.note_type` — a note type's shape (fields, templates, CSS, sort field);
* :mod:`.services.installer` — the collection half: plan, then apply as ONE undo step;
* :mod:`.domain.smart_notes_entry` — merging the Smart Notes rules into ``omnia:smart_notes``;
* :mod:`.services.tools` — copying user tools without clobbering an edited one;
* :mod:`.services.ledger` — the install record, and the roles handed to Word Mastery, via config;
* :mod:`.services.library` — the facade the dialog drives;
* :mod:`.services.exporter` — the developer aid that refreshes a sample from a real collection;
* :mod:`.features` — the sample features it hosts (ADR-040), Conversation View the first.

The library is not a feature one switches on: it is the collection of note types Omnia designs,
always there, opened from its own button in Omnia's settings and never listed among the plugins.
Registered all the same, ``always_on``, because it HOSTS the sample features: they start with it
on the note types they are on for, with no switch above them. A ``[plugins.sample_library]
enabled`` an older Omnia stored is read by nothing and kept (ADR-010). It adds nothing to
Anki's menus.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core import anki_compat
from omnia.core.i18n import Text
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.plugins.sample_library.config import SampleLibrarySettings
from omnia.plugins.sample_library.domain.catalog import SampleCatalog
from omnia.plugins.sample_library.features import (
    SampleFeatureHost,
    registered_sample_features,
)


@register("sample_library")
class SampleLibraryPlugin(FeaturePlugin):
    """Lists the built-in samples, installs them, and shows their study guides."""

    name = "Sample Library"
    description = Text(
        "Install ready-made note types and read how to study with them.",
        "Cài các note type làm sẵn và đọc cách học với chúng.",
    )
    group = "Samples & study"
    tooltip = Text(
        "**What it is**\n"
        "- Ready-made note types: fields, card templates, styling and the Smart "
        "Notes setup that fills them.\n"
        "\n"
        "**What it does**\n"
        "- Installs a sample into your collection in one click, with a study guide: "
        "what each card is for and the order to review them in.\n"
        "- Never deletes a field, a card type or a note. If the note type already "
        "exists, you choose: update it in place or install a copy.\n"
        "\n"
        "**Example**\n"
        "- AnkiVocabulary: three cards per word, and Smart Notes rules that fill "
        "the other fields from the word alone.\n"
        "\n"
        "**Tips**\n"
        "- Open it with the Samples button at the top of Omnia's settings.\n"
        "- A sample can bring features for its note type, such as Conversation View: "
        "switch them on per note type under Note type features.",
        "**Đây là gì**\n"
        "- Các note type làm sẵn: field, card template, giao diện và thiết lập Smart Notes "
        "để điền chúng.\n"
        "\n"
        "**Tác dụng**\n"
        "- Cài một mẫu vào bộ sưu tập của bạn chỉ với một cú bấm, kèm hướng dẫn học: mỗi "
        "thẻ để làm gì và nên ôn theo thứ tự nào.\n"
        "- Không bao giờ xóa field, loại thẻ hay note nào. Nếu note type đã có, bạn chọn: "
        "cập nhật tại chỗ hoặc cài một bản sao.\n"
        "\n"
        "**Ví dụ**\n"
        "- AnkiVocabulary: ba thẻ cho mỗi từ, và các quy tắc Smart Notes tự điền các field "
        "còn lại chỉ từ chính từ đó.\n"
        "\n"
        "**Mẹo**\n"
        "- Mở thư viện bằng nút Mẫu ở đầu cửa sổ cài đặt của Omnia.\n"
        "- Một mẫu có thể kèm tính năng cho note type của nó, như Conversation View: bật "
        "chúng theo từng note type trong mục Tính năng của note type.",
    )
    usage = Text(
        "Press Samples at the top of Omnia's settings, pick a sample on the left and "
        "press Install; its study guide is on the right.",
        "Nhấn Mẫu ở đầu cửa sổ cài đặt của Omnia, chọn một mẫu bên trái rồi nhấn Cài; "
        "hướng dẫn học của mẫu nằm bên phải.",
    )
    guide = "sample-library"
    order = 70
    # The library of note types, not a feature to choose (ADR-040): no card, no switch, and the
    # host of the sample features, which must run without one.
    always_on = True
    config_model = SampleLibrarySettings

    def __init__(self) -> None:
        self._reload: Optional[Callable[[], None]] = None

    @classmethod
    def config_sections(cls) -> tuple[str, ...]:
        """Its own section, and each sample feature's: they are the library's settings too."""
        return (cls.id, *registered_sample_features())

    def on_enable(self, ctx: PluginContext) -> None:
        """Start every sample feature on the note types it is on for."""
        self._reload = ctx.reload_self
        SampleFeatureHost(_catalog, anki_compat.note_type_names).start(ctx)

    def on_disable(self, ctx: PluginContext) -> None:
        """Stop every sample feature."""
        SampleFeatureHost.stop(ctx)

    def custom_config_dialog(self, repo: Any, parent: Any) -> Optional[Any]:
        """The library itself, opened from its button on Omnia's settings.

        Saving a sample feature's settings, or installing a sample (a feature may now be on for
        the note type it brought), restarts the features at once.
        """
        from omnia.gui.sample_library.dialog import SampleLibraryDialog

        return SampleLibraryDialog(repo, parent, on_features_changed=self._restart)

    def _restart(self) -> None:
        if self._reload is not None:
            self._reload()


def _catalog() -> SampleCatalog:
    return SampleCatalog(SampleCatalog.default_root())
