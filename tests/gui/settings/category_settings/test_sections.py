"""Which categories have settings sections, and what each tab holds (ADR-041)."""

from __future__ import annotations

import pytest

import omnia.plugins  # noqa: F401  (runs every @register)
from omnia.core.plugin import FeaturePlugin
from omnia.core.registry import get_registered
from omnia.gui.settings.category_settings.sections import CategorySettings
from omnia.plugins.grading.settings.display_interval import DisplayIntervalPlugin
from omnia.plugins.grading.settings.grading_status import GradingStatusPlugin


def _plugin(plugin_id: str, group: str, order: int, section: bool) -> FeaturePlugin:
    plugin = FeaturePlugin()
    plugin.id, plugin.name, plugin.group = plugin_id, plugin_id.title(), group
    plugin.order, plugin.settings_section = order, section
    return plugin


@pytest.fixture(scope="module")
def registered() -> list[FeaturePlugin]:
    return [cls() for cls in get_registered().values()]


class TestWhichPluginsAreTabs:
    def test_only_sections_count_grouped_by_category_in_card_order(self):
        settings = CategorySettings.of(
            [
                _plugin("late", "Grading", 50, True),
                _plugin("early", "Grading", 10, True),
                _plugin("feature", "Grading", 1, False),
                _plugin("other", "Editing", 5, True),
            ]
        )

        assert settings.categories() == {"Grading", "Editing"}
        assert [p.id for p in settings.tabs("Grading")] == ["early", "late"]

    def test_the_page_gets_each_categorys_tabs_in_order_with_their_guides(self):
        settings = CategorySettings.of(
            [
                _plugin("late", "Grading", 50, True),
                _plugin("early", "Grading", 10, True),
            ]
        )

        tabs = settings.section_tabs(has_guide=lambda plugin: plugin.id == "late")

        assert [(tab.id, tab.name, tab.has_guide) for tab in tabs["Grading"]] == [
            ("early", "Early", False),
            ("late", "Late", True),
        ]

    def test_a_category_without_sections_has_no_tabs(self):
        assert CategorySettings.of([]).tabs("Grading") == ()

    def test_the_shipped_grading_settings_hold_grading_status_and_display_interval(
        self, registered
    ):
        settings = CategorySettings.of(registered)

        assert settings.categories() == {"Grading"}
        assert [p.id for p in settings.tabs("Grading")] == [
            "display_interval",
            "grading_status",
        ]


class TestEveryShippedSection:
    """The rules a section has to keep for its tab to work (registry-wide)."""

    def test_is_always_on_with_settings_and_its_old_switch_named(self, registered):
        wrong = [
            plugin.id
            for plugin in registered
            if plugin.settings_section
            and not (
                plugin.always_on
                and plugin.config_model is not None
                and plugin.switch_setting in plugin.config_model.__fields__
            )
        ]

        assert wrong == []


class TestATabsPayload:
    def test_it_is_the_plugins_panel_plus_its_words(self):
        tab = CategorySettings.tab_payload(
            GradingStatusPlugin(), {"show_label": False}, has_guide=True
        )

        assert tab["id"] == "grading_status"
        assert tab["description"] == str(GradingStatusPlugin.description)
        assert tab["guide"] is True
        assert [f["key"] for f in tab["fields"]] == [
            "show_label",
            "position",
            "compact",
        ]
        assert tab["fields"][0]["value"] is False

    def test_display_intervals_tab_leads_with_its_switch_and_greys_the_rest(self):
        tab = CategorySettings.tab_payload(DisplayIntervalPlugin(), {})
        rows = {f["key"]: f for f in tab["fields"]}

        assert list(rows) == ["show_interval", "text_color", "expose_to_templates"]
        assert rows["show_interval"]["value"] is False
        assert rows["text_color"]["requires"] == "show_interval"
        assert rows["expose_to_templates"]["requires"] == "show_interval"

    def test_the_words_follow_the_language(self):
        from omnia.core import i18n

        i18n.set_language("vi")

        tab = CategorySettings.tab_payload(DisplayIntervalPlugin(), {})

        assert tab["description"] == DisplayIntervalPlugin.description.vi
        assert tab["fields"][0]["label"] == "Hiện interval"
