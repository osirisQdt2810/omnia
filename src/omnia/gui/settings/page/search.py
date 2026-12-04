"""What the settings page's search looks through: every feature, window and setting by name.

Built in Python from what each plugin declares (``config_schema()``, pure and cheap) and baked
into the page as JSON, so searching costs no round trip. It holds labels and section titles in
the current language, never help text: a search for "card" should not match half the page.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass

from omnia.core.i18n import Text, tr
from omnia.core.plugin import ConfigField
from omnia.gui.settings.page.entries import CategoryModel

#: Where a setting lives, as a search result says it: "Voice Answer › Recording".
_IN_SECTION = Text("{feature} › {section}", "{feature} › {section}")


@dataclass(frozen=True)
class SearchEntry:
    """One thing search can find.

    Attributes:
        label: What it is called, as the page shows it.
        where: Where it lives: a setting's feature (and section), a feature's category.
        pane: The feature whose pane it opens ("" for a window).
        key: The setting's key, so the page can point at its row ("" for a whole feature).
        action: The op of the window it opens ("" for a pane).
        target: The category that window belongs to, sent with its op.
    """

    label: str
    where: str
    pane: str = ""
    key: str = ""
    action: str = ""
    target: str = ""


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
        """The index of ``categories``' features and windows, and each feature's ``fields``.

        Args:
            categories: What the sidebar lists, in order.
            fields: Each feature's declared settings, by plugin id (none for a feature whose
                settings are a window of its own).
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
            entries.extend(
                SearchEntry(
                    label=tr(action.label),
                    where=category.title,
                    action=action.op,
                    target=category.name,
                )
                for action in category.actions
            )
        return cls(entries)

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
