"""Which categories have settings tabs, and what each of their tabs holds (ADR-041, ADR-063).

Decided from the registered sections alone — a ``Section`` (``core/components/sections``) names its
settings in tab order, and each is a hosted ``SectionSetting`` — so a new tab needs no table
here. Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import tr
from omnia.gui.shell.settings.categories import feature_style
from omnia.gui.shell.settings.form import ShortcutDescriber, panel_payload
from omnia.gui.shell.settings.page.entries import SectionTab

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config import ConfigRepository
    from omnia.core.components.sections import Section
    from omnia.core.plugin import Component
    from omnia.gui.shell.settings.form.choices.model import ModelChoices

logger = get_logger()


@dataclass(frozen=True)
class CategorySettings:
    """The settings tabs of every category, by group name, each in tab order.

    Attributes:
        sections: ``{group name: (setting, …)}``, the hosted section settings each section
            names, in the order it names them.
    """

    sections: Mapping[str, tuple[Component, ...]]

    @classmethod
    def of(
        cls,
        sections: Mapping[str, type[Section]],
        components: Mapping[str, Component],
    ) -> CategorySettings:
        """The tabs ``sections`` declare, as the hosted ``components`` (by id) they name.

        An id with no hosted component (its module failed to import) is logged and left out:
        the other tabs still draw.
        """
        found: dict[str, tuple[Component, ...]] = {}
        for group, section in sections.items():
            tabs = []
            for setting_id in section.settings:
                component = components.get(setting_id)
                if component is None:
                    logger.warning(
                        "settings: section %s names %s, which is not hosted",
                        group,
                        setting_id,
                    )
                    continue
                tabs.append(component)
            if tabs:
                found[group] = tuple(tabs)
        return cls(found)

    def categories(self) -> frozenset[str]:
        """The groups whose category has settings sections."""
        return frozenset(self.sections)

    def section_tabs(
        self,
        has_guide: Callable[[Component], bool] = lambda _plugin: False,
        page_below: Callable[[Component], bool] = lambda _plugin: False,
        note_type_count: Callable[[Component], Optional[int]] = lambda _plugin: None,
    ) -> dict[str, tuple[SectionTab, ...]]:
        """Every category's tabs as the settings page draws them, in tab order.

        Args:
            has_guide: Whether a plugin's guide ships, so its tab offers it.
            page_below: Whether a page of its own follows a plugin's form, in a frame.
            note_type_count: How many note types and cards have a plugin's settings of their
                own (None: it offers none).
        """
        return {
            group: tuple(
                SectionTab(
                    id=plugin.id,
                    name=plugin.name or plugin.id,
                    description=plugin.description,
                    style=feature_style(plugin.id, plugin.group),
                    has_guide=has_guide(plugin),
                    page_below=page_below(plugin),
                    note_type_count=note_type_count(plugin),
                )
                for plugin in plugins
            )
            for group, plugins in self.sections.items()
        }

    def tabs(self, category: str) -> tuple[Component, ...]:
        """``category``'s sections in tab order; none for a category without any."""
        return self.sections.get(category, ())

    @staticmethod
    def tab_payload(
        plugin: Component,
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
