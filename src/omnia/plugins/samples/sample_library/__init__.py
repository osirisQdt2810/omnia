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
Registered all the same, as its section's facility (ADR-063), because it HOSTS the sample
features: they start with it on the note types they are on for, with no switch above them. A ``[plugins.sample_library]
enabled`` an older Omnia stored is read by nothing and kept (ADR-010). It adds nothing to
Anki's menus.
"""

from __future__ import annotations

from typing import Any

from omnia.core.components.sections import SectionFacility

# Not ``core.services`` as a module: this package's own ``services`` subpackage shadows it.
from omnia.core.components.services import provide, revoke
from omnia.core.language.i18n import Text
from omnia.core.plugin import FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample_library.config import SampleLibrarySettings
from omnia.plugins.samples.sample_library.domain.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.features import (
    FeatureDeclarations,
    SampleFeatureHost,
    registered_sample_features,
)
from omnia.plugins.samples.sample_library.services.guide_shelf import SampleGuideShelf
from omnia.plugins.samples.sample_library.services.library import SampleLibrary
from omnia.plugins.samples.sample_library.services.tools import UserToolFolder


@register("sample_library")
class SampleLibraryFacility(SectionFacility):
    """Lists the built-in samples, installs them, and shows their study guides."""

    name = "Sample Library"
    description = Text(
        "Install ready-made note types and read how to study with them.",
        "Cài các note type làm sẵn và đọc cách học với chúng.",
    )
    group = "Samples & study"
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
    config_model = SampleLibrarySettings

    @classmethod
    def config_sections(cls) -> tuple[str, ...]:
        """Its own section, and each sample feature's: they are the library's settings too."""
        return (cls.id, *registered_sample_features())

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: the sample a note type came from, and its sample features."""
        if not target.note_type:
            return ""
        declarations = FeatureDeclarations(self._catalog(), repo, (target.note_type,))
        return declarations.describe(target.note_type)

    def on_enable(self, ctx: PluginContext) -> None:
        """Start every sample feature, offer the study guides to the Assistant, and bring the
        install records in step with the tools on this computer."""
        SampleFeatureHost(self._catalog, anki_compat.note_type_names).start(ctx)
        provide(SampleGuideShelf.CAPABILITY, SampleGuideShelf(self._catalog))
        self._reconcile_tool_records(ctx)

    def on_disable(self, ctx: PluginContext) -> None:
        """Stop every sample feature, and withdraw the study guides."""
        revoke(SampleGuideShelf.CAPABILITY)
        SampleFeatureHost.stop(ctx)

    def _reconcile_tool_records(self, ctx: PluginContext) -> None:
        """Re-record the sample tools a startup rewrite left equal to the shipped text."""
        try:
            tools = UserToolFolder(ctx.paths.user_files_dir / "tools")
            SampleLibrary.build(
                ctx.config, self._catalog(), tools
            ).reconcile_tool_records()
        except (
            Exception
        ):  # boundary: a record left as it was costs one conflict question
            ctx.log.exception("sample_library: could not reconcile the tool records")

    @staticmethod
    def _catalog() -> SampleCatalog:
        return SampleCatalog(SampleCatalog.default_root())
