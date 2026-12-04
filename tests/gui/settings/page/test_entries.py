"""Tests for what the settings page lists: features, categories and Omnia's own windows."""

from __future__ import annotations

import pytest

from omnia.gui.settings.categories import CATEGORY_STYLES, DEFAULT_CATEGORY_STYLE
from omnia.gui.settings.page import (
    CATEGORY_ACTIONS,
    CATEGORY_SETTINGS,
    OMNIA_ACTIONS,
    SAMPLES,
    category_models,
    status_text,
)
from tests.gui.settings.page.fixtures import feature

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

    def test_a_category_carries_its_windows_after_its_features(self):
        ai = category_models([("AI", [feature("smart_notes")])])[0]

        assert [action.op for action in ai.actions] == ["ai-settings"]

    def test_a_category_with_settings_sections_gets_its_settings_window(self):
        grading = category_models(
            [("Grading", [feature("t")])], settings_categories={"Grading"}
        )[0]

        assert grading.actions == (CATEGORY_SETTINGS,)

    def test_a_category_with_a_window_but_no_feature_still_shows_in_its_place(self):
        # The Sample Library stops being a feature (maintainer decision): its category keeps
        # the Samples window, and must not vanish or move to the end with nothing left in it.
        # The AI settings window likewise stays reachable whatever AI features there are.
        models = category_models(
            [("Reviewing", [feature("a")]), ("Progress", [feature("c")])], order=_ORDER
        )

        assert [m.name for m in models] == [
            "Reviewing",
            "AI",
            "Samples & study",
            "Progress",
        ]
        assert models[2].features == [] and models[2].actions == (SAMPLES,)

    def test_a_category_with_neither_is_left_out(self):
        models = category_models([("Reviewing", [feature("a")])], order=_ORDER)

        assert "Editing" not in [m.name for m in models]


class TestEveryWindowIsWiredToSomething:
    """An advertised control that does nothing is worse than one that is not there."""

    @pytest.mark.parametrize(
        "action",
        [
            *OMNIA_ACTIONS,
            *(a for group in CATEGORY_ACTIONS.values() for a in group),
            CATEGORY_SETTINGS,
        ],
        ids=lambda action: action.op,
    )
    def test_its_op_has_a_handler_on_the_dialog(self, action):
        handlers, dialog = _handlers()

        assert action.op in handlers, f"{action.label} sends {action.op!r}, unanswered"
        assert callable(getattr(dialog, handlers[action.op], None))

    def test_every_keyed_category_is_one_the_page_styles(self):
        """Keyed by group NAME: a typo would drop the window from the page, silently."""
        assert set(CATEGORY_ACTIONS) <= set(CATEGORY_STYLES)

    def test_every_window_has_a_hue_from_the_token_table(self):
        from omnia.gui import assets

        tokens = assets.read_asset(assets.__file__, "web", "tokens.css")
        for action in (*OMNIA_ACTIONS, CATEGORY_SETTINGS, SAMPLES):
            assert f'[data-hue="{action.hue}"]' in tokens, action.op

    def test_every_label_reads_vietnamese_in_vietnamese(self):
        for action in (*OMNIA_ACTIONS, CATEGORY_SETTINGS, SAMPLES):
            assert action.label.vi and action.blurb.vi, action.op
