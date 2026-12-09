"""The settings window's sidebar: every feature one click away, always showing where you are.

Top to bottom: Omnia's mark with Sync beside it, the search box, Overview, then each category's
features, and the EN | VI switch at the foot. The list holds features only: a category's settings
open from a small button at the far left of its heading ("Grading settings"), and Sync — which
belongs to the whole add-on — from a button on Omnia's own row. A category that is only its page
(Clippers) is its heading alone, drawn as one button with the page's icon and name. A feature's item carries a dot
that says whether it is on (or an alert glyph when it failed to start); the words for the state
are on the overview and the feature's own pane, so the dot is never the only signal.

The Samples category lists ONE item, **Samples**, whatever the number of samples: its pane lists
them all. The sample open (or last opened) is nested under it, so it can be gone back to; every
sample has its nested item in the markup, hidden unless it is that one, and the page shows the
one it opens. A **Features** button at the right end of the category's heading opens the sample
features' pane.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import html
from collections.abc import Sequence

from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t, tr
from omnia.gui.shell.settings.page.entries import (
    FEATURES_BUTTON,
    OMNIA_PANES,
    SAMPLE_FEATURES_PANE,
    SAMPLE_LOOK,
    SAMPLE_PANE_PREFIX,
    SAMPLES_PANE,
    CategoryModel,
    FeatureModel,
    OmniaPane,
    SampleModel,
    SettingsPane,
)
from omnia.gui.shell.settings.page.markup import ICONS, icon_svg

#: The first item: every feature at a glance.
OVERVIEW = Text("Overview", "Tổng quan")


class Sidebar:
    """The sidebar of the settings window, built from what the page lists.

    Args:
        categories: The categories, in display order, each with its features and samples.
        current: The pane open on load (a pane id), or ``""`` for the overview.
        open_sample: The sample nested under Samples (its pane id): the one open, else the one
            last opened before the page was drawn again ("" for none).
    """

    def __init__(
        self,
        categories: Sequence[CategoryModel],
        *,
        current: str = "",
        open_sample: str = "",
    ) -> None:
        self._categories = list(categories)
        self._current = current
        self._open_sample = (
            current if current.startswith(SAMPLE_PANE_PREFIX) else open_sample
        )

    def html(self) -> str:
        """The ``<aside>`` element."""
        groups = "".join(self._group_html(category) for category in self._categories)
        return (
            f'<aside class="omnia-side" aria-label="{html.escape(t("Omnia settings", "Cài đặt Omnia"))}">'
            '<div class="omnia-brand">'
            f'<span class="omnia-brand-mark">{icon_svg(ICONS["logo"])}</span>'
            '<span class="omnia-brand-name">Omnia</span>'  # i18n: keep (the add-on's name)
            f'{"".join(self._omnia_pane_html(pane) for pane in OMNIA_PANES)}'
            "</div>"
            f"{self._search_html()}"
            f'<nav class="omnia-nav-list" aria-label="{html.escape(t("Settings", "Cài đặt"))}">'
            f"{self._overview_html()}{groups}"
            "</nav>"
            f"{self._foot_html()}"
            "</aside>"
        )

    def _current_attr(self, pane: str) -> str:
        return ' aria-current="page"' if pane == self._current else ""

    @staticmethod
    def _search_html() -> str:
        """The search box; the shortcut it shows is the platform's, filled in by the page."""
        label = html.escape(t("Search settings", "Tìm trong cài đặt"))
        return (
            '<div class="omnia-search">'
            f'{icon_svg(ICONS["search"])}'
            f'<input type="search" id="omnia-search" class="omnia-search-input" '
            f'placeholder="{label}" aria-label="{label}" autocomplete="off" spellcheck="false">'
            '<kbd class="omnia-search-key" id="omnia-search-key" aria-hidden="true"></kbd>'
            "</div>"
        )

    def _overview_html(self) -> str:
        return (
            f'<button type="button" class="omnia-nav" data-pane="" data-hue="grey"'
            f'{self._current_attr("")}>'
            f'<span class="omnia-nav-ico">{icon_svg(ICONS["home"])}</span>'
            f'<span class="omnia-nav-name">{html.escape(tr(OVERVIEW))}</span>'
            "</button>"
        )

    def _group_html(self, category: CategoryModel) -> str:
        if category.page_only and category.settings is not None:
            return (
                '<div class="omnia-nav-group">'
                '<div class="omnia-side-head">'
                f"{self._page_html(category, category.settings)}</div>"
                "</div>"
            )
        items = "".join(self._feature_html(feature) for feature in category.features)
        # Only samples still being prepared: no Samples item, search finds them.
        listed = bool(category.listed_samples)
        if listed:
            items += self._samples_html(category)
        settings = (
            self._settings_html(category, category.settings)
            if category.settings is not None
            else ""
        )
        features = self._features_html() if listed and category.sample_features else ""
        if not items and not settings:
            return ""
        return (
            '<div class="omnia-nav-group">'
            f'<div class="omnia-side-head">{settings}'
            f'<div class="omnia-side-label">{html.escape(category.title)}</div>'
            f"{features}</div>"
            f"{items}</div>"
        )

    def _settings_html(self, category: CategoryModel, pane: SettingsPane) -> str:
        """The category's settings button: a gear before its name, named in its tooltip.

        A pane like a feature's (``data-pane``), marked while it is open. Its name is said by
        Omnia's own tooltip, never a browser ``title=``.
        """
        name = html.escape(pane.title(category.title))
        return (
            f'<button type="button" class="omnia-side-btn omnia-side-settings omnia-settings-link" '
            f'data-pane="{html.escape(pane.id)}" aria-label="{name}"'
            f"{self._current_attr(pane.id)}>"
            f"{icon_svg(ICONS['gear'])}"
            f'<span class="omnia-side-tip" aria-hidden="true">{name}</span>'
            "</button>"
        )

    def _page_html(self, category: CategoryModel, pane: SettingsPane) -> str:
        """A category that is only its page (Clippers): its heading, as one button.

        Drawn as a category's heading is (the AI one: an icon before a name), on the same
        level, but its icon is the page's own and its name is part of the button: the whole
        heading opens the page, so nothing on it reads as a label over an empty list. Marked
        while its pane is open, as a settings gear is (``.omnia-side-settings``).
        """
        name = html.escape(pane.title(category.title))
        return (
            f'<button type="button" class="omnia-side-btn omnia-side-settings '
            f'omnia-side-page omnia-settings-link" data-pane="{html.escape(pane.id)}"'
            f"{self._current_attr(pane.id)}>"
            f"{icon_svg(pane.look.icon)}"
            f'<span class="omnia-side-label">{name}</span>'
            "</button>"
        )

    def _omnia_pane_html(self, pane: OmniaPane) -> str:
        """A pane of the whole add-on (Sync), as a button on Omnia's own row.

        Its fill and readout show its background job's progress (a pull), driven by the page
        (``setActionProgress``, by ``data-job``); its tooltip names it, and says how far the job
        has got. Marked while its pane is open.
        """
        name = html.escape(tr(pane.label))
        return (
            f'<button type="button" class="omnia-side-btn omnia-brand-action" '
            f'data-pane="{html.escape(pane.id)}" data-job="{html.escape(pane.job)}" '
            f'aria-label="{name}"{self._current_attr(pane.id)}>'
            '<span class="omnia-action-fill" aria-hidden="true"></span>'
            f"{icon_svg(pane.look.icon)}"
            '<span class="omnia-side-tip">'
            f'<span class="omnia-side-tip-name">{name}</span>'
            '<span class="omnia-action-tip" role="status"></span></span>'
            "</button>"
        )

    def _feature_html(self, feature: FeatureModel) -> str:
        state = "failed" if feature.failed else ("on" if feature.enabled else "off")
        plugin_id = html.escape(feature.id)
        return (
            f'<button type="button" class="omnia-nav" data-pane="{plugin_id}" '
            f'data-hue="{html.escape(feature.style.hue)}"{self._current_attr(feature.id)}>'
            f'<span class="omnia-nav-ico">{icon_svg(feature.style.icon)}</span>'
            f'<span class="omnia-nav-name">{html.escape(feature.name)}</span>'
            f'<span class="omnia-nav-state" data-id="{plugin_id}" data-state="{state}" '
            'aria-hidden="true"></span>'
            "</button>"
        )

    def _samples_html(self, category: CategoryModel) -> str:
        """Samples, and under it, nested, the sample open: every one drawn, all but it hidden.

        Samples matches a search for any sample (``data-family``): its children are hidden
        while the sidebar is narrowed, so the item that leads to them stays.
        """
        name = html.escape(tr(SAMPLES_PANE.label))
        children = "".join(self._child_html(sample) for sample in category.samples)
        return (
            f'<button type="button" class="omnia-nav" '
            f'data-pane="{html.escape(SAMPLES_PANE.id)}" '
            f'data-family="{html.escape(SAMPLE_PANE_PREFIX)}" '
            f'data-hue="{html.escape(SAMPLE_LOOK.hue)}"{self._current_attr(SAMPLES_PANE.id)}>'
            f'<span class="omnia-nav-ico">{icon_svg(SAMPLE_LOOK.icon)}</span>'
            f'<span class="omnia-nav-name">{name}</span>'
            "</button>"
            f'<div class="omnia-nav-children" role="group" aria-label="{name}">'
            f"{children}</div>"
        )

    def _child_html(self, sample: SampleModel) -> str:
        """A sample's nested item: shown while it is the sample open (or last opened)."""
        pane = html.escape(sample.pane_id)
        shown = sample.pane_id == self._open_sample
        return (
            f'<button type="button" class="omnia-nav omnia-nav-child" data-pane="{pane}" '
            f'data-hue="{html.escape(SAMPLE_LOOK.hue)}"{self._current_attr(sample.pane_id)}'
            f'{"" if shown else " hidden"}>'
            f'<span class="omnia-nav-name">{html.escape(sample.title)}</span>'
            "</button>"
        )

    def _features_html(self) -> str:
        """Features, at the right end of the Samples heading: the sample features' pane.

        Its words are on it (it is not the category's settings gear), and it is marked while
        its pane is open.
        """
        pane = SAMPLE_FEATURES_PANE
        title = html.escape(tr(pane.label))
        return (
            f'<button type="button" class="omnia-side-features" '
            f'data-pane="{html.escape(pane.id)}" aria-label="{title}"'
            f"{self._current_attr(pane.id)}>"
            f"{icon_svg(pane.look.icon)}"
            f'<span class="omnia-side-features-name">{html.escape(tr(FEATURES_BUTTON))}</span>'
            "</button>"
        )

    @staticmethod
    def _foot_html() -> str:
        """EN | VI: Omnia's one interface language, at the foot because it is the whole add-on's.

        Each button sends ``set-language`` with its code (``data-op``). The pressed one is the language
        the page was built in. Each is named in its own language, which is how a reader who
        cannot read the other language finds theirs.
        """
        current = i18n.language()
        buttons = "".join(
            f'<button type="button" class="omnia-lang-btn" data-op="set-language" '
            f'data-lang="{code}" aria-pressed="{str(code == current).lower()}" '
            f'aria-label="{html.escape(name)}">{label}</button>'
            for code, label, name in i18n.LANGUAGES
        )
        language = html.escape(t("Language", "Ngôn ngữ"))
        return (
            '<div class="omnia-side-foot">'
            f'<span class="omnia-side-foot-label">{language}</span>'
            f'<div class="omnia-lang" role="group" aria-label="{language}">{buttons}</div>'
            "</div>"
        )
