"""Which categories have settings tabs, and what each tab holds (ADR-041, ADR-063)."""

from __future__ import annotations

import pytest

import omnia.plugins  # noqa: F401  (runs every @register)
from omnia.core.components.sections import Section, SectionSetting, registered_sections
from omnia.core.plugin import Component
from omnia.core.registry import get_registered
from omnia.gui.shell.settings.category_tabs import CategorySettings
from omnia.plugins.grading.settings.display_interval import DisplayIntervalSetting
from omnia.plugins.grading.settings.grading_status import GradingStatusSetting


def _setting(setting_id: str, group: str) -> SectionSetting:
    setting = SectionSetting()
    setting.id, setting.name, setting.group = setting_id, setting_id.title(), group
    return setting


def _section(group: str, settings: tuple[str, ...]) -> type[Section]:
    return type(f"{group}Section", (Section,), {"group": group, "settings": settings})


@pytest.fixture(scope="module")
def registered() -> dict[str, Component]:
    return {pid: cls() for pid, cls in get_registered().items()}


class TestWhichComponentsAreTabs:
    def test_each_section_lists_its_settings_in_its_own_order(self):
        components = {
            c.id: c
            for c in (
                _setting("late", "Grading"),
                _setting("early", "Grading"),
                _setting("other", "Editing"),
            )
        }
        settings = CategorySettings.of(
            {
                "Grading": _section("Grading", ("early", "late")),
                "Editing": _section("Editing", ("other",)),
                "Reviewing": _section("Reviewing", ()),
            },
            components,
        )

        assert settings.categories() == {"Grading", "Editing"}
        assert [p.id for p in settings.tabs("Grading")] == ["early", "late"]

    def test_a_named_setting_that_is_not_hosted_is_left_out(self):
        settings = CategorySettings.of(
            {"Grading": _section("Grading", ("gone", "here"))},
            {"here": _setting("here", "Grading")},
        )

        assert [p.id for p in settings.tabs("Grading")] == ["here"]

    def test_the_page_gets_each_categorys_tabs_in_order_with_their_guides(self):
        settings = CategorySettings.of(
            {"Grading": _section("Grading", ("early", "late"))},
            {
                "late": _setting("late", "Grading"),
                "early": _setting("early", "Grading"),
            },
        )

        tabs = settings.section_tabs(has_guide=lambda plugin: plugin.id == "late")

        assert [(tab.id, tab.name, tab.has_guide) for tab in tabs["Grading"]] == [
            ("early", "Early", False),
            ("late", "Late", True),
        ]

    def test_a_tab_with_a_page_under_its_form_says_so(self):
        settings = CategorySettings.of(
            {"Grading": _section("Grading", ("early", "late"))},
            {
                "late": _setting("late", "Grading"),
                "early": _setting("early", "Grading"),
            },
        )

        tabs = settings.section_tabs(page_below=lambda plugin: plugin.id == "late")

        assert [tab.page_below for tab in tabs["Grading"]] == [False, True]

    def test_its_frame_follows_its_form(self):
        from omnia.gui.shell.settings.categories import feature_style
        from omnia.gui.shell.settings.page.entries import SectionTab
        from omnia.gui.shell.settings.page.panes import Panes

        style = feature_style("late", "Grading")
        html = Panes._tabs_html(
            (
                SectionTab("early", "Early", "", style),
                SectionTab("late", "Late", "", style, page_below=True),
            )
        )

        fields = html.index('data-fields="late"')
        frame = html.index('data-embed="late"')
        assert fields < frame and "omnia-embed-fit" in html[frame - 80 : frame]
        assert 'data-embed="early"' not in html

    def test_a_tab_with_settings_per_note_type_has_the_button_and_its_form(self):
        from omnia.gui.shell.settings.categories import feature_style
        from omnia.gui.shell.settings.page.entries import SectionTab
        from omnia.gui.shell.settings.page.panes import Panes

        style = feature_style("late", "Grading")
        html = Panes._tabs_html(
            (
                SectionTab("early", "Early", "", style),
                SectionTab("late", "Late", "", style, note_type_count=2),
            )
        )

        assert 'class="omnia-nt-button" data-id="late"' in html
        assert 'data-nt-fields="late"' in html and 'data-nt-banner="late"' in html
        assert 'data-id="early"' not in html and 'data-nt-fields="early"' not in html

    def test_a_category_without_sections_has_no_tabs(self):
        assert CategorySettings.of({}, {}).tabs("Grading") == ()

    def test_the_shipped_grading_settings_hold_display_interval_then_grading_status(
        self, registered
    ):
        settings = CategorySettings.of(registered_sections(), registered)

        assert settings.categories() == {"Grading", "Reviewing"}
        assert [p.id for p in settings.tabs("Reviewing")] == ["answer_key"]
        assert [p.id for p in settings.tabs("Grading")] == [
            "display_interval",
            "grading_status",
        ]

    def test_the_tab_order_is_the_order_the_cards_had(self, registered):
        # Before sections were declared, the tabs were the Grading plugins marked as settings,
        # sorted as cards are: (order, name). The declared order keeps that.
        grading = [registered[pid] for pid in registered_sections()["Grading"].settings]

        assert grading == sorted(grading, key=lambda p: (p.order, p.name))


class TestEveryShippedSection:
    """The rules a section setting has to keep for its tab to work (registry-wide)."""

    def test_names_its_old_switch_in_its_own_model(self, registered):
        wrong = [
            setting.id
            for setting in registered.values()
            if isinstance(setting, SectionSetting)
            and setting.switch_setting
            and not (
                setting.config_model is not None
                and setting.switch_setting in setting.config_model.__fields__
            )
        ]

        assert wrong == []


class TestATabsPayload:
    def test_it_is_the_plugins_panel_plus_its_words(self):
        tab = CategorySettings.tab_payload(
            GradingStatusSetting(), {"show_label": False}, has_guide=True
        )

        assert tab["id"] == "grading_status"
        assert tab["description"] == str(GradingStatusSetting.description)
        assert tab["guide"] is True
        assert [f["key"] for f in tab["fields"]] == [
            "show_label",
            "position",
            "compact",
        ]
        assert tab["fields"][0]["value"] is False

    def test_display_intervals_tab_leads_with_its_switch_and_greys_the_rest(self):
        tab = CategorySettings.tab_payload(DisplayIntervalSetting(), {})
        rows = {f["key"]: f for f in tab["fields"]}

        assert list(rows) == ["show_interval", "text_color", "expose_to_templates"]
        assert rows["show_interval"]["value"] is False
        assert rows["text_color"]["requires"] == "show_interval"
        assert rows["expose_to_templates"]["requires"] == "show_interval"

    def test_the_words_follow_the_language(self):
        from omnia.core.language import i18n

        i18n.set_language("vi")

        tab = CategorySettings.tab_payload(DisplayIntervalSetting(), {})

        assert tab["description"] == DisplayIntervalSetting.description.vi
        assert tab["fields"][0]["label"] == "Hiện interval"
