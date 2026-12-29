"""The panes of the settings page: one per feature, per sample, and per category with settings.

The header carries everything that is about the feature rather than one of its settings: its
icon and category, its name with the (i) popover, its one-line description, a Guide button when
its guide ships, and the master switch with its state in a word. Under it, while the feature is
off, a strip says so and offers to turn it on — setting up a feature that is off is allowed,
it just does nothing yet.

What follows depends on the feature:

* declared settings (``config_schema``): an empty form the page fills from the panel payload
  when the pane opens, saved as it changes, and a callout for a change that was refused;
* a page of its own, drawn in a frame of the pane (Cultivation, ``gui/shell/kit/embedded``);
* a window of its own (Smart Notes, Note Maintenance, Memory Stages…): one row with a button
  that opens it;
* nothing to set: one line saying so.

A category's settings pane (``SettingsPane``) has the same header without a switch, and either
its settings sections, one tab each, whose forms the page fills when the pane opens (Grading,
ADR-041), or a frame in which the page that holds them is drawn (the AI settings,
``gui/shell/kit/embedded``). A pane of the whole add-on (Sync) is drawn the same way, with "Omnia" above
its title.

A sample's pane has the same header, with its Guide (its study guide, read in place) and its
summary under its title; its body — where it stands, its install buttons and its note type
features — is drawn by the page from what Python sends when it opens.

The Samples category has two panes of its own, drawn the same way: **Samples**, a row per sample
(its status, and the button that status points at), and the **Features** pane, a tab per
feature samples share, whose forms the page fills when it opens (``save-sample-feature``). The AI category's
**Features** pane is drawn like that one, a tab per page with no switch (Clippers), each page in
a frame of the pane (``gui/shell/kit/embedded``).

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import dataclasses
import html
from collections.abc import Sequence

from omnia.core.language.i18n import t, tr
from omnia.gui.shell.settings.page.entries import (
    OMNIA_PANES,
    SAMPLE_FEATURES_PANE,
    SAMPLE_LOOK,
    SAMPLES_PANE,
    CategoryModel,
    FeatureModel,
    FeaturePage,
    OmniaPane,
    PaneLook,
    SampleModel,
    SectionTab,
    SettingsPane,
)
from omnia.gui.shell.settings.page.markup import ICONS, icon_svg, switch_html, tip_html


class Panes:
    """Every pane of the page, each hidden until it is opened.

    Args:
        categories: The categories, in display order: a pane per feature and per sample in
            them, and one for each category's settings. The panes of the whole add-on (Sync)
            come last.
    """

    def __init__(self, categories: Sequence[CategoryModel]) -> None:
        self._categories = list(categories)

    def html(self, *, shown: str = "") -> str:
        """The panes, with ``shown`` (a pane id) visible and the others ``hidden``."""
        panes: list[str] = []
        for category in self._categories:
            panes.extend(
                self._pane_html(feature, category, shown=feature.id == shown)
                for feature in category.features
            )
            panes.extend(
                self._sample_html(sample, category, shown=sample.pane_id == shown)
                for sample in category.samples
            )
            if category.listed_samples:
                panes.append(
                    self._samples_html(category, shown=SAMPLES_PANE.id == shown)
                )
            features = category.features_pane
            if features is not None:
                panes.append(
                    self._features_html(category, features, shown=features.id == shown)
                )
            if category.settings is not None:
                panes.append(
                    self._settings_html(
                        category,
                        category.settings,
                        shown=category.settings.id == shown,
                    )
                )
        panes.extend(
            self._omnia_html(pane, shown=pane.id == shown) for pane in OMNIA_PANES
        )
        return "\n".join(panes)

    def _pane_html(
        self, feature: FeatureModel, category: CategoryModel, *, shown: bool
    ) -> str:
        plugin_id = html.escape(feature.id)
        state = (" omnia-off" if not feature.enabled else "") + (
            " omnia-failed" if feature.failed else ""
        )
        kind = ' data-kind="embedded"' if feature.embedded else ""
        return (
            f'<section class="omnia-pane{state}" data-pane="{plugin_id}"{kind} '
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

    @classmethod
    def _head_html(cls, feature: FeatureModel, category: CategoryModel) -> str:
        plugin_id = html.escape(feature.id)
        description = tr(feature.description)
        guide = (
            # A toggle: pressed while the guide is read in place of the settings (06-guide).
            f'<button type="button" class="omnia-guide" data-id="{plugin_id}" '
            'aria-pressed="false">'
            f'{icon_svg(ICONS["guide"])}{html.escape(t("Guide", "Hướng dẫn"))}</button>'
            if feature.has_guide
            else ""
        )
        word = t("On", "Bật") if feature.enabled else t("Off", "Tắt")
        return (
            f'<header class="omnia-pane-head"{" data-faced" if feature.face else ""}>'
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
            f"{guide}{cls._note_types_button(feature)}"
            '<div class="omnia-master">'
            f'<span class="omnia-master-state">{html.escape(word)}</span>'
            f"{switch_html(feature.id, on=feature.enabled, label=feature.name, large=True)}"
            "</div></div>"
            f'<p class="omnia-pane-desc">{html.escape(description)}</p>'
            f"{cls._face_html(feature.face)}</header>"
        )

    @staticmethod
    def _note_types_button(feature: FeatureModel | SectionTab) -> str:
        """The header's Note types button (06-note-types), or "" for a feature with none.

        Its popover lists the note types that have settings of their own (the badge, hidden at
        0). A feature that keeps them on a page of its own (Memory Stages) has none: that page
        lists them (its count is None,
        :meth:`~omnia.gui.shell.settings.note_types.listing.NoteTypeListing.badge`).
        """
        count = feature.note_type_count
        if count is None:
            return ""
        badge = (
            f'<span class="omnia-nt-badge"{"" if count else " hidden"}>{count}</span>'
        )
        return (
            f'<button type="button" class="omnia-nt-button" data-id="{html.escape(feature.id)}" '
            'aria-haspopup="dialog" aria-expanded="false">'
            f'{icon_svg(ICONS["note_types"])}'
            f'{html.escape(t("Note types / cards", "Note type / thẻ"))}'
            f"{badge}</button>"
        )

    @staticmethod
    def _note_type_html(plugin_id: str) -> str:
        """What note-type mode draws in a pane (06-note-types): its banner, and its form.

        Both hidden until a note type is opened; the feature's own form is hidden meanwhile.
        The banner's Edit shows in view mode (edit mode saves as it changes, so it has no Save);
        its off note, for a scope switched off.
        """
        return (
            f'<div class="omnia-nt-banner" data-nt-banner="{plugin_id}" role="region" hidden>'
            '<div class="omnia-nt-banner-text">'
            '<span class="omnia-nt-editing"></span>'
            '<span class="omnia-nt-hint">'
            + html.escape(
                t(
                    "Values that differ from the default are marked ●",
                    "Giá trị khác mặc định được đánh dấu ●",
                )
            )
            + "</span>"
            '<span class="omnia-nt-off" hidden>'
            + html.escape(
                t(
                    "Off here: its settings are kept, the feature does not run on these cards.",
                    "Đang tắt ở đây: cài đặt vẫn được giữ, tính năng không chạy trên các thẻ này.",
                )
            )
            + "</span></div>"
            '<div class="omnia-nt-banner-actions">'
            '<button type="button" class="omnia-btn omnia-btn-primary omnia-nt-start-edit">'
            + html.escape(t("Edit", "Sửa"))
            + "</button>"
            '<button type="button" class="omnia-btn omnia-nt-back">'
            + html.escape(t("← Back to default", "← Về mặc định"))
            + "</button></div></div>"
            f'<div class="omnia-config-fields omnia-nt-fields" data-nt-fields="{plugin_id}" '
            "hidden></div>"
        )

    @classmethod
    def _body_html(cls, feature: FeatureModel) -> str:
        plugin_id = html.escape(feature.id)
        if feature.embedded:
            # A page that saves as it changes says here why a change was not kept, as a form
            # does (06-embed's `omniaEmbed.refused`).
            return (
                '<div class="omnia-callout omnia-callout-error omnia-pane-refused" '
                f'role="alert" hidden>{icon_svg(ICONS["alert"])}'
                '<span class="omnia-callout-text"></span></div>'
                + cls._frame_html(feature.id, feature.name)
            )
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
        # Filled from the panel payload when the pane opens, and saved as it changes
        # (07-panel.js, 05-apply.js); a change Python refuses is said above the rows. A page of
        # the feature's own may follow the form, in a frame as tall as the page (06-embed).
        return (
            '<div class="omnia-callout omnia-callout-error omnia-pane-refused" role="alert" '
            f'hidden>{icon_svg(ICONS["alert"])}<span class="omnia-callout-text"></span></div>'
            f'<div class="omnia-config-fields" data-fields="{plugin_id}"></div>'
            + (
                cls._note_type_html(plugin_id)
                if feature.note_type_count is not None
                else ""
            )
            + (
                cls._frame_html(feature.id, feature.name, fit=True)
                if feature.page_below
                else ""
            )
        )

    @classmethod
    def _settings_html(
        cls, category: CategoryModel, pane: SettingsPane, *, shown: bool
    ) -> str:
        """A category's settings pane: a header with no switch, then its tabs or its page."""
        title = pane.title(category.title)
        return cls._page_pane_html(
            pane.id,
            crumb=category.title,
            title=title,
            look=pane.look,
            body=(
                cls._frame_html(pane.id, title)
                if pane.embedded
                else cls._tabs_html(pane.tabs)
            ),
            kind="embedded" if pane.embedded else "sections",
            shown=shown,
            actions=cls._guide_button(pane.id, pane.look),
        )

    @classmethod
    def _omnia_html(cls, pane: OmniaPane, *, shown: bool) -> str:
        """A pane of the whole add-on (Sync): its header, then its page in a frame."""
        title = tr(pane.label)
        return cls._page_pane_html(
            pane.id,
            crumb="Omnia",  # i18n: keep (the add-on's name)
            title=title,
            look=pane.look,
            body=cls._frame_html(pane.id, title),
            kind="embedded",
            shown=shown,
            actions=cls._guide_button(pane.id, pane.look),
        )

    @staticmethod
    def _guide_button(pane_id: str, look: PaneLook) -> str:
        """The header's Guide toggle of a pane whose look names a guide (06-guide), or ""."""
        if not look.guide:
            return ""
        return (
            f'<button type="button" class="omnia-guide" data-id="{html.escape(pane_id)}" '
            'aria-pressed="false">'
            f'{icon_svg(ICONS["guide"])}{html.escape(t("Guide", "Hướng dẫn"))}</button>'
        )

    @classmethod
    def _sample_html(
        cls, sample: SampleModel, category: CategoryModel, *, shown: bool
    ) -> str:
        """A sample's pane: its Guide in the header, its summary under its title, and above it
        where it is (a bundle's member: inside its bundle).

        Its body is filled from what Python sends when it opens (``open-pane``, 06-samples): a
        change Python refuses is said above it, then where the sample stands (``.omnia-sample-
        top``: its status, buttons and members), then its features. A sample whose feature draws
        a page of its own (Study Path's map) has that page's frame between the two: as tall as
        its page, up to most of the window, where the page scrolls inside it (its drawer stays
        in view).
        """
        guide = (
            # A toggle, as a feature's (06-guide): its study guide, read in place.
            f'<button type="button" class="omnia-guide" data-id="{html.escape(sample.pane_id)}" '
            'aria-pressed="false">'
            f'{icon_svg(ICONS["guide"])}{html.escape(t("Guide", "Hướng dẫn"))}</button>'
            if sample.has_guide
            else ""
        )
        inside = f" › {sample.part_of}" if sample.part_of else ""
        return cls._page_pane_html(
            sample.pane_id,
            crumb=category.title + inside,
            title=sample.title,
            look=dataclasses.replace(SAMPLE_LOOK, hue=sample.hue),
            face=sample.face,
            blurb=tr(sample.intro or sample.summary),
            more=tr(sample.summary) if sample.intro else "",
            actions=guide,
            body=(
                '<div class="omnia-callout omnia-callout-error omnia-pane-refused" '
                f'role="alert" hidden>{icon_svg(ICONS["alert"])}'
                '<span class="omnia-callout-text"></span></div>'
                + '<div class="omnia-sample-top"></div>'
                + (
                    cls._frame_html(sample.pane_id, sample.title, fit=True, cap=True)
                    if sample.framed
                    else ""
                )
                + f'<div class="omnia-sample" data-sample="{html.escape(sample.id)}"></div>'
            ),
            kind="sample",
            shown=shown,
        )

    @classmethod
    def _samples_html(cls, category: CategoryModel, *, shown: bool) -> str:
        """Samples: a row per listed sample, each opening its pane.

        A row says where its sample stands (re-stated after a button ran, ``showSample``, by
        ``data-sample``) and carries the button that status points at, if any.
        """
        rows = "".join(cls._sample_row_html(s) for s in category.listed_samples)
        return cls._page_pane_html(
            SAMPLES_PANE.id,
            crumb=category.title,
            title=tr(SAMPLES_PANE.label),
            look=SAMPLES_PANE.look,
            body=f'<div class="omnia-group omnia-samples-list">{rows}</div>',
            kind="samples",
            shown=shown,
            actions=cls._guide_button(SAMPLES_PANE.id, SAMPLES_PANE.look),
        )

    @staticmethod
    def _sample_row_html(sample: SampleModel) -> str:
        """One sample's row: its title and summary, its status, its button, a chevron.

        The button is always drawn, hidden while the status points at none, so the page can
        show it when a later status does (``showSample``); so is the line of its newest change,
        hidden while no update is available.
        """
        action = sample.action
        button = (
            f'<button type="button" class="omnia-btn omnia-frow-action" '
            f'data-sample-id="{html.escape(sample.id)}" '
            f'data-op="{html.escape(action.op if action else "")}"'
            f'{"" if action else " hidden"}>'
            f"{html.escape(action.label if action else '')}</button>"
        )
        return (
            f'<div class="omnia-frow omnia-frow-sample" data-sample="{html.escape(sample.id)}" '
            f'data-hue="{html.escape(sample.hue)}">'
            f'<button type="button" class="omnia-frow-open" '
            f'data-pane="{html.escape(sample.pane_id)}">'
            f'<span class="omnia-f-ico">{icon_svg(SAMPLE_LOOK.icon)}</span>'
            '<span class="omnia-frow-text">'
            f'<span class="omnia-frow-name">{html.escape(sample.title)}</span>'
            f'<span class="omnia-frow-line omnia-frow-summary">'
            f"{html.escape(tr(sample.intro or sample.summary))}</span>"
            '<span class="omnia-frow-line omnia-frow-status">'
            f'<span class="omnia-tone-dot" data-hue="{html.escape(sample.tone)}" '
            'aria-hidden="true"></span>'
            f'<span class="omnia-frow-status-text">{html.escape(tr(sample.status))}</span>'
            "</span>"
            # One line, cut to the row's width: the whole change is its tooltip.
            f'<span class="omnia-frow-line omnia-frow-news" title="{html.escape(sample.news)}"'
            f'{"" if sample.news else " hidden"}>{html.escape(sample.news)}</span>'
            "</span>"
            "</button>"
            # Outside the row's button: a button inside a button is invalid markup.
            f"{button}"
            f'<span class="omnia-chev" aria-hidden="true">{icon_svg(ICONS["chevron"])}</span>'
            "</div>"
        )

    @classmethod
    def _features_html(
        cls, category: CategoryModel, pane: OmniaPane, *, shown: bool
    ) -> str:
        """A category's Features pane: a tab per feature samples share, each form filled when it
        opens, or a tab per page with no switch (Clippers), each drawn in a frame."""
        if pane is SAMPLE_FEATURES_PANE:
            body, kind = cls._tabs_html(category.sample_features), "sample-features"
        else:
            body, kind = cls._pages_html(pane, category.pages), "embedded"
        return cls._page_pane_html(
            pane.id,
            crumb=category.title,
            title=tr(pane.label),
            look=pane.look,
            body=body,
            kind=kind,
            shown=shown,
            actions=cls._guide_button(pane.id, pane.look),
        )

    @classmethod
    def _pages_html(cls, pane: OmniaPane, pages: Sequence[FeaturePage]) -> str:
        """A tab per page, each holding the frame its page is drawn in.

        The frame is the pane's (``data-embed`` is the pane's id): a pane draws one page, sent
        when it opens (``open-pane``).
        """
        # ponytail: one framed page per pane -- a second page on it wants a frame per tab, and
        # `open-pane` asked for the tab on screen.
        title = tr(pane.label)
        panels = "".join(
            f'<section class="omnia-tab-panel" role="tabpanel" '
            f'id="omnia-panel-{html.escape(page.id)}" '
            f'aria-labelledby="omnia-tab-{html.escape(page.id)}" '
            f'data-tab="{html.escape(page.id)}" data-hue="{html.escape(page.look.hue)}"'
            f'{"" if index == 0 else " hidden"}>'
            f"{cls._frame_html(pane.id, title) if index == 0 else ''}</section>"
            for index, page in enumerate(pages)
        )
        tabs = "".join(
            cls._tab_html(page.tab, first=index == 0)
            for index, page in enumerate(pages)
        )
        return (
            '<div class="omnia-pages">'
            f'<nav class="omnia-tabs" role="tablist">{tabs}</nav>{panels}</div>'
        )

    @staticmethod
    def _frame_html(
        pane_id: str, title: str, *, fit: bool = False, cap: bool = False
    ) -> str:
        """The frame a page of its own is drawn in (``gui/shell/kit/embedded``), named for a reader.

        ``fit``: the frame sits in the pane's flow, under a form, and is as tall as its page
        (06-embed's ``fitFrame``) rather than taking the rest of the window. ``cap``: only up to
        most of the window's height; a taller page scrolls inside it.
        """
        kind = (" omnia-embed-fit" if fit else "") + (" omnia-embed-cap" if cap else "")
        return (
            f'<iframe class="omnia-embed-frame{kind}" data-embed="{html.escape(pane_id)}" '
            f'aria-label="{html.escape(title)}"></iframe>'
        )

    @staticmethod
    def _page_pane_html(
        pane_id: str,
        *,
        crumb: str,
        title: str,
        look: PaneLook,
        body: str,
        kind: str,
        shown: bool,
        blurb: str = "",
        actions: str = "",
        face: str = "",
        more: str = "",
    ) -> str:
        """A pane that is not a feature: a header with no switch, then ``body``.

        ``blurb`` is the line under its title (its look's when empty); ``actions`` is TRUSTED
        markup for its header's buttons, ``face`` for the drawing beside that line; ``more``
        is the rest of what ``blurb`` says in short, folded behind a button.
        """
        escaped = html.escape(pane_id)
        return (
            f'<section class="omnia-pane omnia-settings-pane" data-pane="{escaped}" '
            f'data-kind="{kind}" data-hue="{html.escape(look.hue)}" '
            f'aria-labelledby="omnia-pane-title-{escaped}"{"" if shown else " hidden"}>'
            f'<header class="omnia-pane-head"{" data-faced" if face else ""}>'
            f'<span class="omnia-pane-ico" aria-hidden="true">{icon_svg(look.icon)}</span>'
            '<div class="omnia-pane-titles">'
            f'<div class="omnia-crumb">{html.escape(crumb)}</div>'
            '<div class="omnia-pane-title-row">'
            f'<h1 class="omnia-pane-title" id="omnia-pane-title-{escaped}" tabindex="-1">'
            f"{html.escape(title)}</h1>"
            "</div></div>"
            f'<div class="omnia-pane-actions">{actions}</div>'
            f'<div class="omnia-pane-desc">{html.escape(blurb or tr(look.blurb))}'
            f"{Panes._more_html(escaped, more)}</div>"
            f"{Panes._face_html(face)}</header>"
            f'<div class="omnia-pane-body">{body}</div>'
            "</section>"
        )

    @staticmethod
    def _more_html(pane: str, more: str) -> str:
        """The button that opens the long text of a page's head, and that text (06-samples)."""
        if not more:
            return ""
        return (
            f' <button type="button" class="omnia-pane-more" aria-expanded="false" '
            f'aria-controls="omnia-more-{pane}">{html.escape(t("More", "Xem thêm"))}</button>'
            f'<p class="omnia-pane-long" id="omnia-more-{pane}" hidden>{html.escape(more)}</p>'
        )

    @staticmethod
    def _face_html(face: str) -> str:
        """A page's drawing (``faces``), decoration to a reader; ``""`` for none."""
        return (
            f'<div class="omnia-face" aria-hidden="true">{face}</div>' if face else ""
        )

    @staticmethod
    def _tab_html(tab: SectionTab, *, first: bool) -> str:
        """One tab of a tab bar: its icon in its hue, then its name; the first one selected."""
        tab_id = html.escape(tab.id)
        return (
            f'<button type="button" class="omnia-tab" role="tab" '
            f'id="omnia-tab-{tab_id}" data-tab="{tab_id}" '
            f'data-hue="{html.escape(tab.style.hue)}" '
            f'aria-controls="omnia-panel-{tab_id}" '
            f'aria-selected="{str(first).lower()}" tabindex="{0 if first else -1}">'
            f'<span class="omnia-tab-ico" aria-hidden="true">{icon_svg(tab.style.icon)}</span>'
            f"{html.escape(tr(tab.name))}</button>"
        )

    @staticmethod
    def _tabs_html(sections: Sequence[SectionTab]) -> str:
        """A tab per section, each with its line, its guide and an empty form.

        The forms are filled from the tabs' payloads when the pane opens (``open-pane``) and
        saved as they change (``save-sections`` for a category's settings,
        ``save-sample-feature`` for the Features pane); a change Python refuses is said above
        the tabs, and its tab is put on screen.
        """
        tabs = []
        panels = []
        for index, tab in enumerate(sections):
            first = index == 0
            tab_id = html.escape(tab.id)
            hue = html.escape(tab.style.hue)
            tabs.append(Panes._tab_html(tab, first=first))
            guide = (
                f'<button type="button" class="omnia-guide" data-id="{tab_id}">'
                f'{icon_svg(ICONS["guide"])}{html.escape(t("Guide", "Hướng dẫn"))}</button>'
                if tab.has_guide
                else ""
            )
            panels.append(
                f'<section class="omnia-tab-panel" role="tabpanel" id="omnia-panel-{tab_id}" '
                f'aria-labelledby="omnia-tab-{tab_id}" data-tab="{tab_id}" data-hue="{hue}"'
                f'{"" if first else " hidden"}>'
                '<div class="omnia-tab-intro">'
                f'<span class="omnia-tab-intro-ico" aria-hidden="true">{icon_svg(tab.style.icon)}</span>'
                f'<p class="omnia-tab-desc">{html.escape(tr(tab.description))}</p>'
                f"{guide}{Panes._note_types_button(tab)}{Panes._face_html(tab.face)}</div>"
                f'<div class="omnia-config-fields" data-fields="{tab_id}"></div>'
                + (
                    Panes._note_type_html(tab_id)
                    if tab.note_type_count is not None
                    else ""
                )
                + (
                    Panes._frame_html(tab.id, tr(tab.name), fit=True)
                    if tab.page_below
                    else ""
                )
                + "</section>"
            )
        return (
            '<div class="omnia-callout omnia-callout-error omnia-pane-refused" role="alert" '
            f'hidden>{icon_svg(ICONS["alert"])}<span class="omnia-callout-text"></span></div>'
            f'<nav class="omnia-tabs" role="tablist">{"".join(tabs)}</nav>'
            f'{"".join(panels)}'
        )
