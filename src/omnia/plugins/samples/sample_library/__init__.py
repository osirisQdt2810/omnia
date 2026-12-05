"""Sample Library: ready-made note types, installed in one click, with a study guide each.

A learner who built a rich note type on one machine — fields, card templates, styling, Smart
Notes rules, user tools, card roles — had no way to get it onto another machine or hand it to
someone new except rebuilding it by hand. The library ships such note types as SAMPLES (data
under ``samples/<id>/`` beside the package) and installs one into the open collection, never
deleting a field, a template or a note on the way.

The moving parts, all unit-testable headless (each sample's pane in Omnia's settings window is
``gui/sample_library``):

* :mod:`.domain.catalog` — reading and validating ``samples/<id>/``;
* :mod:`.domain.document` — ``sample.md``, one sample as one readable document;
* :mod:`.domain.note_type` — a note type's shape (fields, templates, CSS, sort field);
* :mod:`.services.installer` — the collection half: plan, then apply as ONE undo step;
* :mod:`.domain.smart_notes_entry` — merging the Smart Notes rules into ``omnia:smart_notes``;
* :mod:`.services.tools` — copying user tools without clobbering an edited one;
* :mod:`.services.ledger` — the install record, and what Word Mastery and Voice Answer get;
* :mod:`.services.library` — the facade the samples' panes drive;
* :mod:`.services.exporter` — the developer aid that refreshes a sample from a real collection;
* :mod:`.services.guide_shelf` — the study guides, offered to the Assistant while the library runs;
* :mod:`.features` — the sample features it hosts (ADR-040), Conversation View the first.

The library is not a feature one switches on: it is the collection of note types Omnia designs,
always there, its samples listed by the Samples item of Omnia's settings, and never listed
among the plugins.
Registered all the same, ``always_on``, because it HOSTS the sample features: they start with it
on the note types they are on for, with no switch above them. A ``[plugins.sample_library]
enabled`` an older Omnia stored is read by nothing and kept (ADR-010). It adds nothing to
Anki's menus.
"""

from __future__ import annotations

from typing import Any

from omnia.core import anki_compat
from omnia.core.i18n import Text
from omnia.core.plugin import FeaturePlugin, FeatureTarget, PluginContext
from omnia.core.registry import register

# Not ``core.services`` as a module: this package's own ``services`` subpackage shadows it.
from omnia.core.services import provide, revoke
from omnia.plugins.samples.sample_library.config import SampleLibrarySettings
from omnia.plugins.samples.sample_library.domain.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.features import (
    FeatureDeclarations,
    SampleFeatureHost,
    registered_sample_features,
)
from omnia.plugins.samples.sample_library.services.guide_shelf import SampleGuideShelf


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
        "- Open Samples in the sidebar of Omnia's settings, under Samples & study: every "
        "sample is listed there.\n"
        "- A sample can bring features for its note type, such as Conversation View: "
        "switch them on per note type in its pane, or add them to an installed sample's "
        "note type with Features, beside Samples & study.",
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
        "- Mở Mẫu ở thanh bên của cài đặt Omnia, trong mục Mẫu & cách học: mọi mẫu đều "
        "được liệt kê ở đó.\n"
        "- Một mẫu có thể kèm tính năng cho note type của nó, như Conversation View: bật "
        "chúng theo từng note type ở trang của mẫu, hoặc thêm chúng vào note type của một "
        "mẫu đã cài bằng nút Tính năng, cạnh Mẫu & cách học.",
    )
    usage = Text(
        "Open Samples in the sidebar, under Samples & study, pick a sample and press "
        "Install; its Guide button opens its study guide.",
        "Mở Mẫu ở thanh bên, trong mục Mẫu & cách học, chọn một mẫu rồi nhấn Cài; nút "
        "Hướng dẫn của mẫu mở hướng dẫn học.",
    )
    guide = "sample-library"
    order = 70
    # The library of note types, not a feature to choose (ADR-040): no card, no switch, and the
    # host of the sample features, which must run without one.
    always_on = True
    config_model = SampleLibrarySettings

    @classmethod
    def config_sections(cls) -> tuple[str, ...]:
        """Its own section, and each sample feature's: they are the library's settings too."""
        return (cls.id, *registered_sample_features())

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: the sample a note type came from, and its sample features."""
        if not target.note_type:
            return ""
        declarations = FeatureDeclarations(_catalog(), repo, (target.note_type,))
        return declarations.describe(target.note_type)

    def on_enable(self, ctx: PluginContext) -> None:
        """Start every sample feature, and offer the study guides to the Assistant."""
        SampleFeatureHost(_catalog, anki_compat.note_type_names).start(ctx)
        provide(SampleGuideShelf.CAPABILITY, SampleGuideShelf(_catalog))

    def on_disable(self, ctx: PluginContext) -> None:
        """Stop every sample feature, and withdraw the study guides."""
        revoke(SampleGuideShelf.CAPABILITY)
        SampleFeatureHost.stop(ctx)


def _catalog() -> SampleCatalog:
    return SampleCatalog(SampleCatalog.default_root())
