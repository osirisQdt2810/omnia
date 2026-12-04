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
* :mod:`.services.exporter` — the developer aid that refreshes a sample from a real collection.

It reads nothing and writes nothing on its own, and adds nothing to Anki's menus: the library
opens from its card in Omnia's settings (Configure). That is why it is on by default.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.i18n import Text
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.plugins.sample_library.config import SampleLibrarySettings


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
        "- Press Configure on this card to open the library.",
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
        "- Bấm Thiết lập… trên thẻ này để mở thư viện.",
    )
    usage = Text(
        "Press Configure…, pick a sample on the left and press Install; its study "
        "guide is on the right.",
        "Nhấn Thiết lập…, chọn một mẫu bên trái rồi nhấn Cài; hướng dẫn học của mẫu "
        "nằm bên phải.",
    )
    guide = "sample-library"
    order = 70
    enabled_by_default = True
    config_model = SampleLibrarySettings

    def on_enable(self, ctx: PluginContext) -> None:
        """Nothing to start: the library is opened from its card in Omnia's settings."""

    def on_disable(self, ctx: PluginContext) -> None:
        """Nothing to stop (see :meth:`on_enable`)."""

    def custom_config_dialog(self, repo: Any, parent: Any) -> Optional[Any]:
        """The library itself: Configure on the plugin's card opens it."""
        from omnia.gui.sample_library.dialog import SampleLibraryDialog

        return SampleLibraryDialog(repo, parent)
