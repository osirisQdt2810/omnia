"""What the settings page lists: features, the categories they sit in, and Omnia's own windows.

The view-models the sidebar, the overview and the panes are drawn from, resolved from the
plugins and the manager's state by the dialog, so the page builder itself stays pure. Words are
``Text`` pairs, resolved where they are drawn.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field

from omnia.core.i18n import Text, t, tr
from omnia.core.labels import AI_SETTINGS_WINDOW
from omnia.gui.settings.categories import (
    CategoryStyle,
    FeatureStyle,
    category_style,
    feature_style,
)


@dataclass(frozen=True)
class FeatureModel:
    """One feature as the page shows it, resolved from a plugin and the manager's state.

    ``description``, ``tooltip``, ``usage`` and ``status_line`` are ``Text`` pairs (or plain
    text), resolved when drawn, so one model renders in either language.
    """

    id: str
    name: str
    description: str
    tooltip: str
    enabled: bool
    active: bool
    #: Whether it has settings at all — declared fields, or a window of its own.
    configurable: bool
    #: The plugin's one-line "How to use" (plain text); no line when empty.
    usage: str = ""
    #: Whether the plugin's guide ships, so its pane offers a Guide button.
    has_guide: bool = False
    #: Whether its settings are a window of its own (Smart Notes, Note Maintenance…) rather
    #: than fields its pane draws.
    custom: bool = False
    #: How it is set up now, in one line ("" shows the description instead).
    status_line: str = ""
    style: FeatureStyle = field(default_factory=lambda: feature_style("", ""))

    @property
    def failed(self) -> bool:
        """Switched on, but it could not start."""
        return self.enabled and not self.active


@dataclass(frozen=True)
class WindowAction:
    """An entry that opens one of Omnia's own windows rather than a feature's pane.

    Attributes:
        op: The ``pycmd`` op it sends (answered by ``SettingsDialog.HANDLERS``). Never renamed
            lightly: the page and the router are checked against each other by a test.
        label: Its name in the sidebar and the overview (a ``Text`` pair).
        blurb: One line under its name on the overview (a ``Text`` pair).
        icon: SVG path data, a TRUSTED constant like a category's.
        hue: A name from the hue table in ``gui/web/tokens.css``.
    """

    op: str
    label: str
    blurb: str
    icon: str
    hue: str


_SLIDERS = "M4 21v-7 M4 10V3 M12 21v-9 M12 8V3 M20 21v-5 M20 12V3 M1.5 14h5 M9.5 8h5 M17.5 16h5"

#: Sync: copy decks and settings from another computer. It belongs to the whole add-on, so it
#: sits in the sidebar's last group, "Omnia", not in a category.
SYNC = WindowAction(
    op="sync",
    label=Text("Sync", "Đồng bộ"),
    blurb=Text(
        "Copy decks and settings from your other computer.",
        "Chép deck và cài đặt từ máy tính kia của bạn.",
    ),
    icon=(
        "M4 12a8 8 0 0 1 13.7-5.7L20 8.5 M20 4v4.5h-4.5 "
        "M20 12a8 8 0 0 1-13.7 5.7L4 15.5 M4 20v-4.5h4.5"
    ),
    hue="blue",
)

#: The AI settings window (ADR-030): providers, keys, usage and local engines shared by every
#: AI feature, so it must stay reachable with all of them switched off.
AI_SETTINGS = WindowAction(
    op="ai-settings",
    label=AI_SETTINGS_WINDOW,
    blurb=Text(
        "Providers, keys, usage and local engines for every AI feature.",
        "Nhà cung cấp, key, mức dùng và engine chạy trên máy cho mọi tính năng AI.",
    ),
    icon=_SLIDERS,
    hue="grey",
)

#: The library of note types Omnia designs (ADR-040). It is not a feature — nothing to switch on —
#: so it is an entry of its own in the Samples category, which shows it even with no feature in it.
SAMPLES = WindowAction(
    op="sample-library",
    label=Text("Samples", "Mẫu"),
    blurb=Text(
        "Ready-made note types, their study guides and their features.",
        "Note type dựng sẵn, hướng dẫn học và tính năng của chúng.",
    ),
    icon=(
        "M2.5 5h6.5a3 3 0 0 1 3 3v12a2.2 2.2 0 0 0-2.2-2H2.5z "
        "M21.5 5H15a3 3 0 0 0-3 3v12a2.2 2.2 0 0 1 2.2-2h7.3z"
    ),
    hue="cyan",
)

#: A category's settings window (ADR-041): the settings that are not features, one tab each. Added
#: to every category that has such sections, derived from the registry rather than listed here.
CATEGORY_SETTINGS = WindowAction(
    op="category-settings",
    label=Text("Settings", "Cài đặt"),
    blurb=Text(
        "Settings that apply to every card, each on its own tab.",
        "Các cài đặt áp dụng cho mọi thẻ, mỗi cài đặt một tab.",
    ),
    icon=(
        "M12 4v16 M8 20h8 M5 7h14 M5 7l-3 7a3 3 0 0 0 6 0z M19 7l-3 7a3 3 0 0 0 6 0z"
    ),
    hue="slate",
)

#: Omnia's own windows, which belong to no category: the sidebar's last group.
OMNIA_ACTIONS: tuple[WindowAction, ...] = (SYNC,)

#: Windows that belong to ONE category, listed after its features: where the features that use
#: them are. Keyed by the group NAME a plugin declares. A category listed here is shown even
#: with no feature in it, so its window stays reachable.
CATEGORY_ACTIONS: dict[str, tuple[WindowAction, ...]] = {
    "AI": (AI_SETTINGS,),
    "Samples & study": (SAMPLES,),
}

#: The heading of the sidebar's last group.
OMNIA_GROUP = Text("Omnia", "Omnia")


@dataclass(frozen=True)
class CategoryModel:
    """One category: its features in display order, then its windows.

    Attributes:
        name: The group name — the identity a plugin declares, never translated.
        style: How the category is painted (its title and blurb in both languages).
        features: The category's features, already in display order.
        actions: Its windows, drawn after the features.
    """

    name: str
    style: CategoryStyle
    features: list[FeatureModel]
    actions: tuple[WindowAction, ...] = ()

    @property
    def title(self) -> str:
        """The category's name in the current language (the group name when it has no title)."""
        return tr(self.style.title or self.name)


