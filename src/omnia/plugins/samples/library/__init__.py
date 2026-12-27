"""Sample Library: ready-made note types, installed in one click, with a study guide each.

A learner who built a rich note type on one machine — fields, card templates, styling, Smart
Notes rules, user tools, card roles — had no way to get it onto another machine or hand it to
someone new except rebuilding it by hand. The library ships such note types as SAMPLES (data
under ``samples/<id>/`` beside the package) and installs one into the open collection, never
deleting a field, a template or a note on the way.

The moving parts, all unit-testable headless (each sample's pane in Omnia's settings window is
``gui/samples/library``):

* :mod:`.catalog` — reading and validating ``samples/<id>/``, and ``sample.md``, one sample as
  one readable document (pure);
* :mod:`.install` — the facade the samples' panes drive (:class:`SampleLibrary`), the collection
  half (plan, then apply as ONE undo step), a note type's shape, the Smart Notes merge, the tool
  copy and the install record;
* :mod:`.publishing` — the developer aid that refreshes a sample from a real collection, and the
  study guides, offered to the Assistant while the library runs;
* :mod:`.cards` — what it sees to on its samples' cards: a dark look of their own is kept;

The sample features it hosts (ADR-040), and what each sample owns, are ``plugins/samples/sample``
(ADR-108): this package is what is generic about managing samples.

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
from omnia.core.components.services import provide, revoke
from omnia.core.language.i18n import Text
from omnia.core.plugin import FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.system import anki_compat
from omnia.plugins.samples.library.cards import OwnDarkLook
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.library.config import SampleLibrarySettings
from omnia.plugins.samples.library.publishing.guide_shelf import SampleGuideShelf
from omnia.plugins.samples.sample import (
    FeatureDeclarations,
    SampleFeatureHost,
    registered_sample_features,
)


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
        """Start every sample feature, and offer the study guides to the Assistant."""
        SampleFeatureHost(self._catalog, anki_compat.note_type_names).start(ctx)
        OwnDarkLook.start()
        provide(SampleGuideShelf.CAPABILITY, SampleGuideShelf(self._catalog))

    def on_disable(self, ctx: PluginContext) -> None:
        """Stop every sample feature, and withdraw the study guides."""
        revoke(SampleGuideShelf.CAPABILITY)
        OwnDarkLook.stop()
        SampleFeatureHost.stop(ctx)

    @staticmethod
    def _catalog() -> SampleCatalog:
        return SampleCatalog(SampleCatalog.default_root())
