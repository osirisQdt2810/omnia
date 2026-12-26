"""What the settings page's search looks through: every feature, sample, pane and setting by name.

Built in Python from what each plugin declares (``config_schema()``, pure and cheap) and baked
into the page as JSON, so searching costs no round trip. It holds labels and section titles in
the current language, never help text: a search for "card" should not match half the page.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace

from omnia.core.components.config.fields import ConfigField
from omnia.core.language.i18n import Text, tr
from omnia.gui.shell.settings.page.entries import (
    OMNIA_PANES,
    SAMPLE_FEATURES_PANE,
    SAMPLES_PANE,
    CategoryModel,
    OmniaPane,
    SampleModel,
    SettingsPane,
)

#: Where a setting lives, as a search result says it: "Voice Answer › Recording".
_IN_SECTION = Text("{feature} › {section}", "{feature} › {section}")

#: Where a sample still being prepared lives: search is the one place it is listed, and says
#: so. Searching for the words lists every such sample.
_IN_PREPARATION = Text("{category} · in preparation", "{category} · đang được chuẩn bị")
#: Where a member of a bundle lives (ADR-107): listed through its bundle, found by search.
_PART_OF = Text("{category} · part of {bundle}", "{category} · thuộc {bundle}")


@dataclass(frozen=True)
class SearchEntry:
    """One thing search can find.

    Attributes:
        label: What it is called, as the page shows it.
        where: Where it lives: a setting's feature (and section), a feature's category.
        pane: The pane it opens: a feature's, a sample's, or a category's settings.
        key: The setting's key, so the page can point at its row ("" for a whole feature).
        tab: The tab of a settings pane the setting is on, or the feature a sample's pane
            draws ("" elsewhere).
    """

    label: str
    where: str
    pane: str = ""
    key: str = ""
    tab: str = ""


class SearchIndex:
    """Every entry search can find, in the order the page lists them."""

    def __init__(self, entries: Sequence[SearchEntry]) -> None:
        self.entries = tuple(entries)

    @classmethod
    def build(
        cls,
        categories: Sequence[CategoryModel],
        fields: Mapping[str, Sequence[ConfigField]],
    ) -> SearchIndex:
        """The index of ``categories``' features and samples, and each feature's ``fields``.

        Args:
            categories: What the sidebar lists, in order.
            fields: Each feature's and each settings section's declared settings, by plugin id
                (none for a feature whose settings are a page of their own).
        """
        entries: list[SearchEntry] = []
        for category in categories:
            for feature in category.features:
                entries.append(
                    SearchEntry(
                        label=feature.name, where=category.title, pane=feature.id
                    )
                )
                entries.extend(cls._settings(feature.id, feature.name, fields))
            entries.extend(cls._samples_panes(category))
            if category.pages_pane is not None and category.pages:
                entries.extend(cls._pages(category, category.pages_pane))
            for sample in category.samples:
                entries.append(
                    SearchEntry(
                        label=sample.title,
                        where=cls._sample_where(category, sample),
                        pane=sample.pane_id,
                    )
                )
                entries.extend(
                    SearchEntry(
                        label=name, where=sample.title, pane=sample.pane_id, tab=feature
                    )
                    for feature, name in sample.features
                )
            if category.settings is not None:
                entries.extend(cls._settings_pane(category, category.settings, fields))
        entries.extend(
            SearchEntry(label=tr(pane.label), where="Omnia", pane=pane.id)  # i18n: keep
            for pane in OMNIA_PANES
        )
        return cls(entries)

    @staticmethod
    def _sample_where(category: CategoryModel, sample: SampleModel) -> str:
        """Where a sample is said to be: its category, and why it is not listed there."""
        if sample.hidden:
            return tr(_IN_PREPARATION.format(category=category.title))
        if sample.part_of:
            return tr(_PART_OF.format(category=category.title, bundle=sample.part_of))
        return category.title

    @staticmethod
    def _samples_panes(category: CategoryModel) -> list[SearchEntry]:
        """Samples, and the Features pane with each feature samples share on its tab."""
        if not category.listed_samples:
            return []
        entries = [
            SearchEntry(
                label=tr(SAMPLES_PANE.label), where=category.title, pane=SAMPLES_PANE.id
            )
        ]
        if category.sample_features:
            title = tr(SAMPLE_FEATURES_PANE.label)
            pane = SAMPLE_FEATURES_PANE.id
            entries.append(SearchEntry(label=title, where=category.title, pane=pane))
            entries.extend(
                SearchEntry(label=tab.name, where=title, pane=pane, tab=tab.id)
                for tab in category.sample_features
            )
        return entries

    @staticmethod
    def _pages(category: CategoryModel, pane: OmniaPane) -> list[SearchEntry]:
        """A category's Features pane of pages (the AI one), each page on its tab, and the
        other names each page is found by (Word Lookup on the Clippers page)."""
        title = tr(pane.label)
        entries = [SearchEntry(label=title, where=category.title, pane=pane.id)]
        for page in category.pages:
            name = tr(page.look.title)
            entries.append(
                SearchEntry(label=name, where=title, pane=pane.id, tab=page.id)
            )
            entries.extend(
                SearchEntry(label=tr(term), where=name, pane=pane.id, tab=page.id)
                for term in page.look.terms
            )
        return entries

    @classmethod
    def _settings_pane(
        cls,
        category: CategoryModel,
        pane: SettingsPane,
        fields: Mapping[str, Sequence[ConfigField]],
    ) -> list[SearchEntry]:
        """A category's settings pane, and each setting on its tabs."""
        title = pane.title(category.title)
        entries = [SearchEntry(label=title, where=category.title, pane=pane.id)]
        for tab in pane.tabs:
            entries.extend(
                replace(entry, pane=pane.id, tab=tab.id)
                for entry in cls._settings(tab.id, tab.name, fields)
            )
        return entries

    @staticmethod
    def _settings(
        plugin_id: str, name: str, fields: Mapping[str, Sequence[ConfigField]]
    ) -> list[SearchEntry]:
        declared = list(fields.get(plugin_id, ()))
        # A track's band toggles are drawn as parts of its row, never as rows of their own.
        toggles = {
            band.key
            for field in declared
            if field.bands is not None
            for band in field.bands.bands
        }
        return [
            SearchEntry(
                label=tr(field.label),
                where=(
                    tr(_IN_SECTION.format(feature=name, section=field.section))
                    if field.section
                    else name
                ),
                pane=plugin_id,
                key=field.key,
            )
            for field in declared
            if field.key not in toggles and field.label
        ]

    def payload(self) -> list[dict[str, str]]:
        """The index as the page reads it (JSON-serializable)."""
        return [asdict(entry) for entry in self.entries]