def status_text(*, enabled: bool, active: bool) -> str:
    """A feature's state in a word: on, off, or a failed enable."""
    if enabled and not active:
        return t("failed to enable — see logs", "không bật được — xem log")
    return t("active", "đang chạy") if active else t("off", "tắt")


def category_models(
    groups: list[tuple[str, list[FeatureModel]]],
    *,
    order: Collection[str] = (),
    settings_categories: Collection[str] = (),
) -> list[CategoryModel]:
    """Resolve grouped features into ordered categories, each with its windows.

    Args:
        groups: ``[(group_name, [FeatureModel])]`` in display order (what
            :func:`omnia.core.manager.group_plugins` produces; it drops a group with no feature).
        order: Every category's display order; a category with windows but no feature is put
            back at its place in it.
        settings_categories: The groups that have settings sections; each gets
            :data:`CATEGORY_SETTINGS` after its own windows.

    Returns:
        One :class:`CategoryModel` per category that has a feature or a window.
    """
    features = dict(groups)
    names = list(features)
    for name in order:
        if name not in features and _actions_of(name, settings_categories):
            names.insert(_place(name, names, order), name)
    return [
        CategoryModel(
            name=name,
            style=category_style(name),
            features=features.get(name, []),
            actions=_actions_of(name, settings_categories),
        )
        for name in names
    ]


def _actions_of(
    name: str, settings_categories: Collection[str]
) -> tuple[WindowAction, ...]:
    return (
        *CATEGORY_ACTIONS.get(name, ()),
        *((CATEGORY_SETTINGS,) if name in settings_categories else ()),
    )


def _place(name: str, names: list[str], order: Collection[str]) -> int:
    """Where ``name`` goes among ``names``: before the first one that comes after it."""
    ranked = list(order)
    after = ranked.index(name)
    for index, other in enumerate(names):
        if other in ranked and ranked.index(other) > after:
            return index
    return len(names)
