"""Tests for the settings page's presentation tables: categories and feature styles (no Qt)."""

from __future__ import annotations

import omnia.plugins  # noqa: F401  (runs every @register so the registry is populated)
from omnia.core.components.sections import SectionSetting
from omnia.core.plugin import FeaturePlugin
from omnia.core.registry import COMPONENT_REGISTRY, registered_features
from omnia.gui.shell.settings.categories import (
    CATEGORY_STYLES,
    DEFAULT_CATEGORY_STYLE,
    FALLBACK_HUE,
    FEATURE_STYLES,
    category_order,
    category_style,
    feature_style,
)


class TestCategoryStyles:
    def test_the_order_is_the_table(self):
        # One table, so a category cannot be ordered without being painted. If these ever
        # became two lists again, this is the test that would have to be deleted to allow it.
        assert category_order() == tuple(CATEGORY_STYLES)

    def test_the_base_class_default_group_is_styled(self):
        # CLAUDE.md's "adding a plugin" steps say to set id/name/description and never mention
        # `group`, so the documented happy path lands on FeaturePlugin's default. It has to
        # render like any other category rather than fail a test the author never touched.
        assert FeaturePlugin.group in CATEGORY_STYLES

    def test_every_plugin_group_has_a_style(self):
        # A plugin may declare any group; an unlisted one still renders (via the default), but
        # a group we actually ship should have been given real art.
        groups = {plugin.group for plugin in COMPONENT_REGISTRY.values()}
        assert groups - set(CATEGORY_STYLES) == set()

    def test_unknown_group_returns_default_style(self):
        assert category_style("Sync From Space") is DEFAULT_CATEGORY_STYLE

    def test_known_group_returns_its_own_style(self):
        assert category_style("AI") is CATEGORY_STYLES["AI"]

    def test_default_style_is_complete(self):
        style = DEFAULT_CATEGORY_STYLE
        assert style.icon.strip()
        assert style.blurb.strip()

    def test_every_style_is_complete(self):
        for name, style in CATEGORY_STYLES.items():
            assert style.icon.strip(), name
            assert style.blurb.strip(), name

    def test_styles_name_no_feature(self):
        # ADR-011/012: shared settings UI describes a CATEGORY, never a particular feature.
        # A blurb that names one goes stale the moment that plugin moves group or is removed.
        ids = set(COMPONENT_REGISTRY)
        names = {plugin_id.replace("_", " ") for plugin_id in ids}
        styles = {**CATEGORY_STYLES, "<default>": DEFAULT_CATEGORY_STYLE}
        for name, style in styles.items():
            blurb = style.blurb.lower()
            assert not [term for term in ids | names if term in blurb], name


class TestOneNameOneMeaning:
    """ "Integrations" names the Smart Notes tab, and nothing on this grid."""

    def test_the_grid_has_no_integrations_category(self):
        # Smart Notes has an Integrations tab — the clipper cards, their install buttons, their
        # per-clipper "Lookup…" settings. A category here with the same word read as that place
        # while being an unrelated plugin bucket, and it held one on/off switch.
        assert "Integrations" not in CATEGORY_STYLES

    def test_no_plugin_still_declares_that_group(self):
        # A plugin declaring it would render — with the default style, sorted last — which is
        # the quiet way the name could come back.
        groups = {plugin.group for plugin in COMPONENT_REGISTRY.values()}
        assert "Integrations" not in groups


class TestFeatureStyles:
    """Each feature's icon and hue, so a sidebar of a dozen items is not a dozen grey squares."""

    def test_every_key_is_a_registered_plugin(self):
        # Keyed by plugin id: a typo, or a plugin that moved, would leave a style nothing wears.
        assert set(FEATURE_STYLES) <= set(COMPONENT_REGISTRY), sorted(
            set(FEATURE_STYLES) - set(COMPONENT_REGISTRY)
        )

    def test_every_feature_the_sidebar_lists_has_one(self):
        listed = set(registered_features())

        assert listed <= set(FEATURE_STYLES), sorted(listed - set(FEATURE_STYLES))

    def test_every_tab_of_a_settings_window_has_one(self):
        # A section wears its hue on its tab and its preview (ADR-041's window).
        sections = {
            pid
            for pid, cls in COMPONENT_REGISTRY.items()
            if issubclass(cls, SectionSetting)
        }

        assert sections <= set(FEATURE_STYLES), sorted(sections - set(FEATURE_STYLES))

    def test_no_two_features_share_a_hue(self):
        hues = [style.hue for style in FEATURE_STYLES.values()]

        assert len(hues) == len(set(hues))

    def test_every_hue_is_one_the_tokens_define(self):
        from omnia.gui.shell.kit import assets

        tokens = assets.read_asset(assets.__file__, "web", "tokens.css")
        for plugin_id, style in FEATURE_STYLES.items():
            assert f'[data-hue="{style.hue}"]' in tokens, plugin_id
        assert f'[data-hue="{FALLBACK_HUE}"]' in tokens

    def test_a_plugin_with_no_entry_wears_its_categorys_icon_in_grey(self):
        style = feature_style("a_new_plugin", "AI")

        assert style.icon == CATEGORY_STYLES["AI"].icon
        assert style.hue == FALLBACK_HUE


class TestEverySectionIsACategory:
    """The sections ``plugins/`` declares and the categories the page styles are one list."""

    def test_the_declared_sections_are_the_styled_categories(self):
        """Every category but those that are only their page (Clippers): no plugin sits there."""
        from omnia.core.components.sections import registered_sections
        from omnia.gui.shell.settings.page import CLIPPERS_CATEGORY

        assert set(registered_sections()) | {CLIPPERS_CATEGORY} == set(CATEGORY_STYLES)
