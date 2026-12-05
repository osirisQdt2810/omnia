"""Which categories have settings sections, and what each of their tabs holds (ADR-041).

Decided from the registered plugins alone — a plugin says it is a settings section, and its
``group`` says whose — so a new section needs no table here. Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.i18n import tr
from omnia.gui.settings.categories import feature_style
from omnia.gui.settings.config_panel import ShortcutDescriber, panel_payload
from omnia.gui.settings.page.entries import SectionTab

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.config import ConfigRepository
    from omnia.core.plugin import FeaturePlugin
    from omnia.gui.settings.controls.model_choices import ModelChoices


@dataclass(frozen=True)
class CategorySettings:
    """The settings sections of every category, by group name, each in tab order.

    Attributes:
        sections: ``{group name: (plugin, …)}``, the plugins of that group marked
            ``settings_section``, ordered as the group's cards are (``order``, then name).
    """

    sections: Mapping[str, tuple[FeaturePlugin, ...]]

    @classmethod
    def of(cls, plugins: Iterable[FeaturePlugin]) -> CategorySettings:
        """The sections among ``plugins``."""
        by_group: dict[str, list[FeaturePlugin]] = {}
        for plugin in plugins:
            if plugin.settings_section:
                by_group.setdefault(plugin.group, []).append(plugin)
        return cls(
            {
                group: tuple(sorted(found, key=lambda p: (p.order, p.name)))
                for group, found in by_group.items()
            }
        )

    def categories(self) -> frozenset[str]:
        """The groups whose category has settings sections."""
        return frozenset(self.sections)

    def section_tabs(
        self, has_guide: Callable[[FeaturePlugin], bool] = lambda _plugin: False
    ) -> dict[str, tuple[SectionTab, ...]]:
        """Every category's tabs as the settings page draws them, in tab order.

        Args:
            has_guide: Whether a plugin's guide ships, so its tab offers it.
        """
        return {
            group: tuple(
                SectionTab(
                    id=plugin.id,
                    name=plugin.name or plugin.id,
                    description=plugin.description,
                    style=feature_style(plugin.id, plugin.group),
                    has_guide=has_guide(plugin),
                )
                for plugin in plugins
            )
            for group, plugins in self.sections.items()
        }

    def tabs(self, category: str) -> tuple[FeaturePlugin, ...]:
        """``category``'s sections in tab order; none for a category without any."""
        return self.sections.get(category, ())

    @staticmethod
    def tab_payload(
        plugin: FeaturePlugin,
        values: dict[str, Any],
        *,
        repo: Optional[ConfigRepository] = None,
        has_guide: bool = False,
        describe_shortcut: ShortcutDescriber = str,
        models: Optional[ModelChoices] = None,
    ) -> dict[str, Any]:
        """One tab as the settings pane draws it: the plugin's panel payload, its words, and
        its icon and hue.

        The fields are the plugin's declared ones, through the same payload builder the
        settings page uses, so a section reads exactly as its panel did.
        """
        payload = panel_payload(
            plugin_id=plugin.id,
            name=plugin.name or plugin.id,
            fields=plugin.config_schema(repo),
            values=values,
            describe_shortcut=describe_shortcut,
            models=models,
        )
        payload["description"] = tr(plugin.description)
        payload["guide"] = has_guide
        style = feature_style(plugin.id, plugin.group)
        payload["icon"] = style.icon
        payload["hue"] = style.hue
        return payload
