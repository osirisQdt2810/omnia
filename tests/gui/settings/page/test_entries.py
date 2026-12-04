"""Tests for what the settings page lists: features, categories, their settings and windows."""

from __future__ import annotations

import pytest

from omnia.gui.settings.categories import (
    CATEGORY_STYLES,
    DEFAULT_CATEGORY_STYLE,
    feature_style,
)
from omnia.gui.settings.page import (
    AI_SETTINGS,
    CATEGORY_ACTIONS,
    EMBEDDED_SETTINGS,
    OMNIA_PANES,
    SAMPLES,
    SECTIONS,
    SectionTab,
    category_models,
    status_text,
)
from tests.gui.settings.page.fixtures import feature


def _tab(plugin_id: str) -> SectionTab:
    return SectionTab(
        id=plugin_id,
        name=plugin_id.title(),
        description="",
        style=feature_style(plugin_id, "Grading"),
    )


_ORDER = ("Reviewing", "Grading", "AI", "Editing", "Samples & study", "Progress")


def _handlers():
    from tests.gui.aqt_stubs import install_gui_stubs

    install_gui_stubs()
    from omnia.gui.settings.dialog import HANDLERS, SettingsDialog

    return HANDLERS, SettingsDialog


class TestStatusText:
    def test_active_when_running(self):
        assert status_text(enabled=True, active=True) == "active"

    def test_off_when_disabled(self):
        assert status_text(enabled=False, active=False) == "off"

    def test_failed_when_enabled_but_inactive(self):
        assert "failed to enable" in status_text(enabled=True, active=False)


class TestFeatureModel:
    def test_failed_means_switched_on_but_not_running(self):
        assert feature("a", enabled=True, active=False).failed
        assert not feature("a", enabled=True, active=True).failed
        assert not feature("a", enabled=False, active=False).failed


class TestCategoryModels:
    def test_group_order_is_preserved(self):
        groups = [("Reviewing", [feature("a")]), ("AI", [feature("b")])]

        assert [c.name for c in category_models(groups)] == ["Reviewing", "AI"]

    def test_known_group_gets_its_style_and_unknown_gets_the_default(self):
        models = category_models([("AI", []), ("Sync", [])])

        assert models[0].style is CATEGORY_STYLES["AI"]
        assert models[1].style is DEFAULT_CATEGORY_STYLE

    def test_empty_input_yields_no_categories(self):
        assert category_models([]) == []

    def test_the_ai_category_has_its_settings_as_a_page_of_their_own(self):
        ai = category_models([("AI", [feature("smart_notes")])])[0]

        assert ai.actions == ()
        assert ai.settings is not None and ai.settings.embedded
        assert ai.settings.look is AI_SETTINGS
        assert ai.settings.id == "settings:AI"

    def test_a_category_with_settings_sections_gets_a_pane_of_them(self):
        grading = category_models(
            [("Grading", [feature("t")])],
            settings_tabs={"Grading": [_tab("a"), _tab("b")]},
        )[0]

        assert grading.actions == ()
        assert grading.settings is not None and not grading.settings.embedded
        assert grading.settings.look is SECTIONS
        assert [tab.id for tab in grading.settings.tabs] == ["a", "b"]
        assert grading.settings.title("Grading") == "Grading settings"

    def test_a_category_without_sections_has_no_settings(self):
        reviewing = category_models([("Reviewing", [feature("a")])])[0]

        assert reviewing.settings is None

    def test_a_settings_pane_id_is_never_a_plugin_id(self):
        # A plugin id is snake_case: the colon keeps the two apart on the page.
        grading = category_models(
            [("Grading", [])], order=_ORDER, settings_tabs={"Grading": [_tab("a")]}
        )[0]

        assert ":" in grading.settings.id

    def test_a_category_with_a_window_but_no_feature_still_shows_in_its_place(self):
        # The Sample Library stops being a feature (maintainer decision): its category keeps
        # the Samples window, and must not vanish or move to the end with nothing left in it.
        # The AI settings window likewise stays reachable whatever AI features there are.
        models = category_models(
            [("Reviewing", [feature("a")]), ("Progress", [feature("c")])],
            order=_ORDER,
            settings_tabs={"Grading": [_tab("a")]},
        )

        assert [m.name for m in models] == [
            "Reviewing",
            "Grading",
            "AI",
            "Samples & study",
            "Progress",
        ]
        assert models[3].features == [] and models[3].actions == (SAMPLES,)
        assert models[1].settings is not None and models[2].settings is not None

    def test_a_category_with_neither_is_left_out(self):
        models = category_models([("Reviewing", [feature("a")])], order=_ORDER)

        assert "Editing" not in [m.name for m in models]


class TestEveryWindowIsWiredToSomething:
    """An advertised control that does nothing is worse than one that is not there."""

    @pytest.mark.parametrize(
        "action",
        [a for group in CATEGORY_ACTIONS.values() for a in group],
        ids=lambda action: action.op,
    )
    def test_its_op_has_a_handler_on_the_dialog(self, action):
        handlers, dialog = _handlers()

        assert action.op in handlers, f"{action.label} sends {action.op!r}, unanswered"
        assert callable(getattr(dialog, handlers[action.op], None))

    def test_every_keyed_category_is_one_the_page_styles(self):
        """Keyed by group NAME: a typo would drop the window from the page, silently."""
        assert set(CATEGORY_ACTIONS) <= set(CATEGORY_STYLES)
        assert set(EMBEDDED_SETTINGS) <= set(CATEGORY_STYLES)

    def test_every_omnia_pane_is_one_the_dialog_builds(self):
        """A pane of the whole add-on whose page nothing builds would open on an empty frame."""
        _ops, dialog = _handlers()

        assert set(dialog._omnia_pages(dialog.__new__(dialog))) == {
            pane.id for pane in OMNIA_PANES
        }
        assert all(pane.id.startswith("omnia:") for pane in OMNIA_PANES)

    def test_every_embedded_settings_page_is_one_the_dialog_builds(self):
        """A pane whose page nothing builds would open on an empty frame."""
        _ops, dialog = _handlers()

        assert set(dialog._embedded_pages(dialog.__new__(dialog))) == set(
            EMBEDDED_SETTINGS
        )

    def test_every_window_and_pane_has_a_hue_from_the_token_table(self):
        from omnia.gui import assets

        tokens = assets.read_asset(assets.__file__, "web", "tokens.css")
        for thing in (SAMPLES, AI_SETTINGS, SECTIONS, *(p.look for p in OMNIA_PANES)):
            assert f'[data-hue="{thing.hue}"]' in tokens, thing

    def test_every_label_reads_vietnamese_in_vietnamese(self):
        for action in (SAMPLES,):
            assert action.label.vi and action.blurb.vi, action.op
        for pane in OMNIA_PANES:
            assert pane.label.vi and pane.look.blurb.vi, pane.id
        for look in (AI_SETTINGS, SECTIONS):
            assert look.blurb.vi
