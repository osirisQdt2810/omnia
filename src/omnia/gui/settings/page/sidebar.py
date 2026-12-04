"""The settings window's sidebar: every feature one click away, always showing where you are.

Top to bottom: Omnia's mark with Sync beside it, the search box, Overview, then each category's
features (and the Samples window), and the EN | VI switch at the foot. The list holds features
and samples only: a category's settings open from a small button at the far left of its heading
("Grading settings"), and Sync — which belongs to the whole add-on — from a button on Omnia's own
row. A feature's item carries a dot that says whether it is on (or an alert glyph when it failed
to start); the words for the state are on the overview and the feature's own pane, so the dot is
never the only signal.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import html
from collections.abc import Sequence

from omnia.core import i18n
from omnia.core.i18n import Text, t, tr
from omnia.gui.settings.page.entries import (
    OMNIA_PANES,
    CategoryModel,
    FeatureModel,
    OmniaPane,
    SettingsPane,
    WindowAction,
)
from omnia.gui.settings.page.markup import ICONS, icon_svg

#: The first item: every feature at a glance.
OVERVIEW = Text("Overview", "Tổng quan")


class Sidebar:
    """The sidebar of the settings window, built from what the page lists.

    Args:
        categories: The categories, in display order, each with its features and windows.
        current: The pane open on load (a plugin id), or ``""`` for the overview.
    """

    def __init__(
        self, categories: Sequence[CategoryModel], *, current: str = ""
    ) -> None:
        self._categories = list(categories)
        self._current = current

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
        items = "".join(self._feature_html(feature) for feature in category.features)
        items += "".join(
            self._window_html(action, category.name) for action in category.actions
        )
        settings = (
            self._settings_html(category, category.settings)
            if category.settings is not None
            else ""
        )
        return (
            '<div class="omnia-nav-group">'
            f'<div class="omnia-side-head">{settings}'
            f'<div class="omnia-side-label">{html.escape(category.title)}</div></div>'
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

    @staticmethod
    def _window_html(action: WindowAction, target: str) -> str:
        """An item that opens a window: marked ``data-action``, never ``data-pane``.

        ``target`` is the category it belongs to, sent with its op as ``category``
        (``data-for``), so one op serves every category that has the window. The fill and the
        readout show a background job's progress (Sync's), driven by one custom property.
        """
        target_attr = f' data-for="{html.escape(target)}"' if target else ""
        return (
            f'<button type="button" class="omnia-nav omnia-nav-window" '
            f'data-action="{html.escape(action.op)}"{target_attr} '
            f'data-hue="{html.escape(action.hue)}">'
            '<span class="omnia-action-fill" aria-hidden="true"></span>'
            f'<span class="omnia-nav-ico">{icon_svg(action.icon)}</span>'
            f'<span class="omnia-nav-name">{html.escape(tr(action.label))}</span>'
            f'<span class="omnia-nav-opens">{icon_svg(ICONS["window"])}</span>'
            '<span class="omnia-action-tip" role="status"></span>'
            "</button>"
        )

    @staticmethod
    def _foot_html() -> str:
        """EN | VI: Omnia's one interface language, at the foot because it is the whole add-on's.

        Each button sends ``set-language`` with its code (``data-op``, not ``data-action``: the
        window handler would send it without the language). The pressed one is the language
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
