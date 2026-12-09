"""The overview: every feature in one list, grouped, with how it is set up and its switch.

It replaces the landing grid of category tiles and the category views behind them: the tiles
showed only "n of m on", so the landing said nothing about how anything was set up, and every
feature was three clicks away. Here each row has its icon, its name, a status line built from
its settings (its description in faint text while it is off), its switch, and a chevron; the
whole row opens the feature's pane. A sample is a row too, without a switch, saying where it
stands in this collection; a category's settings open from a button at the end of its heading,
as from the gear at its heading in the sidebar. A category that is only its page (Clippers) has
one row instead, without a switch, that opens it. A running background job draws its bar and
Stop in its feature's row.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import html
from collections.abc import Sequence

from omnia.core.language.i18n import t, tr
from omnia.gui.shell.settings.page.entries import (
    SAMPLE_LOOK,
    CategoryModel,
    FeatureModel,
    SampleModel,
    SettingsPane,
    status_text,
)
from omnia.gui.shell.settings.page.markup import ICONS, icon_svg, switch_html


class Overview:
    """The overview view, built from the categories the sidebar lists.

    Args:
        categories: The categories, in display order, each with its features and samples.
    """

    def __init__(self, categories: Sequence[CategoryModel]) -> None:
        self._categories = list(categories)

    def html(self, *, hidden: bool = False) -> str:
        """The ``<section>`` of the overview; ``hidden`` when a pane opens first."""
        features = [f for c in self._categories for f in c.features]
        on = sum(1 for feature in features if feature.enabled)
        sections = "".join(self._section_html(c) for c in self._categories)
        if not features:
            sections = (
                '<p class="omnia-empty">'
                f'{html.escape(t("No feature plugins are installed.", "Chưa cài tính năng nào."))}'
                "</p>" + sections
            )
        return (
            '<section class="omnia-overview" id="omnia-overview" '
            f'aria-labelledby="omnia-ov-title"{" hidden" if hidden else ""}>'
            '<header class="omnia-ov-head">'
            '<div class="omnia-ov-titles">'
            '<h1 class="omnia-ov-title" id="omnia-ov-title" tabindex="-1">Omnia</h1>'  # i18n: keep
            '<p class="omnia-ov-sub">'
            + html.escape(
                t(
                    "Switch a feature on to use it, and open it to set it up. Changes apply "
                    "as you make them.",
                    "Bật một tính năng để dùng nó, và mở nó để thiết lập. Thay đổi có hiệu "
                    "lực ngay khi bạn chỉnh.",
                )
            )
            + "</p></div>"
            '<div class="omnia-ov-count">'
            f'<b><span class="omnia-ov-on">{on}</span>'
            f'<span class="omnia-ov-total"> / {len(features)}</span></b>'
            f'<span>{html.escape(t("features on", "tính năng đang bật"))}</span>'
            "</div>"
            "</header>"
            f"{sections}"
            "</section>"
        )

    def _section_html(self, category: CategoryModel) -> str:
        rows = "".join(self._feature_html(feature) for feature in category.features)
        rows += "".join(self._sample_html(sample) for sample in category.listed_samples)
        settings = category.settings
        if category.page_only and settings is not None:
            # Its page is all it holds: one row opens it, as a feature's row opens its pane.
            rows = self._page_html(settings, category.title)
            settings = None
        if not rows and settings is None:
            return ""  # only samples still being prepared: search finds them
        button = (
            f'<button type="button" class="omnia-ov-settings omnia-settings-link" '
            f'data-pane="{html.escape(settings.id)}">{icon_svg(ICONS["gear"])}'
            f"{html.escape(settings.title(category.title))}</button>"
            if settings is not None
            else ""
        )
        group = f'<div class="omnia-group">{rows}</div>' if rows else ""
        return (
            f'<section class="omnia-ov-section" aria-label="{html.escape(category.title)}">'
            '<div class="omnia-ov-section-head">'
            f'<h2 class="omnia-ov-section-title">{html.escape(category.title)}</h2>'
            f'<span class="omnia-ov-section-note">{html.escape(tr(category.style.blurb))}</span>'
            f"{button}</div>"
            f"{group}"
            "</section>"
        )

    @staticmethod
    def _feature_html(feature: FeatureModel) -> str:
        """One feature's row. Both lines are drawn; its state decides which one shows.

        The status line is for a feature that is on, the description for one that is off, and
        the failure for one that could not start — so flipping the switch needs no round trip
        to say the right thing.
        """
        plugin_id = html.escape(feature.id)
        description = tr(feature.description)
        line = tr(feature.status_line) or description
        state = (" omnia-off" if not feature.enabled else "") + (
            " omnia-failed" if feature.failed else ""
        )
        failure = (
            status_text(enabled=feature.enabled, active=feature.active)
            if feature.failed
            else ""
        )
        return (
            f'<div class="omnia-frow{state}" data-id="{plugin_id}" '
            f'data-hue="{html.escape(feature.style.hue)}" data-progress="none">'
            f'<button type="button" class="omnia-frow-open" data-pane="{plugin_id}">'
            f'<span class="omnia-f-ico">{icon_svg(feature.style.icon)}</span>'
            '<span class="omnia-frow-text">'
            f'<span class="omnia-frow-name">{html.escape(feature.name)}</span>'
            f'<span class="omnia-frow-line omnia-frow-status">{html.escape(line)}</span>'
            f'<span class="omnia-frow-line omnia-frow-desc">{html.escape(description)}</span>'
            f'<span class="omnia-frow-line omnia-frow-fail">{icon_svg(ICONS["alert"])}'
            f'<span class="omnia-frow-fail-text">{html.escape(failure)}</span></span>'
            # How far a background job has got. Built empty for every row and filled by the page
            # from whatever the plugin publishes under "<id>.progress": a feature with no job
            # never shows it, so nothing here knows which plugins have jobs.
            '<span class="omnia-frow-job" aria-live="polite">'
            '<span class="omnia-job-bar"><i></i></span>'
            '<span class="omnia-job-text"></span>'
            "</span>"
            "</span>"
            "</button>"
            # Outside the row's button: a button inside a button is invalid markup.
            f'<button type="button" class="omnia-job-stop" data-stop="{plugin_id}">'
            f'{html.escape(t("Stop", "Dừng"))}</button>'
            f"{switch_html(feature.id, on=feature.enabled, label=feature.name)}"
            f'<span class="omnia-chev" aria-hidden="true">{icon_svg(ICONS["chevron"])}</span>'
            "</div>"
        )

    @staticmethod
    def _page_html(pane: SettingsPane, category_title: str) -> str:
        """The row of a category that is only its page (Clippers): no switch, its blurb."""
        return (
            f'<div class="omnia-frow" data-hue="{html.escape(pane.look.hue)}">'
            f'<button type="button" class="omnia-frow-open" '
            f'data-pane="{html.escape(pane.id)}">'
            f'<span class="omnia-f-ico">{icon_svg(pane.look.icon)}</span>'
            '<span class="omnia-frow-text">'
            f'<span class="omnia-frow-name">{html.escape(pane.title(category_title))}</span>'
            '<span class="omnia-frow-line omnia-frow-status">'
            f"{html.escape(tr(pane.look.blurb))}</span>"
            "</span></button>"
            f'<span class="omnia-chev" aria-hidden="true">{icon_svg(ICONS["chevron"])}</span>'
            "</div>"
        )

    @staticmethod
    def _sample_html(sample: SampleModel) -> str:
        """A sample's row: no switch; its status, in its tone, where a feature has its line.

        The page re-states the status after an install (``showSample``, by ``data-sample``).
        """
        return (
            f'<div class="omnia-frow omnia-frow-sample" data-sample="{html.escape(sample.id)}" '
            f'data-hue="{html.escape(SAMPLE_LOOK.hue)}">'
            f'<button type="button" class="omnia-frow-open" '
            f'data-pane="{html.escape(sample.pane_id)}">'
            f'<span class="omnia-f-ico">{icon_svg(SAMPLE_LOOK.icon)}</span>'
            '<span class="omnia-frow-text">'
            f'<span class="omnia-frow-name">{html.escape(sample.title)}</span>'
            '<span class="omnia-frow-line omnia-frow-status">'
            f'<span class="omnia-tone-dot" data-hue="{html.escape(sample.tone)}" '
            'aria-hidden="true"></span>'
            f'<span class="omnia-frow-status-text">{html.escape(tr(sample.status))}</span>'
            "</span></span>"
            "</button>"
            f'<span class="omnia-chev" aria-hidden="true">{icon_svg(ICONS["chevron"])}</span>'
            "</div>"
        )
