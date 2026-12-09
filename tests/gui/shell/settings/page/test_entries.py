"""Tests for what the settings page lists: features, samples, categories and their settings."""

from __future__ import annotations

import pytest

from omnia.gui.shell.settings.categories import (
    CATEGORY_STYLES,
    DEFAULT_CATEGORY_STYLE,
    feature_style,
)
from omnia.gui.shell.settings.page import (
    AI_SETTINGS,
    CLIPPERS,
    EMBEDDED_SETTINGS,
    OMNIA_PANES,
    SAMPLE_LOOK,
    SAMPLES_CATEGORY,
    SECTIONS,
    SampleModel,
    SectionTab,
    category_models,
    status_text,
)
from tests.gui.shell.settings.page.fixtures import feature, sample_feature


def _tab(plugin_id: str) -> SectionTab:
    return SectionTab(
        id=plugin_id,
        name=plugin_id.title(),
        description="",
        style=feature_style(plugin_id, "Grading"),
    )


_ORDER = ("Reviewing", "Grading", "AI", "Editing", "Samples & study", "Progress")


def _sample(sample_id: str = "vocab") -> SampleModel:
    return SampleModel(
        id=sample_id, title=sample_id.title(), summary="", status="", tone="green"
    )


def _handlers():
    from tests.gui.aqt_stubs import install_gui_stubs

    install_gui_stubs()
    from omnia.gui.shell.settings.dialog import HANDLERS, SettingsDialog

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

        assert ai.samples == ()
        assert ai.settings is not None and ai.settings.embedded
        assert ai.settings.look is AI_SETTINGS
        assert ai.settings.id == "settings:AI"

    def test_a_category_with_settings_sections_gets_a_pane_of_them(self):
        grading = category_models(
            [("Grading", [feature("t")])],
            settings_tabs={"Grading": [_tab("a"), _tab("b")]},
        )[0]

        assert grading.samples == ()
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

    def test_a_category_with_samples_but_no_feature_still_shows_in_its_place(self):
        # The Sample Library is not a feature (ADR-040): its category lists the samples, and
        # must not vanish or move to the end with no feature in it. The AI settings likewise
        # stay reachable whatever AI features there are.
        models = category_models(
            [("Reviewing", [feature("a")]), ("Progress", [feature("c")])],
            order=_ORDER,
            settings_tabs={"Grading": [_tab("a")]},
            samples=[_sample("vocab"), _sample("quiz")],
        )

        assert [m.name for m in models] == [
            "Reviewing",
            "Grading",
            "AI",
            "Samples & study",
            "Progress",
        ]
        assert models[3].features == []
        assert [s.id for s in models[3].samples] == ["vocab", "quiz"]
        assert models[1].settings is not None and models[2].settings is not None

    def test_a_category_with_neither_is_left_out(self):
        models = category_models([("Reviewing", [feature("a")])], order=_ORDER)

        assert "Editing" not in [m.name for m in models]
        assert SAMPLES_CATEGORY not in [m.name for m in models]  # no sample ships

    def test_a_sample_pane_id_is_never_a_plugin_id(self):
        assert _sample("vocab").pane_id == "sample:vocab"


class TestEveryPaneIsWiredToSomething:
    """An advertised control that does nothing is worse than one that is not there."""

    @pytest.mark.parametrize(
        "op", ["sample-action", "save-sample-feature", "undo-sample-feature"]
    )
    def test_a_sample_panes_ops_have_handlers_on_the_dialog(self, op):
        handlers, dialog = _handlers()

        assert op in handlers, f"a sample's pane sends {op!r}, unanswered"
        assert callable(getattr(dialog, handlers[op], None))

    def test_every_keyed_category_is_one_the_page_styles(self):
        """Keyed by group NAME: a typo would drop the samples from the page, silently."""
        assert SAMPLES_CATEGORY in CATEGORY_STYLES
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

    def test_every_category_features_pane_is_one_the_dialog_builds(self):
        """A pane whose page nothing builds would open on an empty frame."""
        from omnia.gui.shell.settings.page import FEATURE_PAGES

        _ops, dialog = _handlers()
        window = dialog.__new__(dialog)

        assert set(window._pane_pages.category_features()) == {
            pane.id for pane, _pages in FEATURE_PAGES.values()
        }

    def test_every_window_and_pane_has_a_hue_from_the_token_table(self):
        from omnia.gui.shell.kit import assets

        tokens = assets.read_asset(assets.__file__, "web", "tokens.css")
        for thing in (
            SAMPLE_LOOK,
            AI_SETTINGS,
            CLIPPERS.look,
            SECTIONS,
            *(p.look for p in OMNIA_PANES),
        ):
            assert f'[data-hue="{thing.hue}"]' in tokens, thing

    def test_every_label_reads_vietnamese_in_vietnamese(self):
        for pane in OMNIA_PANES:
            assert pane.label.vi and pane.look.blurb.vi, pane.id
        for look in (AI_SETTINGS, SECTIONS):
            assert look.blurb.vi


class TestTheAiFeatures:
    """Clippers is a page of the AI category's Features, not a category of its own."""

    def _ai(self, groups=()):
        from omnia.gui.shell.settings.categories import category_order

        return next(
            c
            for c in category_models(list(groups), order=category_order())
            if c.name == "AI"
        )

    def test_the_ai_category_holds_clippers_on_its_features_pane(self):
        from omnia.gui.shell.settings.page import AI_FEATURES_PANE

        ai = self._ai([("AI", [feature("smart_notes", group="AI")])])

        assert ai.pages == (CLIPPERS,)
        assert ai.features_pane is AI_FEATURES_PANE
        assert AI_FEATURES_PANE.id == "ai:features"

    def test_it_is_there_with_no_ai_feature_at_all(self):
        assert self._ai().features_pane is not None

    def test_there_is_no_clippers_category(self):
        from omnia.gui.shell.settings.categories import category_order

        assert "Clippers" not in [
            c.name for c in category_models([], order=category_order())
        ]

    def test_clippers_tab_wears_its_scissors_and_name(self):
        tab = CLIPPERS.tab

        assert (tab.id, tab.name, tab.style.icon) == (
            "clippers",
            "Clippers",
            CLIPPERS.look.icon,
        )

    def test_the_samples_features_pane_is_still_its_own(self):
        from omnia.gui.shell.settings.page import SAMPLE_FEATURES_PANE

        categories = category_models(
            [],
            order=("AI", "Samples & study"),
            samples=[_sample("vocab")],
            sample_features=[sample_feature()],
        )

        panes = {c.name: c.features_pane for c in categories}
        assert panes["Samples & study"] is SAMPLE_FEATURES_PANE

    def test_its_words_read_vietnamese_in_vietnamese(self):
        from omnia.gui.shell.settings.page import AI_FEATURES_PANE

        assert CLIPPERS.look.title.vi and CLIPPERS.look.blurb.vi
        assert all(term.vi for term in CLIPPERS.look.terms)
        assert AI_FEATURES_PANE.label.vi and AI_FEATURES_PANE.look.blurb.vi
