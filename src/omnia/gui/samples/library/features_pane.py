"""The Features pane: the sample features no single sample owns, one tab each (ADR-040).

A feature one sample owns is drawn on that sample's page alone; the ones samples share
(Conversation View, for one) are drawn here, and those samples' pages point here
(:class:`~omnia.gui.samples.library.places.FeaturePlaces`). Each is a tab with the
settings it shares on every note type, and the note types it is added to, each with its own
settings. **Add a note type…** there offers only the note types of the samples installed in this
collection, since a sample feature is made for a sample's note type.

A feature added to a note type is an entry of the feature's ``note_types`` table
(:class:`FeatureSettings`), and the page of the sample installed as that note type lists the
feature from then on (``FeatureDeclarations.features_on``).

No ``aqt`` import: the collection is read through the panes' reader, which tests replace.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Protocol

from omnia.core.components.logs import get_logger
from omnia.core.language.guides import GuideCatalog
from omnia.core.language.i18n import Text, t, tr
from omnia.core.registry import get_registered
from omnia.gui.samples.library.feature_settings import FeatureSettings
from omnia.gui.samples.library.leads import CardFronts, SettingLeads
from omnia.gui.samples.library.places import FeaturePlaces
from omnia.gui.shell.settings.faces import Faces
from omnia.gui.shell.settings.form import ShortcutDescriber
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.page.entries import SectionTab
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.library.install.coordinator import SampleLibrary
from omnia.plugins.samples.sample import FeatureDeclarations

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

logger = get_logger("sample_library")

#: Said on every tab while no sample is installed: there is no note type to add yet.
NOTHING_INSTALLED = Text(
    "Only the note types of installed samples can be added here. Install a sample from "
    "Samples first.",
    "Ở đây chỉ thêm được note type của các mẫu đã cài. Hãy cài một mẫu trước, trong mục Mẫu.",
)


class NoteTypeReader(Protocol):
    """How the collection's note types are read (``CollectionReader``, or a test's)."""

    def note_types(self) -> list[str]:
        """The collection's note type names (none when it cannot be read)."""
        ...

    def fronts(self, name: str) -> CardFronts:
        """The note type ``name``'s id and its cards' fronts (none when unreadable)."""
        ...


class FeaturesPane:
    """The Features pane: its tabs, and what each tab's form draws.

    Args:
        repo: The config repository (the install record and the features' sections).
        guides: Omnia's guides, where a feature's guide is looked up.
        catalog: The samples.
        reader: How the collection's note types are read.
        library: The library, which knows what is installed.
        places: Which features are drawn here.
    """

    def __init__(
        self,
        repo: ConfigRepository,
        guides: GuideCatalog,
        catalog: SampleCatalog,
        reader: NoteTypeReader,
        library: SampleLibrary,
        places: FeaturePlaces,
    ) -> None:
        self._repo = repo
        self._guides = guides
        self._catalog = catalog
        self._reader = reader
        self._library = library
        self._places = places

    def tabs(self) -> list[SectionTab]:
        """One tab per sample feature that samples share, in registration order."""
        return [
            SectionTab(
                id=feature.id,
                name=feature.name,
                description=feature.brief or feature.description,
                style=Faces.look(feature.id),
                face=Faces.feature(feature.id),
                has_guide=bool(feature.guide) and self._guides.has(feature.guide),
            )
            for feature in self._places.shared()
        ]

    def payload(
        self,
        *,
        choices: Optional[CollectionChoices] = None,
        describe_shortcut: ShortcutDescriber = str,
    ) -> dict[str, Any]:
        """Every tab's form, as it stands now.

        Returns:
            ``{"features": [form], "note"}``: each feature's form
            (:meth:`FeatureSettings.pane_payload`, offering the installed samples' note
            types), and the line said on every tab ("" for none): that nothing is installed
            yet, or that the features could not be read.
        """
        names = self._reader.note_types()
        installed = self._library.installed_note_types(names)
        # Decoration like a sample's pane: a section that cannot be read must not stop it.
        try:
            declarations = FeatureDeclarations(self._catalog, self._repo, names)
            models = ModelChoices.read(self._repo)
            leads = SettingLeads(
                self._repo, get_registered(), self._reader.fronts, models
            )
            forms = [
                FeatureSettings(
                    feature, declarations, self._repo, leads=leads
                ).pane_payload(
                    installed,
                    choices=choices,
                    describe_shortcut=describe_shortcut,
                    models=models,
                )
                for feature in self._places.shared()
            ]
        except Exception:
            logger.exception("sample_library: could not read the sample features")
            return {
                "features": [],
                "note": t(
                    "The note type features could not be read — see the Omnia log.",
                    "Không đọc được tính năng của note type — xem log của Omnia.",
                ),
            }
        return {"features": forms, "note": "" if installed else tr(NOTHING_INSTALLED)}
