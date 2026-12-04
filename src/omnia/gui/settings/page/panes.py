"""One pane per feature: its header with the on/off switch, then where its settings are.

The header carries everything that is about the feature rather than one of its settings: its
icon and category, its name with the (i) popover, its one-line description, a Guide button when
its guide ships, and the master switch with its state in a word. Under it, while the feature is
off, a strip says so and offers to turn it on — setting up a feature that is off is allowed,
it just does nothing yet.

What follows depends on the feature:

* declared settings (``config_schema``): an empty form the page fills from the panel payload
  when the pane opens, with Save and Cancel;
* a window of its own (Smart Notes, Note Maintenance, Memory Stages…): one row with a button
  that opens it;
* nothing to set: one line saying so.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import html
from collections.abc import Sequence

from omnia.core.i18n import t, tr
from omnia.gui.settings.page.entries import CategoryModel, FeatureModel
from omnia.gui.settings.page.markup import ICONS, icon_svg, switch_html, tip_html


class FeaturePanes:
    """Every feature's pane, each hidden until it is opened.

    Args:
        categories: The categories, in display order; one pane per feature in them.
    """

    def __init__(self, categories: Sequence[CategoryModel]) -> None:
        self._categories = list(categories)

    def html(self, *, shown: str = "") -> str:
        """The panes, with ``shown`` (a plugin id) visible and the others ``hidden``."""
        return "\n".join(
            self._pane_html(feature, category, shown=feature.id == shown)
            for category in self._categories
            for feature in category.features
        )

    def _pane_html(
        self, feature: FeatureModel, category: CategoryModel, *, shown: bool
    ) -> str:
        plugin_id = html.escape(feature.id)
        state = (" omnia-off" if not feature.enabled else "") + (
            " omnia-failed" if feature.failed else ""
        )
        return (
            f'<section class="omnia-pane{state}" data-pane="{plugin_id}" '
            f'data-hue="{html.escape(feature.style.hue)}" '
            f'aria-labelledby="omnia-pane-title-{plugin_id}"{"" if shown else " hidden"}>'
            f"{self._head_html(feature, category)}"
            '<div class="omnia-callout omnia-pane-off" role="status">'
            '<span class="omnia-callout-text">'
            + html.escape(
                t(
                    "{name} is off. You can still set it up; nothing runs until it is on.",
                    "{name} đang tắt. Bạn vẫn có thể thiết lập; chưa có gì chạy cho tới khi "
                    "bật.",
                    name=feature.name,
                )
            )
            + "</span>"
            f'<button type="button" class="omnia-btn omnia-turn-on" data-id="{plugin_id}">'
            f'{html.escape(t("Turn on", "Bật"))}</button>'
            "</div>"
            '<div class="omnia-callout omnia-callout-error omnia-pane-failed" role="alert">'
            f"{icon_svg(ICONS['alert'])}"
            '<span class="omnia-callout-text">'
            + html.escape(
                t(
                    "{name} could not be turned on. See the Omnia log.",
                    "Không bật được {name}. Xem log của Omnia.",
                    name=feature.name,
                )
            )
            + "</span></div>"
            f'<div class="omnia-pane-body">{self._body_html(feature)}</div>'
            "</section>"
        )

    @staticmethod
    def _head_html(feature: FeatureModel, category: CategoryModel) -> str:
        plugin_id = html.escape(feature.id)
        description = tr(feature.description)
        guide = (
            f'<button type="button" class="omnia-guide" data-id="{plugin_id}">'
            f'{icon_svg(ICONS["guide"])}{html.escape(t("Guide", "Hướng dẫn"))}</button>'
            if feature.has_guide
            else ""
        )
        word = t("On", "Bật") if feature.enabled else t("Off", "Tắt")
        return (
            '<header class="omnia-pane-head">'
            f'<span class="omnia-pane-ico" aria-hidden="true">{icon_svg(feature.style.icon)}</span>'
            '<div class="omnia-pane-titles">'
            f'<div class="omnia-crumb">{html.escape(category.title)}</div>'
            '<div class="omnia-pane-title-row">'
            # Focus lands here when the pane opens: a heading names the place you arrived at.
            f'<h1 class="omnia-pane-title" id="omnia-pane-title-{plugin_id}" tabindex="-1">'
            f"{html.escape(feature.name)}</h1>"
            f"{tip_html(tr(feature.tooltip), description, usage=tr(feature.usage))}"
            "</div></div>"
            '<div class="omnia-pane-actions">'
            f"{guide}"
            '<div class="omnia-master">'
            f'<span class="omnia-master-state">{html.escape(word)}</span>'
            f"{switch_html(feature.id, on=feature.enabled, label=feature.name, large=True)}"
            "</div></div>"
            f'<p class="omnia-pane-desc">{html.escape(description)}</p>'
            "</header>"
        )

    @staticmethod
    def _body_html(feature: FeatureModel) -> str:
        plugin_id = html.escape(feature.id)
        if feature.custom:
            return (
                '<div class="omnia-group"><div class="omnia-own-window">'
                '<span class="omnia-own-window-text">'
                + html.escape(
                    t(
                        "Its settings open in a window of their own.",
                        "Cài đặt của tính năng này mở trong một cửa sổ riêng.",
                    )
                )
                + "</span>"
                f'<button type="button" class="omnia-btn omnia-configure" data-id="{plugin_id}">'
                + html.escape(t("Open {name}…", "Mở {name}…", name=feature.name))
                + "</button></div></div>"
            )
        if not feature.configurable:
            return (
                '<p class="omnia-config-empty">'
                + html.escape(
                    t(
                        "This feature has no options.",
                        "Tính năng này không có tùy chọn nào.",
                    )
                )
                + "</p>"
            )
        # Filled from the panel payload when the pane opens (07-panel.js).
        return (
            f'<div class="omnia-config-fields" data-fields="{plugin_id}"></div>'
            '<footer class="omnia-config-foot">'
            '<div class="omnia-config-note" role="status"></div>'
            f'<button type="button" class="omnia-btn omnia-config-cancel">{html.escape(t("Cancel", "Hủy"))}</button>'
            '<button type="button" class="omnia-btn omnia-btn-primary omnia-config-save">'
            f'{html.escape(t("Save", "Lưu"))}</button>'
            "</footer>"
        )
